#!/usr/bin/env python3
"""Pruebas funcionales: efectos, driver LED y validación GPIO (plan: doc/pruebas/2026-11-29-efectos-y-gpio/plan.md).

Versión: 1.1.3
Fecha: 2026-12-05 19:14 +01:00
Función: ejecuta y guía los casos PF del plan de pruebas funcionales contra la placa y el repositorio.
Último cambio: PF-20 usa un wipe de 1500 ms y muestrea la salida activa de más LEDs (a igualdad, la última).

Ejecutar desde la raíz del repositorio:
    python.exe pruebas/funcionales/efectos-y-gpio/run.py --config pruebas/funcionales/efectos-y-gpio/config.json \
        --hasta-fase F1 --nivel fase --entorno esp32dev

El esperado de cada caso sale de la especificación (análisis, tareas), nunca del código. Se habla con la placa por HTTP
(`/api/v1/...`), por Serie (volcado `debug/pixels`) y por UDP (DDP). Cada caso que cambia la configuración la restaura.
Sin secretos: la URL y el puerto van en config.json (sin versionar).
"""
from __future__ import annotations

import contextlib
import copy
import json
import math
import os
import random
import re
import socket
import statistics
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "tools"))
from arnes_pruebas import Bloqueo, Fallo, Suite  # noqa: E402
import valores_hostiles as vh  # noqa: E402

PLAN = "doc/pruebas/2026-11-29-efectos-y-gpio/plan.md"
s = Suite("Efectos, driver LED y validación GPIO", plan=str(RAIZ / PLAN), salida=str(RAIZ / "doc/pruebas/2026-11-29-efectos-y-gpio"))
ESTADO = {"uptime": 0}
_SER: dict = {}

# ---- tabla de pines de ESP32 (RN-9) ----------------------------------------------------------------------------
PROHIBIDOS = set(range(6, 12)) | {20, 24, 28, 29, 30, 31} | set(range(34, 40))
VALIDOS = set(range(0, 40)) - PROHIBIDOS
ARRANQUE = {0, 2, 12, 15}
LUT = [int(255 * (i / 255) ** 2.2 + 0.5) for i in range(256)]  # gamma 2,2 de RN-3


def es_int(v, lo=None, hi=None) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and (lo is None or lo <= v <= hi)


def pin_ok(v) -> bool:
    return es_int(v) and (v == -1 or v in VALIDOS)


def etiquetas(vals):
    return [(f"{v!r:.40}", v) for v in vals]


# ---- HTTP ------------------------------------------------------------------------------------------------------
def api(ctx, metodo, ruta, cuerpo=None, timeout=10):
    return ctx.http(metodo, ctx.config["url"].rstrip("/") + "/api/v1" + ruta, cuerpo, timeout=timeout)


def raw(ctx, metodo, ruta, datos, timeout=15):
    """Envía bytes o texto tal cual. Devuelve (estado, texto); (None, motivo) si la placa corta la conexión."""
    if isinstance(datos, str):
        datos = datos.encode("utf-8", "replace")
    req = urllib.request.Request(ctx.config["url"].rstrip("/") + "/api/v1" + ruta, data=datos, method=metodo,
                                 headers={"Content-Type": "application/json"})
    ctx.paso(f"{metodo} {ruta} (cuerpo de {len(datos)} B, sin procesar)")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, str(e)


def metricas(ctx):
    est, m = api(ctx, "GET", "/metrics")
    ctx.comprobar(est == 200 and isinstance(m, dict), "GET /metrics responde 200", est)
    return m


def vivo(ctx, texto="la placa sigue viva y no se ha reiniciado (R1)"):
    m = metricas(ctx)
    u, previo = m.get("uptimeMs", 0), ESTADO["uptime"]
    ESTADO["uptime"] = u
    ctx.comprobar(u >= previo, texto, (u, previo))
    return m


def reiniciar(ctx, espera=90):
    time.sleep(6)  # la persistencia de la configuración es diferida
    try:
        api(ctx, "POST", "/system/restart")
    except Bloqueo:
        pass
    time.sleep(4)
    fin = time.time() + espera
    while time.time() < fin:
        try:
            est, m = api(ctx, "GET", "/metrics", timeout=4)
            if est == 200 and isinstance(m, dict):
                ESTADO["uptime"] = m.get("uptimeMs", 0)
                return
        except Bloqueo:
            pass
        time.sleep(2)
    raise Bloqueo(f"la placa no volvió en {espera} s tras reiniciar")


def leer_estado(ctx):
    est, j = api(ctx, "GET", "/state")
    ctx.comprobar(est == 200, "GET /state responde 200", est)
    return j.get("state", j) if isinstance(j, dict) else {}


def fijar(ctx, **kw):
    est, r = api(ctx, "PATCH", "/state", kw)
    ctx.comprobar(est == 200 and isinstance(r, dict) and r.get("ok") is not False, f"PATCH /state {list(kw)} aceptado", (est, r))
    return r


def gpio_actual(ctx):
    est, j = api(ctx, "GET", "/config/gpio")
    ctx.comprobar(est == 200, "GET /config/gpio responde 200", est)
    return j.get("gpio", j)


def mic_actual(ctx):
    est, j = api(ctx, "GET", "/config/microphone")
    ctx.comprobar(est == 200, "GET /config/microphone responde 200", est)
    return j.get("microphone", j)


def salida(base, pin, n=10):
    o = copy.deepcopy(base)
    o.update({"pin": pin, "ledCount": n})
    return o


def config_valida(g):
    """Invariante de una configuración gpio aceptada en ESP32 (RN-9, RF-19)."""
    o = g.get("outputs", [])
    pines = [x.get("pin") for x in o if x.get("pin", -1) != -1]
    ok = len(o) <= 4 and all(pin_ok(x.get("pin")) for x in o) and len(pines) == len(set(pines))
    return ok and all(es_int(x.get("ledCount"), 1, 1500) for x in o)


ESTADO_CLAVES = ["power", "brightness", "effect", "effectSpeed", "effectLevel", "sectionCount", "primaryColors",
                 "backgroundColor", "effectTransitionMs", "effectTransitionStyle", "reactiveToAudio"]


@contextlib.contextmanager
def guarda(ctx, gpio=False, mic=False, estado=True, sync=False, perfil=False):
    """Guarda la configuración y la restaura al salir, también si el caso falla."""
    g = m = e = sy = pa = None
    if gpio:
        g = copy.deepcopy(gpio_actual(ctx))
    if mic:
        m = copy.deepcopy(mic_actual(ctx))
    if estado:
        e = leer_estado(ctx)
    if sync:
        _, j = api(ctx, "GET", "/config/sync")
        sy = j.get("sync", j) if isinstance(j, dict) else None
    if perfil:
        _, j = api(ctx, "GET", "/profiles")
        pa = j.get("activeProfile") if isinstance(j, dict) else None
        pa = pa.get("id") if isinstance(pa, dict) else pa
    try:
        yield
    finally:
        try:
            for _ in range(2):
                if g is not None:
                    est, r = api(ctx, "PATCH", "/config/gpio", {"gpio": g})
                    if est != 200:
                        ctx.evidencia(f"restauración de GPIO y potencia rechazada: {est} {r}")
                if m is not None:
                    api(ctx, "PATCH", "/config/microphone", {"microphone": m})
            if sy is not None:
                api(ctx, "PATCH", "/config/sync", {"sync": sy})
            if pa:
                api(ctx, "POST", "/profiles/apply", {"profile": {"id": pa}, "id": pa})
            if e:
                cuerpo = {k: e[k] for k in ESTADO_CLAVES if k in e}
                api(ctx, "PATCH", "/state", cuerpo)
                # primaryColors deja la paleta en manual: la paleta se repone después y por separado.
                if es_int(e.get("paletteId"), 0, 2**15):
                    api(ctx, "PATCH", "/state", {"paletteId": e["paletteId"]})
        except Exception as ex:  # noqa: BLE001
            ctx.evidencia(f"restauración incompleta: {type(ex).__name__}: {ex}")


# ---- comprobaciones de rechazo -------------------------------------------------------------------------------------
def rechaza(ctx, est, r, prefijos=None, texto=""):
    ctx.comprobar(est == 400, f"{texto}HTTP 400 (R3)", (est, r))
    ctx.comprobar(isinstance(r, dict) and r.get("ok") is False and isinstance(r.get("error"), str) and r["error"],
                  f"{texto}cuerpo {{ok:false,error:<código>}} (RF-21)", r)
    if prefijos:
        ctx.comprobar(any(r["error"].startswith(p) for p in prefijos), f"{texto}el código es uno de {prefijos}", r["error"])


def campo_state(ctx, campo, valor, ok_esperado, ignorable=False):
    """Envía un valor a /state. Si es válido debe aplicarse; si no, 400 y sin cambios (R2, R3)."""
    antes = leer_estado(ctx)
    est, r = api(ctx, "PATCH", "/state", {campo: valor})
    despues = leer_estado(ctx)
    if ok_esperado:
        ctx.comprobar(est == 200 and despues.get(campo) == valor, f"{campo}={valor!r:.30} se aplica", (est, despues.get(campo)))
    elif ignorable and est == 200:
        ctx.comprobar(despues.get(campo) == antes.get(campo), "ignorado sin cambios", despues.get(campo))
    else:
        rechaza(ctx, est, r)
        ctx.comprobar(despues.get(campo) == antes.get(campo), "el estado no cambió (R2)", (antes.get(campo), despues.get(campo)))


def intento_gpio(ctx, outs, ok_esperado, prefijos=None, extra=None, controlado=False):
    """PATCH /config/gpio con las salidas dadas; valida el resultado y que lo rechazado no cambie nada."""
    antes = gpio_actual(ctx)
    cuerpo = {"gpio": {"outputs": outs}}
    if extra:
        cuerpo["gpio"].update(extra)
    est, r = api(ctx, "PATCH", "/config/gpio", cuerpo)
    despues = gpio_actual(ctx)
    if controlado:
        ctx.comprobar(est in (200, 400), "responde 200 o 400 (R1, R3)", est)
        if est == 400:
            rechaza(ctx, est, r)
            ctx.comprobar(despues == antes, "rechazado sin cambios (R2)")
        else:
            ctx.comprobar(config_valida(despues), "lo aceptado deja una configuración válida", despues)
        return est, r
    if ok_esperado:
        ctx.comprobar(est == 200 and isinstance(r, dict) and r.get("ok") is True, "aceptado (200, ok:true)", (est, r))
    else:
        rechaza(ctx, est, r, prefijos)
        ctx.comprobar(despues == antes, "sin cambios tras el rechazo (R2)")
    return est, r


def base_un(ctx):
    """Plantilla de una salida (tipo y orden de color) y la lista con solo la salida 0."""
    g = gpio_actual(ctx)
    return g["outputs"][0], g


# ---- Serie y volcado -----------------------------------------------------------------------------------------------
def puerto(ctx):
    if "s" in _SER:
        return _SER["s"]
    try:
        import serial  # type: ignore
    except ImportError as e:
        raise Bloqueo("falta pyserial (pip install pyserial)") from e
    p = ctx.config.get("puerto_serie")
    if not p:
        raise Bloqueo("falta puerto_serie en la configuración")
    try:
        sp = serial.Serial()
        sp.port, sp.baudrate, sp.timeout = p, ctx.config.get("baudios", 115200), 0.2
        sp.dtr = False  # no reiniciar la placa al abrir
        sp.rts = False
        sp.open()
    except Exception as e:  # noqa: BLE001
        raise Bloqueo(f"no se puede abrir {p}: {e}") from e
    _SER["s"] = sp
    return sp


def serie_cmd(ctx, linea, espera=3.0):
    sp = puerto(ctx)
    sp.reset_input_buffer()
    sp.write((linea + "\n").encode())
    fin, vistas = time.time() + espera, []
    while time.time() < fin:
        l = sp.readline().decode("utf-8", "replace").strip()
        if not l:
            continue
        vistas.append(l)
        if l.startswith("{") and l.endswith("}"):
            try:
                return json.loads(l), vistas
            except ValueError:
                continue
    return None, vistas


def volcado(ctx, salida=0, n=10):
    j, vistas = serie_cmd(ctx, "GET /api/v1/debug/pixels " + json.dumps({"output": salida, "count": n}), 4.0)
    if j is None:
        raise Bloqueo("sin respuesta del volcado por Serie (¿puerto correcto? ¿falta T-14?): " + " | ".join(vistas[-3:]))
    return j


def pixeles(ctx, salida=0, n=10):
    j = volcado(ctx, salida, n)
    ctx.comprobar(j.get("ok") is True and isinstance(j.get("pixels"), list), "el volcado responde ok con píxeles", j)
    return [tuple(p) for p in j["pixels"]]


def hex_(r, g, b):
    return f"#{r:02X}{g:02X}{b:02X}"


def tres(*colores):
    """primaryColors exige exactamente 3 elementos: repite en ciclo los colores dados hasta completarlos."""
    return [colores[i % len(colores)] for i in range(3)]


def fijo(ctx, color="#FFFFFF", brillo=255, esperar=0.8, **extra):
    fijar(ctx, power=True, effect=extra.pop("effect", "fixed"), sectionCount=1, primaryColors=tres(color), brightness=brillo,
          effectTransitionMs=0, **extra)
    time.sleep(esperar)


def sin_potencia(ctx, activa=False, ma=300):
    est, r = api(ctx, "PATCH", "/config/gpio", {"gpio": {"power": {"powerLimitEnabled": activa, "maxTotalCurrentmA": ma}}})
    ctx.comprobar(est == 200, f"límite de potencia {'activo' if activa else 'apagado'}", (est, r))


def efectos(ctx):
    """Claves del catálogo: «availableEffects» de GET /state (GET /effects devuelve la persistencia, no el catálogo)."""
    items = leer_estado(ctx).get("availableEffects")
    ctx.comprobar(isinstance(items, list), "GET /state trae la lista availableEffects", type(items).__name__)
    claves = [it["key"] for it in items if isinstance(it, dict) and isinstance(it.get("key"), str)]
    return [ctx.config.get("efectos", {}).get(c, c) for c in claves]


def esperado_salida(c, b, k=255):
    return int(LUT[c] * b * k / 65025 + 0.5)


# ---- DDP --------------------------------------------------------------------------------------------------------
def host(ctx):
    return urllib.parse.urlparse(ctx.config["url"]).hostname


def ddp(ctx, datos: bytes, puerto_udp=4048):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        trozos = [datos[i:i + 1440] for i in range(0, len(datos), 1440)] or [b""]
        for n, t in enumerate(trozos):
            flags = 0x41 | (0x01 if n == len(trozos) - 1 else 0)
            cab = struct.pack(">BBBBIH", flags, 1, ctx.config.get("ddp_tipo", 1), 1, n * 1440, len(t))
            sock.sendto(cab + t, (host(ctx), puerto_udp))
    finally:
        sock.close()


def ddp_durante(ctx, datos, segundos=1.2):
    fin = time.time() + segundos
    while time.time() < fin:
        ddp(ctx, datos)
        time.sleep(0.03)


def modo_ddp(ctx):
    est, r = api(ctx, "PATCH", "/config/sync", {"sync": {"enabled": True, "mode": "ledfx_realtime", "role": "client",
                                                         "inputProtocol": "ddp"}})
    if est != 200:
        raise Bloqueo(f"no se pudo poner el modo cliente DDP: {est} {r}")
    time.sleep(1.5)


# ---- lectura de documentos ------------------------------------------------------------------------------------------
def enlaces_rotos(texto, base: Path):
    rotos = []
    for destino in re.findall(r"\]\(([^)\s]+)\)", texto):
        if re.match(r"^(https?:|mailto:|#|data:)", destino):
            continue
        ruta = urllib.parse.unquote(destino.split("#")[0].split("?")[0])
        if not ruta:
            continue
        p = (RAIZ / ruta.lstrip("/")) if ruta.startswith("/") else (base / ruta)
        if not (p.exists() or p.with_suffix(".md").exists() or Path(str(p) + ".md").exists()):
            rotos.append(destino)
    return rotos


def ruta_pio(ctx) -> str:
    """Ejecutable de PlatformIO: «pio» de la configuración, el de su entorno propio (penv) o, si no hay, el del PATH.

    El del penv va delante porque un «pio» instalado con otro Python puede estar roto (No module named platformio).
    """
    if ctx.config.get("pio"):
        return ctx.config["pio"]
    penv = Path.home() / ".platformio" / "penv" / ("Scripts/pio.exe" if os.name == "nt" else "bin/pio")
    if not penv.is_file():
        return "pio"
    carpeta = str(penv.parent)
    if not os.environ.get("PATH", "").startswith(carpeta + os.pathsep):
        os.environ["PATH"] = carpeta + os.pathsep + os.environ.get("PATH", "")
    return str(penv)


def ejecutar_pio(ctx, args, timeout=1800):
    return ctx.ejecutar([ruta_pio(ctx)] + args, timeout=timeout, cwd=str(RAIZ))


def entornos_activos() -> set[str]:
    """Secciones [env:...] sin comentar de platformio.ini (una comentada empieza por ';' o '#')."""
    ini = (RAIZ / "platformio.ini").read_text(encoding="utf-8-sig", errors="replace")
    return set(re.findall(r"^\[env:([^\]]+)\]", ini, re.MULTILINE))


def matriz_ci(texto: str) -> list[str]:
    """Valores de «environment» dentro de las «matrix» de un workflow (lista en bloque o en línea), sin comentarios."""
    lineas = [l for l in (re.sub(r"(^|\s)#.*$", "", x).rstrip() for x in texto.splitlines()) if l.strip()]
    valores, en_matriz, i = [], None, 0
    sangria = lambda l: len(l) - len(l.lstrip())
    limpio = lambda v: v.strip().strip("'\"")
    while i < len(lineas):
        l = lineas[i]
        if l.strip() == "matrix:":
            en_matriz = sangria(l)
        elif en_matriz is not None and sangria(l) <= en_matriz:
            en_matriz = None
        elif en_matriz is not None:
            m = re.match(r"\s*(?:-\s+)?environment:\s*(.*)$", l)
            if m and m.group(1):
                valores += [limpio(v) for v in m.group(1).strip().strip("[]").split(",") if v.strip()]
            elif m:
                base = sangria(l)
                while i + 1 < len(lineas) and lineas[i + 1].lstrip().startswith("- ") and sangria(lineas[i + 1]) >= base:
                    i += 1
                    valores.append(limpio(lineas[i].lstrip()[2:]))
        i += 1
    return valores


# =====================================================================================================================
# F0
# =====================================================================================================================
@s.caso("PF-01", "Compilan esp32dev y los entornos de RNF-6 activos", requisitos=["RNF-6"])
def pf01(ctx):
    activos = entornos_activos()
    ctx.comprobar("esp32dev" in activos, "esp32dev está activo en platformio.ini", sorted(activos))
    opcionales = ["esp32c3supermini", "esp32s3", "esp32c3supermini_fastled", "esp32c3supermini_digital"]
    ctx.evidencia(f"no exigidos por no estar activos: {[e for e in opcionales if e not in activos]}")
    for env in ["esp32dev"] + [e for e in opcionales if e in activos]:
        r = ejecutar_pio(ctx, ["run", "-e", env])
        ctx.comprobar(r.returncode == 0, f"compila {env}", r.returncode)


@s.caso("PF-02", "Un entorno inexistente y un enlace roto sintético se rechazan con claridad", requisitos=["RNF-6"])
def pf02(ctx):
    r = ejecutar_pio(ctx, ["run", "-e", "noexiste"], timeout=120)
    ctx.sin_fallo_interno(r.stdout + r.stderr)
    ctx.comprobar(r.returncode != 0, "pio rechaza un entorno que no existe", r.returncode)
    ctx.comprobar(bool((r.stdout + r.stderr).strip()), "explica el error (no sale en silencio)")
    ctx.comprobar(enlaces_rotos("[x](no_existe_jamas.md)", RAIZ) == ["no_existe_jamas.md"], "el verificador de enlaces detecta un enlace roto")


@s.caso("PF-03", "pio test -e native ejecuta pruebas y todas pasan", requisitos=["RF-30"])
def pf03(ctx):
    r = ejecutar_pio(ctx, ["test", "-e", "native"], timeout=900)
    texto = r.stdout + r.stderr
    ctx.sin_fallo_interno(texto)
    m = re.search(r"(\d+)\s+test cases?", texto)
    ctx.comprobar(m is not None and int(m.group(1)) > 0, "el entorno native ejecuta al menos una prueba", texto[-300:])
    ctx.comprobar(r.returncode == 0 and not re.search(r"[1-9]\d*\s+failed", texto), "todas las pruebas pasan", r.returncode)


@s.caso("PF-04", "Enlaces de docs/ resueltos y sin referencias a los tres documentos borrados", requisitos=["F0-DOC"])
def pf04(ctx):
    archivos = list((RAIZ / "docs").rglob("*.md")) + [RAIZ / "README.md", RAIZ / "CHANGELOG.md"]
    rotos, viejos = [], []
    for a in archivos:
        t = a.read_text(encoding="utf-8", errors="replace")
        rotos += [f"{a.relative_to(RAIZ)} → {d}" for d in enlaces_rotos(t, a.parent)]
        if re.search(r"MEMORIA_PROYECTO|CONTEXT_TRANSFER|CORE_FULL_F0_AUDIT", t):
            viejos.append(str(a.relative_to(RAIZ)))
    for n in ["MEMORIA_PROYECTO.md", "CONTEXT_TRANSFER_FROM_MONOREPO.md", "CORE_FULL_F0_AUDIT.md"]:
        ctx.comprobar(not (RAIZ / "docs" / n).exists(), f"docs/{n} ya no existe")
    ctx.comprobar(not rotos, f"sin enlaces rotos ({len(rotos)})", rotos[:10])
    ctx.comprobar(not viejos, "ningún documento nombra los tres borrados", viejos[:10])


@s.caso("PF-05", "Baseline de las cinco escenas presente", requisitos=["RNF-1", "RNF-4"])
def pf05(ctx):
    bs = [b for b in (RAIZ / "docs/baseline").glob("BASELINE_v*_*.md") if "TEMPLATE" not in b.name.upper()]
    ctx.comprobar(bool(bs), "existe docs/baseline/BASELINE_v<versión>_<fecha>.md", [str(b) for b in bs])
    t = max(bs, key=lambda p: p.stat().st_mtime).read_text(encoding="utf-8", errors="replace")
    for esc in ["lava_flow", "triple_chase", "audio_neon_eq", "polar_ice", "trig_ribbon"]:
        ctx.comprobar(esc in t, f"el baseline recoge {esc}")
    for campo in ["fps", "frameTimeAvgUs", "heapMinFreeBytes", "renderStackWords"]:
        ctx.comprobar(campo in t, f"el baseline recoge {campo}")
    esc = json.loads((RAIZ / "docs/baseline/test-scenes.json").read_text(encoding="utf-8"))["scenes"]
    ctx.comprobar("polar_ice" in esc and "trig_ribbon" in esc, "test-scenes.json incluye polar_ice y trig_ribbon", list(esc))


@s.caso("PF-116", "Matriz de la CI: solo los entornos de placa activos", requisitos=["RNF-6"])
def pf116(ctx):
    sintetico = "jobs:\n  build:\n    strategy:\n      matrix:\n        environment: [esp32dev, native]\n    steps:\n      - run: x\n"
    en_bloque = sintetico.replace("environment: [esp32dev, native]", "environment:\n          # c\n          - esp32dev\n          - 'esp32s3'")
    ctx.comprobar(matriz_ci(sintetico) == ["esp32dev", "native"] and matriz_ci(en_bloque) == ["esp32dev", "esp32s3"],
                  "el lector de la matriz detecta entornos de más (comprobación del propio caso)", (matriz_ci(sintetico), matriz_ci(en_bloque)))
    texto = (RAIZ / ".github/workflows/firmware-build-release.yml").read_text(encoding="utf-8-sig", errors="replace")
    matriz, activos = matriz_ci(texto), entornos_activos()
    placas = {"esp32c3supermini", "esp32dev", "esp32s3"}
    ctx.evidencia(f"matriz={matriz} · activos en platformio.ini={sorted(activos)}")
    ctx.comprobar("esp32dev" in activos, "esp32dev está activo en platformio.ini", sorted(activos))
    ctx.comprobar(sorted(matriz) == sorted(placas & activos), "la matriz son los entornos de placa activos, sin repetidos, "
                  "sin native, depuración ni variantes de backend (DT-16)", (matriz, sorted(placas & activos)))
    ctx.comprobar(not re.search(r"^\s*include:", texto, re.MULTILINE), "la matriz no añade entornos con include:")
    comentarios = " ".join(l.strip() for l in texto.splitlines() if l.strip().startswith("#"))
    for e in sorted(placas - activos):
        ctx.comprobar(e in comentarios, f"un comentario dice que {e} se repone al reactivarlo (T-74)", comentarios)
    ctx.comprobar("pio run -e ${{ matrix.environment }}" in texto, "el job compila el entorno de la matriz")


# =====================================================================================================================
# F1
# =====================================================================================================================
def n_activas(ctx):
    return [o for o in gpio_actual(ctx)["outputs"] if o.get("pin", -1) >= 0]


@s.caso("PF-06", "showCount por salida y reset a cero", requisitos=["RF-28"])
def pf06(ctx):
    with guarda(ctx):
        fijar(ctx, power=True, effect="lava_flow")
        time.sleep(2)
        m = metricas(ctx)
        sc = m.get("showCount")
        ctx.comprobar(isinstance(sc, list) and sc and all(es_int(x, 0, 2**32) for x in sc), "showCount es una lista de enteros sin signo", sc)
        ctx.comprobar(len(sc) in (len(n_activas(ctx)), len(gpio_actual(ctx)["outputs"])), "una entrada por salida", sc)
        api(ctx, "POST", "/metrics/reset")
        m2 = metricas(ctx)
        ctx.comprobar(all(x <= 10 for x in m2["showCount"]), "tras el reset showCount vuelve a (casi) cero", m2["showCount"])


@s.caso("PF-07", "Un show() por ciclo y salida", requisitos=["RF-8"])
def pf07(ctx):
    with guarda(ctx):
        fijar(ctx, power=True, effect="lava_flow", effectTransitionMs=0)
        api(ctx, "POST", "/metrics/reset")
        time.sleep(10)
        m = metricas(ctx)
        fr, sc = m["frameCount"], m["showCount"]
        ctx.comprobar(fr > 100, "se renderizaron más de 100 ciclos", fr)
        for i, x in enumerate(sc[:len(n_activas(ctx))] or sc):
            ctx.comprobar(x <= fr + 1, f"salida {i}: nunca más de un show() por ciclo ({x} ≤ {fr})", x)
            ctx.comprobar(x >= 0.9 * fr, f"salida {i}: con frames que cambian, uno por ciclo ({x} ≥ 0,9·{fr})", x)


@s.caso("PF-08", "Durante una transición, un show() por ciclo", requisitos=["RF-8"])
def pf08(ctx):
    # Tolerancia de lectura: /metrics copia showCount con el mutex de render y lee frameCount después, ya sin él, y
    # frameCount sube tras soltarlo. Cada lectura puede desfasarse ±1 ciclo; la diferencia entre dos lecturas, ±2.
    tolerancia = 2
    with guarda(ctx):
        activas = [i for i, o in enumerate(gpio_actual(ctx)["outputs"]) if o.get("pin", -1) >= 0]
        ctx.comprobar(bool(activas), "hay al menos una salida activa", activas)
        fijar(ctx, power=True, effect="lava_flow", effectTransitionMs=1500, effectTransitionStyle="fade",
              primaryColors=tres("#FF0000"))
        api(ctx, "POST", "/metrics/reset")
        fijar(ctx, effect="fixed")
        m0 = metricas(ctx)
        for i in range(30):
            fijar(ctx, effect=["lava_flow", "gradient", "fixed"][i % 3])  # transición siempre en curso
            time.sleep(0.5)
        m1 = metricas(ctx)
        ciclos = m1["frameCount"] - m0["frameCount"]
        ctx.comprobar(ciclos > 100, "se renderizaron más de 100 ciclos entre las dos lecturas", ciclos)
        for i in activas:
            envios = m1["showCount"][i] - m0["showCount"][i]
            ctx.evidencia(f"salida {i}: Δ showCount={envios}, Δ frameCount={ciclos}")
            ctx.comprobar(abs(envios - ciclos) <= tolerancia,
                          f"salida {i}: Δ showCount {envios} = Δ frameCount {ciclos} (±{tolerancia})", envios - ciclos)
            ctx.comprobar(m1["showCount"][i] <= m1["frameCount"] + 1, f"salida {i}: nunca más de un show() por ciclo",
                          (m1["showCount"][i], m1["frameCount"]))


@s.caso("PF-09", "Volcado de un Fijo naranja en orden lógico", requisitos=["RF-28"], tipo="mixta")
def pf09(ctx):
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        fijo(ctx, "#FF8000", 255)
        px = pixeles(ctx, 0, 10)
        ctx.comprobar(len(set(px)) == 1, "los píxeles del Fijo son iguales", px)
        r, g, b = px[0][:3]
        ctx.comprobar(r > g > b == 0 and g <= 128, "orden lógico R > G > B y sin pasar de lo pedido (255,128,0)", px[0])
        if ctx.config.get("hay_tira"):
            ctx.confirmar("¿La tira se ve naranja?")


@s.caso("PF-10", "debug/pixels con parámetros inválidos", requisitos=["RF-28"])
def pf10(ctx):
    malos = [{"output": 0, "count": 0}, {"output": 0, "count": 301}, {"output": 0, "count": -1}, {"output": 9, "count": 5},
             {"output": -1, "count": 5}, {"output": 0, "count": "x"}, {"output": 0, "count": None}, {}]
    for cuerpo in malos:
        j, vistas = serie_cmd(ctx, "GET /api/v1/debug/pixels " + json.dumps(cuerpo), 3.0)
        if j is None:
            raise Bloqueo("sin respuesta por Serie: " + " | ".join(vistas[-2:]))
        ctx.comprobar("invalid_parameter" in json.dumps(j) and j.get("ok") is not True, f"{cuerpo} → invalid_parameter", j)
    pixeles(ctx, 0, 1)
    vivo(ctx)


@s.caso("PF-11", "debug/pixels en los límites de count", requisitos=["RF-28"])
def pf11(ctx):
    n = gpio_actual(ctx)["outputs"][0]["ledCount"]
    ctx.comprobar(len(pixeles(ctx, 0, 1)) == 1, "count 1 devuelve 1 píxel")
    m = min(300, n)
    ctx.comprobar(len(pixeles(ctx, 0, m)) == m, f"count {m} devuelve {m} píxeles")
    j = volcado(ctx, 0, 300)
    ctx.comprobar(j.get("ok") is True and len(j["pixels"]) <= 300 or "invalid_parameter" in json.dumps(j),
                  "count 300 con ledCount menor: respuesta coherente (P-9)", j)


@s.caso("PF-12", "Tramas hostiles por Serie", requisitos=["RF-28"])
def pf12(ctx):
    sp = puerto(ctx)
    for etiqueta, trama in vh.serie_hostil():
        sp.write(trama)
        time.sleep(0.4)
        ctx.paso(f"trama «{etiqueta}» enviada")
    sp.write(b"\n")
    time.sleep(0.5)
    vivo(ctx)
    ctx.comprobar(len(pixeles(ctx, 0, 1)) == 1, "la siguiente orden correcta responde (R6)")


@s.caso("PF-13", "Los 22 efectos dan un volcado no vacío", requisitos=["RF-28"])
def pf13(ctx):
    ids = efectos(ctx)
    ctx.comprobar(len(set(ids)) == 22 == len(ids), "el catálogo lista 22 efectos distintos", (len(ids), ids))
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        n = gpio_actual(ctx)["outputs"][0]["ledCount"]
        fijar(ctx, power=True, brightness=200, effectTransitionMs=0, primaryColors=["#FF0000", "#00FF00", "#0000FF"])
        apagados = []
        for e in ids:
            fijar(ctx, effect=e)
            # Varias muestras: un parpadeo o un destello puede estar apagado en un instante concreto.
            fin, luz = time.time() + 3, False
            time.sleep(0.6)
            while not luz and time.time() < fin:
                luz = any(max(p[:3]) > 0 for p in pixeles(ctx, 0, min(300, n)))
            if not luz:
                apagados.append(e)
        ctx.comprobar(not apagados, "ningún efecto deja el volcado todo a ceros (los de audio necesitan sonido)", apagados)
        vivo(ctx)


@s.caso("PF-14", "Efecto inexistente", requisitos=["RF-28"])
def pf14(ctx):
    with guarda(ctx):
        for campo, valor in [("effect", "no_existe"), ("effect", ""), ("effectId", 256), ("effectId", -1), ("effect", 99999)]:
            antes = leer_estado(ctx)
            est, r = api(ctx, "PATCH", "/state", {campo: valor})
            rechaza(ctx, est, r, texto=f"{campo}={valor!r}: ")
            d = leer_estado(ctx)
            ctx.comprobar(d.get("effect") == antes.get("effect") and d.get("effectId") == antes.get("effectId"), "el efecto activo no cambia")


@s.caso("PF-15", "Ganancia reactiva nunca por encima del brillo elegido", requisitos=["RF-6"])
def pf15(ctx):
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        for e in ["stellar_twinkle", "trig_ribbon", "bouncing_physics", "audio_spectrum"]:
            for b in (30, 50, 255):
                fijar(ctx, power=True, effect=e, brightness=b, reactiveToAudio=True, primaryColors=tres("#FFFFFF"), effectTransitionMs=0)
                time.sleep(0.5)
                mx = 0
                for _ in range(8):
                    for p in pixeles(ctx, 0, 30):
                        mx = max(mx, *p[:3])
                ctx.comprobar(mx <= b, f"{e} brillo {b}: canal máximo {mx} ≤ {b}", mx)


@s.variantes("PF-16", "Brillo en los límites", etiquetas([0, 1, 254, 255, -1, 256, 2**31 - 1, 2**31, 2**63 - 1, -(2**63)]), requisitos=["RF-6"])
def pf16(ctx, v):
    campo_state(ctx, "brightness", v, es_int(v, 0, 255))


@s.variantes("PF-17", "Brillo con tipos inválidos", etiquetas(["abc", True, [], {}, 5.5, "100"]) + [("null", None)], requisitos=["RF-6"])
def pf17(ctx, v):
    campo_state(ctx, "brightness", v, False, ignorable=v is None)


@s.variantes("PF-18", "Brillo con números hostiles", vh.numeros_hostiles(), requisitos=["RF-6"])
def pf18(ctx, v):
    campo_state(ctx, "brightness", v, es_int(v, 0, 255))


def muestrear(ctx, segundos, n=10, salida=0):
    t0, out = time.time(), []
    while time.time() - t0 < segundos:
        out.append(pixeles(ctx, salida, n))
    return out


def limite_con_escala(ctx):
    """Activa el límite de potencia con un máximo que fuerza escala < 1 (aprox. 0,5) en las salidas configuradas."""
    g = gpio_actual(ctx)
    leds = sum(o["ledCount"] for o in g["outputs"] if o.get("pin", -1) >= 0 and "digital" not in o.get("ledType", "").lower())
    consumo = leds * g["power"]["milliAmpsPerLedBase"]
    if consumo <= 200:
        raise Bloqueo(f"con {leds} LEDs ({consumo} mA) el límite mínimo de 200 mA no recorta: configura más LEDs")
    sin_potencia(ctx, True, min(50000, max(200, consumo // 2)))


def transicion(ctx, estilo, de, a, n):
    """Prepara 'de' (efecto fijo), cambia a 'a' (gradiente de un color) y devuelve origen, destino y las muestras."""
    fijar(ctx, power=True, effectTransitionMs=1000, effectTransitionStyle=estilo, sectionCount=1, brightness=255)
    fijar(ctx, effect="fixed", primaryColors=tres(de))
    time.sleep(1.8)
    origen = pixeles(ctx, 0, n)
    fijar(ctx, effect="gradient", primaryColors=tres(a))
    muestras = muestrear(ctx, 1.4, n)
    time.sleep(1.2)
    return origen, pixeles(ctx, 0, n), muestras


def hubo_intermedio(origen, destino, muestras):
    """Sin ningún instante a medias el caso no demuestra nada: queda bloqueado, no pasa."""
    if not any(m != origen and m != destino for m in muestras):
        raise Bloqueo("ninguna muestra cayó a mitad de la transición: repite el caso")


@s.caso("PF-19", "Transición fade sin doble límite de potencia", requisitos=["RF-7"], tipo="mixta")
def pf19(ctx):
    with guarda(ctx, gpio=True):
        limite_con_escala(ctx)
        n = min(10, gpio_actual(ctx)["outputs"][0]["ledCount"])
        o, d, ms = transicion(ctx, "fade", "#FFFFFF", "#FFFFFF", n)
        ctx.comprobar(len(ms) >= 3, "se tomaron al menos 3 muestras durante la transición", len(ms))
        for k, m in enumerate(ms):
            for i, p in enumerate(m):
                for c in range(3):
                    ctx.comprobar(p[c] >= min(o[i][c], d[i][c]), f"(d) muestra {k} píxel {i}: canal {c} no más oscuro que el color estable", (p, o[i], d[i]))
        o, d, ms = transicion(ctx, "fade", "#FF0000", "#0000FF", n)
        for k, m in enumerate(ms):
            for i, p in enumerate(m):
                for c in range(3):
                    lo, hi = sorted((o[i][c], d[i][c]))
                    ctx.comprobar(lo <= p[c] <= hi, f"(b) muestra {k} píxel {i}: canal {c} entre origen y destino", (lo, p[c], hi))
        hubo_intermedio(o, d, ms)
        if ctx.config.get("hay_tira"):
            ctx.confirmar("¿Has visto la transición sin ningún parpadeo oscuro a mitad?")


@s.caso("PF-20", "Transición wipe: cada píxel es origen o destino", requisitos=["RF-7"], tipo="mixta")
def pf20(ctx):
    with guarda(ctx, gpio=True):
        limite_con_escala(ctx)
        # El wipe recorre las salidas una tras otra: se muestrea la de más LEDs y, a igualdad, la última, que es la
        # que tiene la ventana más ancha y más tardía (con 4x50 y 1500 ms, de 1125 a 1500 ms).
        candidatas = [(x["ledCount"], i) for i, x in enumerate(gpio_actual(ctx)["outputs"])
                      if x.get("pin", -1) >= 0 and x["ledCount"] >= 2 and "digital" not in x.get("ledType", "").lower()]
        if not candidatas:
            raise Bloqueo("un wipe necesita una salida activa con al menos 2 LEDs")
        leds, k_salida = max(candidatas)
        n = min(150, leds)
        ctx.evidencia(f"wipe muestreado en la salida {k_salida} ({n} de {leds} LEDs)")
        fijar(ctx, power=True, effectTransitionMs=1500, effectTransitionStyle="wipe", sectionCount=1, brightness=255)
        fijar(ctx, effect="fixed", primaryColors=tres("#FF0000"))
        time.sleep(1.8)
        o = pixeles(ctx, k_salida, n)
        fijar(ctx, effect="gradient", primaryColors=tres("#0000FF"))
        ms = muestrear(ctx, 1.9, n, k_salida)
        time.sleep(1.2)
        d = pixeles(ctx, k_salida, n)
        ctx.comprobar(o != d, "origen y destino difieren", (o[:3], d[:3]))
        ctx.evidencia(f"muestras: {len(ms)}, a medias: {sum(m != o and m != d for m in ms)}")
        ctx.comprobar(len(ms) >= 3, "al menos 3 muestras", len(ms))
        for k, m in enumerate(ms):
            for i, p in enumerate(m):
                ctx.comprobar(p == o[i] or p == d[i], f"(c) muestra {k} píxel {i} es el de origen o el de destino", (p, o[i], d[i]))
        hubo_intermedio(o, d, ms)
        if ctx.config.get("hay_tira"):
            ctx.confirmar("¿Has visto el barrido de rojo a azul sin otros colores?")


@s.variantes("PF-21", "effectTransitionMs en los límites", etiquetas([0, 1, 1499, 1500, -1, 1501, 2**31 - 1, 2**63 - 1, -(2**63)]), requisitos=["RF-7"])
def pf21(ctx, v):
    campo_state(ctx, "effectTransitionMs", v, es_int(v, 0, 1500))


@s.variantes("PF-22", "effectTransitionMs con tipos inválidos", etiquetas(["abc", True, [], {}, 5.5]) + [("null", None)], requisitos=["RF-7"])
def pf22(ctx, v):
    campo_state(ctx, "effectTransitionMs", v, False, ignorable=v is None)


@s.variantes("PF-23", "effectTransitionMs con números hostiles", vh.numeros_hostiles(), requisitos=["RF-7"])
def pf23(ctx, v):
    campo_state(ctx, "effectTransitionMs", v, es_int(v, 0, 1500))


@s.variantes("PF-24", "effectTransitionStyle inválido", etiquetas(["dissolve", "", 3, [], "fade;wipe"]) + [("null", None)], requisitos=["RF-7"])
def pf24(ctx, v):
    campo_state(ctx, "effectTransitionStyle", v, False, ignorable=v is None)


@s.variantes("PF-25", "Colores inválidos", etiquetas(["#GGGGGG", "#FFF", "red", "#FF00001", -1, [], ["#12"]]), requisitos=["RF-3"])
def pf25(ctx, v):
    # Con 3 elementos (salvo la lista vacía) el rechazo se debe al color inválido y no al tamaño de la lista.
    lista = v if isinstance(v, list) else [v]
    campo_state(ctx, "primaryColors", (lista + ["#000000"] * 2)[:3] if lista else lista, False)


@s.variantes("PF-26", "Colores con textos hostiles", vh.textos_hostiles(), requisitos=["RF-3"])
def pf26(ctx, v):
    campo_state(ctx, "backgroundColor", v, False)
    vivo(ctx)


@s.caso("PF-27", "Cuerpos JSON inválidos", requisitos=["RF-28"])
def pf27(ctx):
    with guarda(ctx, gpio=True):
        for ruta in ["/state", "/config/gpio"]:
            antes = leer_estado(ctx), gpio_actual(ctx)
            for etiqueta, cuerpo in [("sin cerrar", '{"brightness": 5'), ("vacío", ""), ("lista", "[]"), ("null", "null"), ("número", "42")]:
                est, t = raw(ctx, "PATCH", ruta, cuerpo)
                ctx.comprobar(est == 400, f"{ruta} «{etiqueta}»: 400", (est, t[:100]))
                try:
                    j = json.loads(t)
                    ctx.comprobar(j.get("ok") is False and j.get("error") in ("invalid_json", "invalid_payload", "invalid_parameter"),
                                  "código estable (invalid_json / invalid_payload)", j)
                except ValueError:
                    ctx.comprobar(False, "la respuesta es JSON", t[:100])
            ctx.comprobar((leer_estado(ctx), gpio_actual(ctx)) == antes, "nada cambió (R2)")


@s.caso("PF-28", "JSON hostiles contra PATCH /state", requisitos=["RF-28"])
def pf28(ctx):
    with guarda(ctx):
        for etiqueta, cuerpo in vh.json_hostiles():
            est, t = raw(ctx, "PATCH", "/state", cuerpo)
            ctx.sin_fallo_interno(t or "")
            ctx.comprobar(est in (None, 200, 400, 413), f"«{etiqueta}»: respuesta controlada", (est, (t or "")[:80]))
            vivo(ctx)
            fijar(ctx, brightness=100)  # R6: la siguiente operación correcta funciona


@s.caso("PF-29", "Cuerpos grandes", requisitos=["RF-28"])
def pf29(ctx):
    tamanos = [1024, 16 * 1024, 64 * 1024] + ([1_000_000] if ctx.config.get("probar_1mb") else [])
    with guarda(ctx):
        for t in tamanos:
            est, txt = raw(ctx, "PATCH", "/state", json.dumps({"relleno": "a" * t, "brightness": 100}), timeout=30)
            ctx.comprobar(est in (None, 200, 400, 413), f"{t} B: respuesta controlada o conexión cortada", est)
            time.sleep(1)
            vivo(ctx)
            fijar(ctx, brightness=100)


@s.caso("PF-30", "Ráfaga de cambios de efecto con transición", requisitos=["RF-8"])
def pf30(ctx):
    with guarda(ctx):
        fijar(ctx, power=True, effectTransitionMs=1500, effectTransitionStyle="fade")
        api(ctx, "POST", "/metrics/reset")
        efs = ["fixed", "lava_flow", "triple_chase", "gradient", "polar_ice", "breath_fixed"]
        h0 = None
        for i in range(60):
            fijar(ctx, effect=efs[i % len(efs)])
            time.sleep(0.25)
            if i == 2:
                h0 = metricas(ctx)["heapMinFreeBytes"]
        m = vivo(ctx)
        for x in m["showCount"]:
            ctx.comprobar(x <= m["frameCount"] + 1, "showCount ≤ frameCount", (x, m["frameCount"]))
        ctx.comprobar(h0 - m["heapMinFreeBytes"] <= 2048, "heapMinFreeBytes baja ≤ 2048 B", (h0, m["heapMinFreeBytes"]))


@s.caso("PF-31", "Suma saturada en el cruce de dos luces (UAT-3)", requisitos=["RF-3"], tipo="mixta")
def pf31(ctx):
    with guarda(ctx):
        fijar(ctx, power=True, effect="gradient_meteor", brightness=200, primaryColors=tres("#FF0000", "#00FF00"), effectSpeed=40)
        ctx.instruccion("Mira la tira con Gradient Meteor: dos luces (roja y verde) se cruzan.")
        ctx.confirmar("¿En el cruce el píxel es más claro que cada una de las dos luces, sin mancha oscura?")


@s.caso("PF-32", "Blur simétrico (UAT-4)", requisitos=["RF-4"], tipo="mixta")
def pf32(ctx):
    with guarda(ctx):
        fijar(ctx, power=True, effect="scanning_pulse", brightness=200, primaryColors=tres("#FFFFFF"), effectSpeed=20)
        ctx.instruccion("Mira el pulso de Scanning Pulse (lento) y su difuminado.")
        ctx.confirmar("¿La luz difuminada se reparte igual a izquierda y a derecha del píxel, sin correrse hacia un lado?")


@s.caso("PF-33", "Con música y brillo 30 nada supera 30 (UAT-6)", requisitos=["RF-6"], tipo="mixta")
def pf33(ctx):
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        ctx.instruccion("Pon música fuerte cerca del micrófono y asegúrate de que el micrófono está activo en la configuración.")
        for e in ["stellar_twinkle", "audio_spectrum"]:
            fijar(ctx, power=True, effect=e, brightness=30, reactiveToAudio=True, primaryColors=tres("#FFFFFF"))
            mx = 0
            for m in muestrear(ctx, 6, 30):
                mx = max([mx] + [max(p[:3]) for p in m])
            ctx.comprobar(mx <= 30, f"{e}: máximo {mx} ≤ 30", mx)
            ctx.comprobar(mx > 0, f"{e}: hay luz (la música llegó)", mx)


@s.caso("PF-34", "La cuarta salida de Audio Spectrum se dibuja (UAT-9)", requisitos=["RF-9"], tipo="mixta")
def pf34(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True):
        outs = [salida(base, p, 10) for p in (16, 17, 18, 19)]
        intento_gpio(ctx, outs, True)
        sin_potencia(ctx, False)
        ctx.instruccion("Pon música fuerte cerca del micrófono (micrófono activo).")
        # Colores explícitos: con un primario negro guardado la cuarta salida saldría apagada sin ser un fallo.
        fijar(ctx, power=True, effect="audio_spectrum", brightness=200, primaryColors=tres("#FFFFFF"),
              effectTransitionMs=0)
        vistos = [0, 0, 0, 0]
        t0 = time.time()
        while time.time() - t0 < 8:
            for i in range(4):
                if any(max(p[:3]) > 0 for p in pixeles(ctx, i, 10)):
                    vistos[i] += 1
        ctx.evidencia(f"muestras con luz por salida: {vistos}")
        ctx.comprobar(vistos[3] > 0, "la cuarta salida muestra luz (banda 0 repetida, RN-6)", vistos)


@s.variantes("PF-35", "reactiveToAudio con tipos inválidos", etiquetas(["yes", 2, [], "true"]) + [("null", None)], requisitos=["RF-6"])
def pf35(ctx, v):
    campo_state(ctx, "reactiveToAudio", v, False, ignorable=v is None)


@s.caso("PF-36", "[Informativo] 30 s de DDP con reconfiguración de ledCount por segundo (UAT-1, limitación conocida)", requisitos=["RF-1"])
def pf36(ctx):
    base, g = base_un(ctx)
    n0 = base["ledCount"]
    with guarda(ctx, gpio=True, sync=True):
        modo_ddp(ctx)
        m0 = vivo(ctx)
        datos = bytes([60, 60, 60]) * n0
        errores, ultimo = 0, time.time()
        inicio = time.time()
        k = 0
        while time.time() - inicio < 30:
            ddp(ctx, datos)
            time.sleep(0.03)
            if time.time() - ultimo >= 1:
                ultimo = time.time()
                k += 1
                try:
                    api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": [dict(base, ledCount=n0 if k % 2 else n0 + 10)]}}, timeout=5)
                except Bloqueo:
                    errores += 1
        try:
            m1 = metricas(ctx)
            reinicio = m1.get("uptimeMs", 0) < m0.get("uptimeMs", 0)
            baja = m0["heapMinFreeBytes"] - m1["heapMinFreeBytes"]
            nota = f"reinicio={reinicio}, bajada de heapMinFreeBytes={baja} B, peticiones sin respuesta={errores}"
        except Bloqueo:
            nota = f"la placa no respondió al terminar (peticiones sin respuesta={errores})"
        ESTADO["uptime"] = 0
        ctx.observaciones.append("Informativo, no bloquea (decisión del usuario 2026-11-29): " + nota)
        ctx.evidencia(nota)


@s.variantes("PF-37", "fftSize válidos", etiquetas([256, 512, 1024, 2048]), requisitos=["RF-38"])
def pf37(ctx, v):
    with guarda(ctx, mic=True, estado=False):
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"fftSize": v}})
        ctx.comprobar(est == 200, f"fftSize {v} responde 200", (est, r))
        ctx.comprobar(mic_actual(ctx).get("fftSize") == v, "se guarda")


@s.variantes("PF-38", "fftSize inválidos", etiquetas([300, 0, -1, 4096, "512"]), requisitos=["RF-38"])
def pf38(ctx, v):
    with guarda(ctx, mic=True, estado=False):
        antes = mic_actual(ctx)
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"fftSize": v}})
        rechaza(ctx, est, r, ["invalid_microphone_fft_size"])
        ctx.comprobar(mic_actual(ctx) == antes, "sin cambios")


@s.variantes("PF-39", "fftSize en el borde del conjunto", etiquetas([255, 256, 2048, 2049]), requisitos=["RF-38"])
def pf39(ctx, v):
    with guarda(ctx, mic=True, estado=False):
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"fftSize": v}})
        if v in (256, 2048):
            ctx.comprobar(est == 200, "aceptado", (est, r))
        else:
            rechaza(ctx, est, r, ["invalid_microphone_fft_size"])


@s.caso("PF-40", "Regresión de contrato: tools/test-api.py", requisitos=["RF-28"])
def pf40(ctx):
    r = ctx.ejecutar([sys.executable, "tools/test-api.py", "--url", ctx.config["url"], "--non-interactive"], timeout=900, cwd=str(RAIZ))
    ctx.sin_fallo_interno(r.stdout + r.stderr)
    ctx.comprobar(r.returncode == 0, "test-api.py termina con éxito", r.returncode)


def escenas():
    return json.loads((RAIZ / "docs/baseline/test-scenes.json").read_text(encoding="utf-8"))["scenes"]


@s.caso("PF-41", "Cinco escenas del baseline dentro de los límites", requisitos=["RNF-1", "RNF-3", "RNF-4"])
def pf41(ctx):
    esc = escenas()
    ctx.comprobar(len(esc) >= 5, "test-scenes.json tiene las cinco escenas", list(esc))
    claves = ["fps", "frameTimeAvgUs", "frameTimeMaxUs", "heapFreeBytes", "heapMinFreeBytes",
              "heapLargestBlockBytes", "renderStackWords", "uptimeMs"]
    lecturas, incumplidos = [], []

    def anotar(nombre, momento, m):
        linea = f"{nombre} {momento}: " + " ".join(f"{k}={m.get(k)}" for k in claves)
        lecturas.append(linea)
        ctx.paso(linea)

    def valorar(condicion, descripcion, obtenido=None):
        if condicion:
            ctx.comprobar(True, descripcion)
        else:
            incumplidos.append(f"{descripcion} (obtenido {obtenido})")

    try:
        with guarda(ctx):
            for nombre, e in esc.items():
                fijar(ctx, **e["payload"])
                api(ctx, "POST", "/metrics/reset")
                ctx.paso(f"{nombre}: midiendo 40 s")
                time.sleep(10)
                anotar(nombre, "t10", metricas(ctx))
                time.sleep(30)
                m = metricas(ctx)
                anotar(nombre, "t40", m)
                u, previo = m.get("uptimeMs", 0), ESTADO["uptime"]
                ESTADO["uptime"] = u
                valorar(u >= previo, f"{nombre}: la placa sigue viva y no se ha reiniciado (R1)", (u, previo))
                for clave, cumple, texto in (
                        ("fps", lambda v: v >= 40, "fps ≥ 40"),
                        ("frameTimeAvgUs", lambda v: v <= 8000, "media ≤ 8000 µs"),
                        ("frameTimeMaxUs", lambda v: v <= 15000, "máximo ≤ 15000 µs"),
                        ("heapFreeBytes", lambda v: v >= 30000, "heap libre ≥ 30000 B"),
                        ("renderStackWords", lambda v: v >= 128, "pila ≥ 128 palabras")):
                    v = m.get(clave)
                    valorar(v is not None and cumple(v), f"{nombre}: {texto}", v)
                if "heapLargestBlockBytes" in m:
                    mayor, libre = m["heapLargestBlockBytes"], m.get("heapFreeBytes", 0)
                    valorar(mayor <= libre, f"{nombre}: mayor bloque ≤ libre", (mayor, libre))
    finally:
        # Una sola evidencia: el informe .md solo muestra las tres últimas. También si el caso se interrumpe.
        ctx.evidencia("\n".join(lecturas))
    ctx.comprobar(not incumplidos, "las cinco escenas dentro de los límites: " + "; ".join(incumplidos))


@s.caso("PF-42", "Lava Flow 10 minutos sin fuga de heap", requisitos=["RNF-5"])
def pf42(ctx):
    with guarda(ctx):
        fijar(ctx, power=True, effect="lava_flow")
        api(ctx, "POST", "/metrics/reset")
        ctx.paso("AVISO: este caso espera 10 minutos sin más mensajes salvo la lectura a los 60 s; no lo interrumpas")
        time.sleep(60)
        h60 = metricas(ctx)["heapMinFreeBytes"]
        ctx.paso(f"h60: heapMinFreeBytes={h60}; quedan 9 minutos")
        ctx.evidencia(f"h60 (60 s): heapMinFreeBytes={h60}")
        time.sleep(540)
        m = vivo(ctx)
        final = m["heapMinFreeBytes"]
        resumen = f"final (600 s): heapMinFreeBytes={final}; h60={h60}; bajada={h60 - final} B"
        ctx.paso(resumen)
        ctx.evidencia(resumen)
        ctx.comprobar(h60 - m["heapMinFreeBytes"] <= 2048, "heapMinFreeBytes baja ≤ 2048 B", (h60, m["heapMinFreeBytes"]))


# =====================================================================================================================
# F2: validación de pines y configuración
# =====================================================================================================================
@s.caso("PF-43", "Pin válido y desactivación con -1", requisitos=["RF-15"])
def pf43(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True):
        for pin in (16, -1):
            intento_gpio(ctx, [salida(base, pin, 10)], True)
            ctx.comprobar(gpio_actual(ctx)["outputs"][0]["pin"] == pin, f"la salida 0 queda en el pin {pin}")


@s.variantes("PF-44", "Pines de flash, inexistentes y de solo entrada",
             [(f"pin {p}", p) for p in [6, 7, 8, 9, 10, 11, 20, 24, 28, 29, 30, 31, 34, 35, 36, 37, 38, 39]], requisitos=["RF-15", "RF-16", "RF-21"])
def pf44(ctx, p):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        pref = ["pin_input_only_output_0"] if p in range(34, 40) else ["pin_reserved_output_0", "invalid_pin_output_0"]
        intento_gpio(ctx, [salida(base, p, 10)], False, pref)


@s.variantes("PF-45", "Pin en los límites", etiquetas([-2, -1, 0, 1, 33, 34, 39, 40, 127, 128, 200, 255, 256, 2**31, 2**63]), requisitos=["RF-15"])
def pf45(ctx, p):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, p, 10)], pin_ok(p), ["invalid_pin_output_0", "pin_reserved_output_0", "pin_input_only_output_0"])


@s.variantes("PF-46", "Pin con valores hostiles", vh.numeros_hostiles() + etiquetas([None, [], {}, "16", 16.0, True]), requisitos=["RF-15"])
def pf46(ctx, p):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, p, 10)], pin_ok(p), controlado=p is None)


@s.variantes("PF-47", "Pines de arranque aceptados con aviso", etiquetas([0, 2, 12, 15]), requisitos=["RF-17"])
def pf47(ctx, p):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        est, r = intento_gpio(ctx, [salida(base, p, 10)], True)
        ctx.comprobar("boot_pin_output_0" in (r.get("warnings") or []), "warnings incluye boot_pin_output_0", r)
        ctx.comprobar(gpio_actual(ctx)["outputs"][0]["pin"] == p, "la configuración queda aplicada")


@s.variantes("PF-48", "Más de cuatro salidas", etiquetas([5, 8]), requisitos=["RF-19"])
def pf48(ctx, k):
    base, _ = base_un(ctx)
    pins = [16, 17, 18, 19, 21, 22, 23, 25]
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, pins[i], 10) for i in range(k)], False, ["too_many_outputs"])


@s.caso("PF-49", "Número de salidas en los límites", requisitos=["RF-19"])
def pf49(ctx):
    base, _ = base_un(ctx)
    pins = [16, 17, 18, 19]
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, pins[i], 10) for i in range(4)], True)
        ctx.comprobar(len(gpio_actual(ctx)["outputs"]) == 4, "quedan 4 salidas")
        intento_gpio(ctx, [salida(base, 16, 10)], True)
        intento_gpio(ctx, [salida(base, 16 + i % 4, 10) for i in range(100)], False, ["too_many_outputs"])
        intento_gpio(ctx, [], False, controlado=True)


@s.variantes("PF-50", "outputs con forma hostil", etiquetas(["texto", {"a": 1}, None, 5, [1, "a", None, []], [[]], [{"pin": "x"}]]), requisitos=["RF-19"])
def pf50(ctx, v):
    with guarda(ctx, gpio=True, estado=False):
        antes = gpio_actual(ctx)
        est, r = api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": v}})
        ctx.comprobar(est in (200, 400), "respuesta controlada (R1, R3)", est)
        despues = gpio_actual(ctx)
        if est == 400:
            ctx.comprobar(despues == antes, "sin cambios (R2)")
        else:
            ctx.comprobar(config_valida(despues), "configuración resultante válida", despues)
        vivo(ctx)


def mic_base(ctx, ws=27):
    est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"enabled": True, "pins": {"bclk": 25, "ws": ws, "din": 32}}})
    if est != 200:
        raise Bloqueo(f"no se pudo activar el micrófono en 25/{ws}/32: {est} {r}")


@s.caso("PF-51", "Choque entre salida LED y pines del micrófono", requisitos=["RF-18"])
def pf51(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, mic=True, estado=False):
        intento_gpio(ctx, [salida(base, 16, 10)], True)
        mic_base(ctx)
        for nombre, pin in (("bclk", 25), ("ws", 27), ("din", 32)):
            intento_gpio(ctx, [salida(base, pin, 10)], False, ["pin_conflict_"])
        antes = mic_actual(ctx)
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"pins": {"ws": 16}}})
        rechaza(ctx, est, r, ["pin_conflict_"], "micrófono sobre pin LED: ")
        ctx.comprobar(mic_actual(ctx) == antes, "micrófono sin cambios")
        api(ctx, "PATCH", "/config/microphone", {"microphone": {"enabled": False, "pins": {"ws": 16}}})
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"enabled": True}})
        rechaza(ctx, est, r, ["pin_conflict_"], "activar el micrófono sobre un pin LED: ")


@s.caso("PF-52", "Intercambio válido de pines por perfil (5 ↔ 4)", requisitos=["RF-18"])
def pf52(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, mic=True, estado=False, perfil=True):
        intento_gpio(ctx, [salida(base, 4, 10)], True)
        api(ctx, "PATCH", "/config/microphone", {"microphone": {"enabled": True, "pins": {"bclk": 25, "ws": 5, "din": 32}}})
        perfil = {"id": "pf52_swap", "name": "PF-52", "gpio": {"outputs": [salida(base, 5, 10)]},
                  "microphone": {"enabled": True, "pins": {"bclk": 25, "ws": 4, "din": 32}}}
        try:
            est, r = api(ctx, "POST", "/profiles/save", {"profile": perfil})
            if est != 200:
                raise Bloqueo(f"el firmware no admite este perfil con micrófono (P-6): {est} {r}")
            est, r = api(ctx, "POST", "/profiles/apply", {"profile": {"id": "pf52_swap"}, "id": "pf52_swap"})
            ctx.comprobar(est == 200 and r.get("ok") is True, "el intercambio válido se acepta", (est, r))
            ctx.comprobar(gpio_actual(ctx)["outputs"][0]["pin"] == 5 and mic_actual(ctx)["pins"]["ws"] == 4, "LED en 5 y ws en 4")
        finally:
            api(ctx, "POST", "/profiles/delete", {"profile": {"id": "pf52_swap"}})


@s.variantes("PF-53", "Pines del micrófono en los límites (micrófono activo)", etiquetas([-2, -1, 0, 1, 6, 11, 34, 39, 40, 127, 200, 256]), requisitos=["RF-27"])
def pf53(ctx, v):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, mic=True, estado=False):
        intento_gpio(ctx, [salida(base, 16, 10)], True)
        mic_base(ctx)
        antes = mic_actual(ctx)
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"pins": {"ws": v}}})
        if 34 <= v <= 39:
            ctx.comprobar(est in (200, 400), "34–39: respuesta controlada (P-3)", est)
        elif pin_ok(v):
            ctx.comprobar(est == 200, f"pin {v} válido: aceptado", (est, r))
        else:
            rechaza(ctx, est, r)
            ctx.comprobar(mic_actual(ctx) == antes, "sin cambios")


@s.variantes("PF-54", "Pines del micrófono con valores hostiles", vh.numeros_hostiles() + etiquetas([None, "27", [], {}]), requisitos=["RF-27"])
def pf54(ctx, v):
    with guarda(ctx, mic=True, estado=False):
        mic_base(ctx)
        antes = mic_actual(ctx)
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"pins": {"din": v}}})
        if pin_ok(v) or v is None:
            ctx.comprobar(est in (200, 400), "respuesta controlada", est)
        else:
            rechaza(ctx, est, r)
            ctx.comprobar(mic_actual(ctx) == antes, "sin cambios (R2)")
        vivo(ctx)


@s.caso("PF-55", "Pines del micrófono solo se validan con él activo", requisitos=["RF-27"])
def pf55(ctx):
    with guarda(ctx, mic=True, estado=False):
        api(ctx, "PATCH", "/config/microphone", {"microphone": {"enabled": False}})
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"pins": {"ws": 7}}})
        ctx.comprobar(est == 200, "pin 7 con el micrófono desactivado se acepta", (est, r))
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"enabled": True}})
        rechaza(ctx, est, r, texto="activarlo con ws=7: ")
        ctx.comprobar(mic_actual(ctx).get("enabled") is False, "sigue desactivado")


@s.caso("PF-56", "PATCH del micrófono de fábrica conserva Gledopto y sobrevive al reinicio", requisitos=["RF-27"], tipo="automática")
def pf56(ctx):
    with guarda(ctx, mic=True, estado=False):
        antes = mic_actual(ctx)
        est, r = api(ctx, "PATCH", "/config/microphone", {"gainPercent": 50})
        ctx.comprobar(est == 200, "PATCH {gainPercent:50} responde 200", (est, r))
        despues = mic_actual(ctx)
        ctx.comprobar(despues.get("profileId") == antes.get("profileId"), "el perfil de micrófono se conserva", (antes.get("profileId"), despues.get("profileId")))
        reiniciar(ctx)
        tras = mic_actual(ctx)
        ctx.comprobar(tras.get("gainPercent") == 50 and tras.get("pins") == antes.get("pins") and tras.get("profileId") == antes.get("profileId"),
                      "tras reiniciar no vuelve a los valores por defecto", tras)


@s.caso("PF-57", "Choque del sensor de temperatura con una salida LED", requisitos=["RF-18"])
def pf57(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, mic=True, estado=False):
        intento_gpio(ctx, [salida(base, 16, 10)], True)
        intento_gpio(ctx, [salida(base, 16, 10)], False, ["pin_conflict_"], extra={"power": {"thermalThrottlingEnabled": True, "temperatureSensorPin": 16}})
        intento_gpio(ctx, [salida(base, 16, 10)], True, extra={"power": {"thermalThrottlingEnabled": False, "temperatureSensorPin": 16}})
        mic_base(ctx)
        intento_gpio(ctx, [salida(base, 16, 10)], False, ["pin_conflict_"], extra={"power": {"thermalThrottlingEnabled": True, "temperatureSensorPin": 27}})


@s.variantes("PF-58", "temperatureSensorPin en los límites", etiquetas([-2, -1, 0, 6, 11, 33, 34, 39, 40, 127, 200, 256]), requisitos=["RF-18"])
def pf58(ctx, v):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, 16, 10)], pin_ok(v), ["invalid_pin", "pin_reserved", "pin_input_only", "invalid_temperature"],
                     extra={"power": {"thermalThrottlingEnabled": True, "temperatureSensorPin": v}}, controlado=34 <= v <= 39)


@s.variantes("PF-59", "temperatureSensorPin con valores hostiles", vh.numeros_hostiles() + etiquetas([None, "16", [], {}]), requisitos=["RF-18"])
def pf59(ctx, v):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, 16, 10)], pin_ok(v), extra={"power": {"thermalThrottlingEnabled": True, "temperatureSensorPin": v}},
                     controlado=v is None)


@s.variantes("PF-60", "Booleanos de activación con tipos inválidos", etiquetas(["yes", 2, [], "true"]), requisitos=["RF-27"])
def pf60(ctx, v):
    with guarda(ctx, gpio=True, mic=True, estado=False):
        antes = (mic_actual(ctx), gpio_actual(ctx))
        est, r = api(ctx, "PATCH", "/config/microphone", {"microphone": {"enabled": v}})
        rechaza(ctx, est, r, texto="micrófono.enabled: ")
        est, r = api(ctx, "PATCH", "/config/gpio", {"gpio": {"power": {"thermalThrottlingEnabled": v}}})
        rechaza(ctx, est, r, texto="thermalThrottlingEnabled: ")
        ctx.comprobar((mic_actual(ctx), gpio_actual(ctx)) == antes, "sin cambios")


def presupuesto(ctx):
    t = ctx.config.get("presupuesto_leds")
    if not es_int(t, 1, 10**6):
        raise Bloqueo("falta presupuesto_leds (T de RN-11, se fija en T-36) en config.json")
    return t


def total_modelo(outs, picos):
    return sum(max(o["ledCount"], picos.get(i, 0)) for i, o in enumerate(outs) if o.get("pin", -1) >= 0)


@s.caso("PF-61", "Secuencia de presupuesto de LEDs (UAT-20)", requisitos=["RF-20", "RNF-3"])
def pf61(ctx):
    T = presupuesto(ctx)
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        reiniciar(ctx)
        g = gpio_actual(ctx)
        picos = {i: o["ledCount"] for i, o in enumerate(g["outputs"]) if o.get("pin", -1) >= 0}
        pins = [16, 17, 18, 19]
        pasos = [("1500 en la salida 0", [(0, 1500)]), ("10 en la salida 0", [(0, 10)]), ("1500 otra vez", [(0, 1500)]),
                 ("salida 1 a 1500", [(0, 1500), (1, 1500)]), ("4 × 1500", [(i, 1500) for i in range(4)])]
        for nombre, cfg in pasos:
            outs = [salida(base, pins[i], n) for i, n in cfg]
            esperado = total_modelo(outs, picos) <= T
            est, r = intento_gpio(ctx, outs, esperado, ["led_budget_exceeded"])
            ctx.paso(f"{nombre}: esperado {'aceptar' if esperado else 'rechazar'} (T={T})")
            if esperado:
                for i, n in cfg:
                    picos[i] = max(picos.get(i, 0), n)
                time.sleep(2)
                m = vivo(ctx)
                ctx.comprobar(m["heapFreeBytes"] >= 30000, "heapFreeBytes ≥ 30000", m["heapFreeBytes"])
                if "heapLargestBlockBytes" in m:
                    ctx.comprobar(m["heapLargestBlockBytes"] >= 4 * max(n for _, n in cfg) + 8192, "mayor bloque ≥ mayor buffer + 8192", m["heapLargestBlockBytes"])
    reiniciar(ctx)


@s.variantes("PF-62", "ledCount en los límites", etiquetas([0, 1, 1500, 1501, -1, 65535, 65536, 2**31]), requisitos=["RF-20"])
def pf62(ctx, n):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, 16, n)], es_int(n, 1, 1500))


@s.variantes("PF-63", "ledCount con valores hostiles", vh.numeros_hostiles() + etiquetas([None, "60", [], {}, 60.5, True]), requisitos=["RF-20"])
def pf63(ctx, n):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, 16, n)], es_int(n, 1, 1500), controlado=n is None)


@s.caso("PF-64", "Configuración que supera el presupuesto", requisitos=["RF-20", "RF-21"])
def pf64(ctx):
    T = presupuesto(ctx)
    base, _ = base_un(ctx)
    k = -(-(T + 1) // 1500)
    if k > 4:
        raise Bloqueo(f"T={T} no se puede superar con 4 salidas de 1500 LEDs")
    cuentas = [1500] * (k - 1) + [T + 1 - 1500 * (k - 1)]
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [salida(base, 16 + i, c) for i, c in enumerate(cuentas)], False, ["led_budget_exceeded"])
        vivo(ctx)


@s.caso("PF-65", "Formato de errores, avisos y OpenAPI", requisitos=["RF-21"])
def pf65(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        for outs in ([salida(base, 7, 10)], [salida(base, 16 + i % 4, 10) for i in range(5)]):
            intento_gpio(ctx, outs, False)
        est, r = intento_gpio(ctx, [salida(base, 12, 10)], True)
        ctx.comprobar(isinstance(r.get("warnings"), list) and "error" not in r, "los avisos van en `warnings`, aparte del error", r)
    est, t = raw(ctx, "GET", "/openapi.json", b"")
    ctx.comprobar(est == 200, "GET /openapi.json responde 200", est)
    for codigo in ["too_many_outputs", "led_budget_exceeded", "insufficient_memory", "pin_reserved_output", "pin_conflict", "warnings"]:
        ctx.comprobar(codigo in t, f"el OpenAPI recoge {codigo}")


@s.caso("PF-66", "heapLargestBlockBytes", requisitos=["RF-34"])
def pf66(ctx):
    m = metricas(ctx)
    h = m.get("heapLargestBlockBytes")
    ctx.comprobar(es_int(h, 0, 2**32), "heapLargestBlockBytes es un entero ≥ 0", h)
    ctx.comprobar(h <= m["heapFreeBytes"], "≤ heapFreeBytes", (h, m["heapFreeBytes"]))


def perfil_malo(base, pin):
    return {"id": "pf_malo", "name": "PF malo", "gpio": {"outputs": [salida(base, pin, 10)]}}


@s.caso("PF-67", "configRejectedCount", requisitos=["RF-33"])
def pf67(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False, perfil=True):
        c0 = metricas(ctx).get("configRejectedCount")
        ctx.comprobar(es_int(c0, 0, 2**32), "configRejectedCount existe", c0)
        api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": [salida(base, 7, 10)]}})
        api(ctx, "POST", "/profiles/save", {"profile": perfil_malo(base, 7)})
        api(ctx, "POST", "/profiles/apply", {"profile": {"id": "pf_malo"}, "id": "pf_malo"})
        _, todo = api(ctx, "GET", "/config/all")
        malo = copy.deepcopy(todo)
        (malo.get("gpio") or malo.get("config", {}).get("gpio"))["outputs"][0]["pin"] = 7
        api(ctx, "POST", "/config/all", malo)
        c1 = metricas(ctx)["configRejectedCount"]
        ctx.comprobar(c1 - c0 == 3 or c1 - c0 == 4, "tres rechazos (el perfil rechazado en el guardado o al aplicar) suben el contador", (c0, c1))
        api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": [salida(base, 16, 10)]}})
        ctx.comprobar(metricas(ctx)["configRejectedCount"] == c1, "una configuración válida no cuenta")
        api(ctx, "POST", "/metrics/reset")
        ctx.comprobar(metricas(ctx)["configRejectedCount"] == c1, "POST /metrics/reset no lo pone a cero")
        api(ctx, "POST", "/profiles/delete", {"profile": {"id": "pf_malo"}})
    reiniciar(ctx)
    ctx.comprobar(metricas(ctx)["configRejectedCount"] == 0, "tras reiniciar vale 0")


@s.caso("PF-68", "Perfiles que no validan", requisitos=["RF-21"])
def pf68(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, mic=True, estado=False, perfil=True):
        malos = {"pin 7": perfil_malo(base, 7),
                 "5 salidas": {"id": "pf_malo", "name": "x", "gpio": {"outputs": [salida(base, p, 10) for p in (16, 17, 18, 19, 21)]}}}
        for nombre, p in malos.items():
            antes = (gpio_actual(ctx), metricas(ctx).get("uptimeMs"))
            est, r = api(ctx, "POST", "/profiles/save", {"profile": p})
            if est == 200:
                est, r = api(ctx, "POST", "/profiles/apply", {"profile": {"id": "pf_malo"}, "id": "pf_malo"})
            rechaza(ctx, est, r, ["gpio_", "pin_", "too_many", "led_budget"], f"perfil {nombre}: ")
            ctx.comprobar(gpio_actual(ctx) == antes[0], "la configuración activa no cambia (R2)")
            api(ctx, "POST", "/profiles/delete", {"profile": {"id": "pf_malo"}})


@s.variantes("PF-69", "Perfiles hostiles", vh.json_hostiles()[:9] + [("id con ruta", ("id", "../../x")), ("id con NUL", ("id", "a\x00b")), ("id enorme", ("id", "x" * 100000))],
             requisitos=["RF-21"])
def pf69(ctx, v):
    with guarda(ctx, estado=False, perfil=True):
        _, antes = api(ctx, "GET", "/profiles")
        if isinstance(v, tuple):
            est, t = raw(ctx, "POST", "/profiles/save", json.dumps({"profile": {v[0]: v[1], "name": "x", "gpio": {"outputs": []}}}), 30)
        else:
            est, t = raw(ctx, "POST", "/profiles/save", v)
        ctx.sin_fallo_interno(t or "")
        ctx.comprobar(est in (None, 200, 400, 413), "respuesta controlada", est)
        vivo(ctx)
        if isinstance(v, tuple) and est == 200:
            api(ctx, "POST", "/profiles/delete", {"profile": {"id": v[1]}})
        _, despues = api(ctx, "GET", "/profiles")
        ctx.comprobar(despues == antes or est == 200, "la lista de perfiles no se corrompe (R2)")


def config_all_mod(ctx, mod):
    est, todo = api(ctx, "GET", "/config/all")
    ctx.comprobar(est == 200 and isinstance(todo, dict), "GET /config/all", est)
    malo = copy.deepcopy(todo)
    mod(malo.get("config", malo))
    return todo, malo


@s.variantes("PF-70", "Importación con configuración inválida", [("pin 7", 0), ("5 salidas", 1), ("sección buena y mala", 2)], requisitos=["RF-21"])
def pf70(ctx, caso):
    base, _ = base_un(ctx)

    def mod(c):
        outs = c["gpio"]["outputs"]
        if caso == 0:
            outs[0]["pin"] = 7
        elif caso == 1:
            c["gpio"]["outputs"] = [salida(base, p, 10) for p in (16, 17, 18, 19, 21)]
        else:
            c["gpio"]["outputs"][0]["pin"] = 7
            c.setdefault("general", {})["heartbeatMs"] = 5000
    with guarda(ctx, gpio=True, mic=True, estado=False):
        todo, malo = config_all_mod(ctx, mod)
        antes = api(ctx, "GET", "/config/all")[1]
        est, r = api(ctx, "POST", "/config/all", malo)
        rechaza(ctx, est, r)
        ctx.comprobar(api(ctx, "GET", "/config/all")[1] == antes, "ninguna sección cambió (sin cambios parciales)")


@s.variantes("PF-71", "Importación con JSON hostil", vh.json_hostiles(), requisitos=["RF-21"])
def pf71(ctx, v):
    with guarda(ctx, gpio=True, mic=True, estado=False):
        antes = api(ctx, "GET", "/config/all")[1]
        est, t = raw(ctx, "POST", "/config/all", v)
        ctx.sin_fallo_interno(t or "")
        ctx.comprobar(est in (None, 200, 400, 413), "respuesta controlada", est)
        vivo(ctx)
        if est != 200:
            ctx.comprobar(api(ctx, "GET", "/config/all")[1] == antes, "configuración intacta (R2)")


# ---- arranque con datos inválidos (guiado) --------------------------------------------------------------------------
GEN = RAIZ / "pruebas/funcionales/efectos-y-gpio/_generado"


def preparar_variante(ctx, nombre, mod, perfiles=None):
    est, todo = api(ctx, "GET", "/config/all")
    ctx.comprobar(est == 200, "GET /config/all (base de la variante)", est)
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / ".gitignore").write_text("*\n", encoding="utf-8")
    copia = GEN / "copia-seguridad-config.json"
    if not copia.exists():
        copia.write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
    cfg = copy.deepcopy(todo.get("config", todo))
    mod(cfg)
    (GEN / f"{nombre}-config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    if perfiles is not None:
        (GEN / f"{nombre}-profiles.json").write_text(json.dumps(perfiles, ensure_ascii=False, indent=1), encoding="utf-8")
    return cfg, todo


def arranque(ctx, nombre, cfg, perfiles=False):
    ctx.instruccion(f"Copia {GEN / (nombre + '-config.json')} a data/config.json" +
                    (f" y {GEN / (nombre + '-profiles.json')} a data/profiles.json" if perfiles else "") +
                    ", ejecuta `pio run -e esp32dev -t uploadfs` y reinicia la placa (la copia de seguridad está en "
                    f"{GEN / 'copia-seguridad-config.json'}).")
    reiniciar(ctx, 120)
    est, st = api(ctx, "GET", "/state")
    ctx.comprobar(est == 200, "la placa arranca y responde", est)
    bw = (st.get("state", st)).get("bootWarnings", st.get("bootWarnings"))
    ctx.comprobar(isinstance(bw, list), "GET /state incluye bootWarnings (lista)", bw)
    return gpio_actual(ctx), bw


@s.caso("PF-72", "Arranque con una de tres salidas inválida", requisitos=["RF-31", "RF-32"], tipo="mixta")
def pf72(ctx):
    base, _ = base_un(ctx)

    def mod(c):
        c["gpio"]["outputs"] = [salida(base, 16, 10), salida(base, 7, 10), salida(base, 18, 10)]
    cfg, _ = preparar_variante(ctx, "salida-invalida", mod)
    g, bw = arranque(ctx, "salida-invalida", cfg)
    o = g["outputs"]
    ctx.comprobar([x["pin"] for x in o[:3]] == [16, -1, 18], "salida 1 en −1 y las otras dos conservadas", [x["pin"] for x in o])
    ctx.comprobar("output_disabled_1" in bw, "bootWarnings incluye output_disabled_1", bw)


@s.caso("PF-73", "Arranque con gpio que solo supera el presupuesto", requisitos=["RF-31"], tipo="mixta")
def pf73(ctx):
    T = presupuesto(ctx)
    base, _ = base_un(ctx)
    k = -(-(T + 1) // 1500)
    if k > 4:
        raise Bloqueo("T no se puede superar con 4 salidas")
    cuentas = [1500] * (k - 1) + [T + 1 - 1500 * (k - 1)]
    esperado = [salida(base, 16 + i, c) for i, c in enumerate(cuentas)]

    def mod(c):
        c["gpio"]["outputs"] = esperado
    cfg, _ = preparar_variante(ctx, "presupuesto", mod)
    g, bw = arranque(ctx, "presupuesto", cfg)
    ctx.comprobar([x["ledCount"] for x in g["outputs"]] == cuentas, "gpio se conserva entera", g["outputs"])
    ctx.comprobar("led_budget_exceeded" in bw, "aviso led_budget_exceeded", bw)


@s.caso("PF-74", "Arranque con cinco salidas", requisitos=["RF-31"], tipo="mixta")
def pf74(ctx):
    base, _ = base_un(ctx)

    def mod(c):
        c["gpio"]["outputs"] = [salida(base, p, 10) for p in (16, 17, 18, 19, 21)]
    cfg, _ = preparar_variante(ctx, "cinco-salidas", mod)
    g, bw = arranque(ctx, "cinco-salidas", cfg)
    ctx.comprobar(config_valida(g) and len(g["outputs"]) <= 4, "gpio por defecto y válida", g)
    ctx.comprobar("section_restored_gpio" in bw, "aviso section_restored_gpio", bw)


@s.caso("PF-75", "Arranque con dos salidas en el mismo pin", requisitos=["RF-31"], tipo="mixta")
def pf75(ctx):
    base, _ = base_un(ctx)

    def mod(c):
        c["gpio"]["outputs"] = [salida(base, 16, 10), salida(base, 16, 10)]
    cfg, _ = preparar_variante(ctx, "pin-repetido", mod)
    g, bw = arranque(ctx, "pin-repetido", cfg)
    ctx.comprobar([x["pin"] for x in g["outputs"][:2]] == [16, -1], "la de mayor índice pasa a −1", g["outputs"])
    ctx.comprobar("output_disabled_1" in bw, "aviso output_disabled_1", bw)


@s.caso("PF-76", "Arranque con el perfil de arranque inválido", requisitos=["RF-31"], tipo="mixta")
def pf76(ctx):
    base, _ = base_un(ctx)
    _, lista = api(ctx, "GET", "/profiles")
    perfiles = copy.deepcopy(lista)
    tocado = False
    for p in (perfiles.get("profiles", []) if isinstance(perfiles, dict) else []):
        if isinstance(p, dict) and p.get("gpio") and not p.get("builtin"):
            p["gpio"]["outputs"][0]["pin"] = 7
            tocado = True
    if not tocado:
        raise Bloqueo("no hay un perfil de usuario con gpio que invalidar en GET /profiles: crea uno y repite (P-6)")
    cfg, _ = preparar_variante(ctx, "perfil-invalido", lambda c: None, perfiles)
    g, bw = arranque(ctx, "perfil-invalido", cfg, perfiles=True)
    ctx.comprobar("profile_discarded" in bw, "aviso profile_discarded", bw)
    ctx.comprobar(config_valida(g), "arranca con una configuración válida", g)


@s.caso("PF-77", "Arranque limpio: bootWarnings vacío", requisitos=["RF-32"], tipo="mixta")
def pf77(ctx):
    ctx.instruccion(f"Restaura la copia de seguridad ({GEN / 'copia-seguridad-config.json'}) en data/config.json (y data/profiles.json si lo tocaste), "
                    "ejecuta `pio run -e esp32dev -t uploadfs` y reinicia.")
    reiniciar(ctx, 120)
    _, st = api(ctx, "GET", "/state")
    bw = (st.get("state", st)).get("bootWarnings", st.get("bootWarnings"))
    ctx.comprobar(bw == [], "bootWarnings vale []", bw)
    reiniciar(ctx)
    _, st = api(ctx, "GET", "/state")
    ctx.comprobar((st.get("state", st)).get("bootWarnings", st.get("bootWarnings")) == [], "tras otro reinicio sigue en []")


@s.caso("PF-78", "Más de ocho avisos de arranque: solo los 8 primeros", requisitos=["RF-32"], tipo="mixta")
def pf78(ctx):
    base, _ = base_un(ctx)

    def mod(c):
        c["gpio"]["outputs"] = [salida(base, p, 10) for p in (7, 8, 9, 10)]
        c.setdefault("microphone", {})["pins"] = {"bclk": 200, "ws": 200, "din": 200}
        c["microphone"]["enabled"] = True
        c.setdefault("general", {})["language"] = "xx"
        c.setdefault("sync", {})["mode"] = "no_existe"
    cfg, _ = preparar_variante(ctx, "diez-avisos", mod)
    g, bw = arranque(ctx, "diez-avisos", cfg)
    if len(bw) < 8:
        raise Bloqueo(f"el arranque produjo solo {len(bw)} avisos: la variante no basta para probar el tope; añade perfiles inválidos")
    ctx.comprobar(len(bw) == 8, "bootWarnings tiene exactamente 8 códigos", bw)


@s.caso("PF-79", "Arranque con config.json hostil", requisitos=["RF-31"], tipo="mixta")
def pf79(ctx):
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / ".gitignore").write_text("*\n", encoding="utf-8")
    hostiles = [("vacío", b""), ("solo BOM", b"\xef\xbb\xbf"), ("UTF-16", "{}".encode("utf-16")), ("NUL", b'{"gpio":\x00}'),
                ("truncado", b'{"gpio":{"outputs":[{"pin":16,'), ("línea larga", b'{"x":"' + b"a" * 100000 + b'"}')]
    for nombre, datos in hostiles:
        (GEN / f"hostil-{nombre}-config.json").write_bytes(datos)
        ctx.instruccion(f"Copia {GEN / ('hostil-' + nombre + '-config.json')} a data/config.json, `pio run -e esp32dev -t uploadfs` y reinicia ({nombre}).")
        reiniciar(ctx, 120)
        time.sleep(15)
        m = metricas(ctx)
        ctx.comprobar(m.get("uptimeMs", 0) >= 12000, f"«{nombre}»: no hay bucle de reinicios (R1)", m.get("uptimeMs"))
        ctx.comprobar(config_valida(gpio_actual(ctx)), f"«{nombre}»: la configuración resultante es utilizable (R6, R7)")
    ctx.instruccion("Restaura la copia de seguridad en data/ y vuelve a subir el sistema de archivos.")


@s.caso("PF-80", "Fuzzing de PATCH /config/gpio", requisitos=["RF-15", "RF-19", "RF-20"])
def pf80(ctx):
    semilla = ctx.config.get("semilla_fuzz", 20261129)
    rng = random.Random(semilla)
    base, _ = base_un(ctx)
    pins = [-1, 0, 2, 4, 5, 12, 15, 16, 17, 25, 33, 34, 39, 40, 48, 200, -5, "a", None, 12.5, True]
    cuentas = [0, 1, 10, 60, 300, 1500, 1501, -1, "x", None, 70000]
    fallos = []
    with guarda(ctx, gpio=True, estado=False):
        for i in range(150):
            outs = [{"pin": rng.choice(pins), "ledCount": rng.choice(cuentas), "ledType": base["ledType"], "colorOrder": base["colorOrder"]}
                    for _ in range(rng.choice([0, 1, 1, 2, 3, 4, 5, 6]))]
            try:
                est, r = api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": outs}})
                if est not in (200, 400):
                    fallos.append(f"{i}: estado {est} con {outs}")
                elif est == 400 and not (isinstance(r, dict) and r.get("ok") is False):
                    fallos.append(f"{i}: 400 sin cuerpo {{ok:false}}")
                if not config_valida(gpio_actual(ctx)):
                    fallos.append(f"{i}: configuración no válida tras {outs}")
                if i % 15 == 0:
                    vivo(ctx)
            except Fallo as e:
                fallos.append(f"{i}: {e}")
            if len(fallos) >= 5:
                break
        vivo(ctx)
        api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": [salida(base, 16, 10)]}})
    if fallos:
        raise Fallo(f"semilla {semilla}: " + " | ".join(fallos))


@s.caso("PF-81", "50 ciclos de reconfiguración en 60 min (RNF-8)", requisitos=["RF-20"])
def pf81(ctx):
    base, _ = base_un(ctx)
    minutos = ctx.config.get("rnf8_minutos", 60)
    pausa = minutos * 60 / 50
    h1 = hmin = None
    with guarda(ctx, gpio=True, estado=False):
        for ciclo in range(50):
            t0 = time.time()
            for n in (1500, 10, 1500):
                est, r = api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": [salida(base, 16, n)]}})
                ctx.comprobar(est == 200, f"ciclo {ciclo} ledCount {n} aceptado", (est, r))
                time.sleep(1)
            m = metricas(ctx)
            h1 = m["heapMinFreeBytes"] if h1 is None else h1
            hmin = m["heapMinFreeBytes"]
            time.sleep(max(0, pausa - (time.time() - t0)))
        baja = h1 - hmin
        ctx.evidencia(f"heapMinFreeBytes tras el ciclo 1: {h1}; tras el 50: {hmin}; bajada {baja} B")
        if ctx.config.get("rnf8_bloquea"):
            ctx.comprobar(baja <= 2048, "bajada ≤ 2048 B (RNF-8, bloquea desde F3)", baja)
        else:
            ctx.observaciones.append(f"RNF-8 medido (solo se anota en F2): bajada {baja} B")


# =====================================================================================================================
# F3
# =====================================================================================================================
def escena(ctx, **kw):
    if not ctx.config.get("debug_activo"):
        raise Bloqueo("este caso necesita la compilación DUX_DEBUG (debug_activo: true en config.json)")
    cuerpo = {"freeze": True, "timeMs": 1000, "seed": 1, "audioLevel": 0}
    cuerpo.update(kw)
    j, vistas = serie_cmd(ctx, "POST /api/v1/debug/scene " + json.dumps(cuerpo), 3.0)
    return j, vistas


@s.caso("PF-82", "Bandera de escena determinista (DUX_DEBUG)", requisitos=["RF-35"])
def pf82(ctx):
    with guarda(ctx):
        fijar(ctx, power=True, effect="lava_flow", brightness=200)
        j, v = escena(ctx)
        ctx.comprobar(j is not None and j.get("ok") is True, "freeze:true aceptado", (j, v[-2:]))
        a, b = pixeles(ctx, 0, 30), pixeles(ctx, 0, 30)
        time.sleep(1.5)
        c = pixeles(ctx, 0, 30)
        ctx.comprobar(a == b == c, "con la bandera, volcados idénticos aunque pase el tiempo")
        j, _ = serie_cmd(ctx, 'POST /api/v1/debug/scene {"freeze":false}')
        time.sleep(1.5)
        d, e = pixeles(ctx, 0, 30), None
        time.sleep(1.5)
        e = pixeles(ctx, 0, 30)
        ctx.comprobar(d != e, "sin la bandera el efecto vuelve a moverse")
        escena(ctx)
    reiniciar(ctx)
    fijar(ctx, power=True, effect="lava_flow")
    x = pixeles(ctx, 0, 30)
    time.sleep(1.5)
    ctx.comprobar(x != pixeles(ctx, 0, 30), "tras reiniciar la bandera está desactivada")


@s.variantes("PF-83", "debug/scene con valores inválidos",
             etiquetas([{"audioLevel": 256}, {"audioLevel": -1}, {"timeMs": -1}, {"freeze": "yes"}, {"audioLevel": "x"}]), requisitos=["RF-35"])
def pf83(ctx, kw):
    j, v = escena(ctx, **kw)
    ctx.comprobar(j is not None and j.get("ok") is not True, f"{kw} rechazado con claridad", (j, v[-2:]))
    serie_cmd(ctx, 'POST /api/v1/debug/scene {"freeze":false}')
    vivo(ctx)


@s.caso("PF-84", "En la compilación normal la orden no existe", requisitos=["RF-35"])
def pf84(ctx):
    if ctx.config.get("debug_activo"):
        raise Bloqueo("este caso es para la compilación normal (debug_activo: false)")
    j, v = serie_cmd(ctx, 'POST /api/v1/debug/scene {"freeze":true}', 3.0)
    ctx.comprobar(j is None or j.get("ok") is not True, "la orden no se acepta", (j, v[-2:]))
    vivo(ctx)


@s.caso("PF-85", "Golden de los 13 efectos (brillo 30, 120 y 255)", requisitos=["RF-36", "RF-12"])
def pf85(ctx):
    orden = list(ctx.config.get("golden_comando", [sys.executable, "tools/golden_efectos.py", "--comparar"]))
    if ctx.config.get("puerto_serie") and "--puerto" not in orden:
        orden += ["--puerto", ctx.config["puerto_serie"]]
    if not (RAIZ / orden[1]).exists():
        raise Bloqueo(f"no existe {orden[1]} (T-59)")
    r = ctx.ejecutar(orden, timeout=1800, cwd=str(RAIZ))
    ctx.sin_fallo_interno(r.stdout + r.stderr)
    ctx.comprobar(r.returncode == 0, "la comparación con el golden coincide byte a byte", (r.stdout + r.stderr)[-300:])


@s.caso("PF-86", "El golden detecta un byte cambiado", requisitos=["RF-36"], tipo="mixta")
def pf86(ctx):
    ctx.instruccion("Haz una copia de firmware/test/golden/, cambia a mano un byte de un efecto a brillo 120 en la copia y apunta la comparación a ella.")
    ctx.instruccion("Ejecuta la comparación contra la copia alterada.")
    ctx.confirmar("¿La comparación ha fallado señalando el efecto y el brillo alterados?")


@s.caso("PF-87", "Salida al bus = fórmula de RN-3, byte a byte", requisitos=["RF-5", "RF-10"])
def pf87(ctx):
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        for c in (0, 14, 15, 16, 127, 128, 254, 255):
            for b in (0, 1, 30, 120, 255):
                fijo(ctx, hex_(c, c, c), b, 0.5)
                px = pixeles(ctx, 0, 5)
                esperado = esperado_salida(c, b)
                ctx.comprobar(all(p[:3] == (esperado,) * 3 for p in px), f"c={c} B={b}: salida {esperado}", px[0])


@s.caso("PF-88", "Barrido de brillo: no decreciente y extremos exactos", requisitos=["RF-10"])
def pf88(ctx):
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        previo, valores = -1, list(range(0, 256, 5)) + [255]
        for b in valores:
            fijo(ctx, "#C8C8C8", b, 0.3)
            v = pixeles(ctx, 0, 1)[0][0]
            ctx.comprobar(v >= previo, f"B={b}: salida {v} ≥ anterior {previo}", v)
            if b == 0:
                ctx.comprobar(v == 0, "brillo 0 apaga")
            if b == 255:
                ctx.comprobar(v == LUT[200], "brillo 255 deja LUT[c]", v)
            previo = v


@s.caso("PF-89", "Estelas: sin píxeles fijos y con cola degradada (UAT-2)", requisitos=["RF-2"], tipo="mixta")
def pf89(ctx):
    esc = escenas()
    with guarda(ctx):
        for e in ("gradient_meteor", "scanning_pulse", "triple_chase"):
            for nombre in ("show", "aggressive"):
                fijar(ctx, **dict(esc[nombre]["payload"], effect=e, reactiveToAudio=False))
                n = min(60, gpio_actual(ctx)["outputs"][0]["ledCount"])
                racha, fijos = {}, set()
                t0 = time.time()
                while time.time() - t0 < 20:
                    ahora = time.time()
                    for i, p in enumerate(pixeles(ctx, 0, n)):
                        if p == (0, 0, 0):
                            racha.pop(i, None)
                        elif i in racha and racha[i][0] == p:
                            if ahora - racha[i][1] > 4:
                                fijos.add(i)
                        else:
                            racha[i] = (p, ahora)
                ctx.comprobar(not fijos, f"{e}/{nombre}: ningún píxel fijo más de 4 s", sorted(fijos)[:10])
                if ctx.config.get("hay_tira"):
                    ctx.confirmar(f"{e} ({nombre}): ¿se ve la cabeza con una cola que se desvanece y sin LEDs fijos?")


@s.caso("PF-90", "Fijo 10 s: solo el refresco de 1000 ms", requisitos=["RF-13"])
def pf90(ctx):
    with guarda(ctx):
        fijo(ctx, "#3366FF", 200, 1.0)
        api(ctx, "POST", "/metrics/reset")
        time.sleep(10)
        m = metricas(ctx)
        sc = m["showCount"][0]
        ctx.comprobar(8 <= sc <= 12, f"showCount sube ~10 en 10 s por el refresco (RN-7): {sc}", sc)
        ctx.comprobar(m["frameCount"] >= 3 * max(sc, 1), "el render sigue a su ritmo", (m["frameCount"], sc))
        antes = metricas(ctx)["showCount"][0]
        fijar(ctx, brightness=201)
        for _ in range(12):
            time.sleep(0.1)
            if metricas(ctx)["showCount"][0] > antes:
                break
        else:
            raise Fallo("un cambio de parámetro no se envió en 1,2 s")


@s.caso("PF-91", "60 cambios mínimos se reflejan en ≤ 1000 ms", requisitos=["RF-13"])
def pf91(ctx):
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        fijo(ctx, "#FFFFFF", 100, 1.0)
        previo = pixeles(ctx, 0, 1)[0]
        for i in range(60):
            b = 101 if i % 2 == 0 else 100
            fijar(ctx, brightness=b)
            t0 = time.time()
            while True:
                p = pixeles(ctx, 0, 1)[0]
                if p != previo:
                    break
                if time.time() - t0 > 1.0:
                    raise Fallo(f"cambio {i} (brillo {b}) sin reflejarse en 1000 ms")
                time.sleep(0.05)
            previo = p
            time.sleep(0.3)


@s.caso("PF-92", "Streaming: brillo una sola vez y sin gamma (UAT-29)", requisitos=["RF-29"])
def pf92(ctx):
    base, _ = base_un(ctx)
    n = base["ledCount"]
    with guarda(ctx, gpio=True, sync=True):
        sin_potencia(ctx, False)
        modo_ddp(ctx)
        for b, esperado in ((255, 100), (128, 50)):
            fijar(ctx, brightness=b)
            ddp_durante(ctx, bytes([100, 100, 100]) * n)
            px = pixeles(ctx, 0, min(10, n))
            ctx.comprobar(all(p[:3] == (esperado,) * 3 for p in px), f"B={b}: (100,100,100) sale como {esperado}, sin LUT[100]={LUT[100]}", px[0])


@s.variantes("PF-93", "Streaming con 1, ledCount y 1500 píxeles", etiquetas(["uno", "completo", "1500"]), requisitos=["RF-29"])
def pf93(ctx, k):
    base, _ = base_un(ctx)
    n = 1500 if k == "1500" else base["ledCount"]
    with guarda(ctx, gpio=True, sync=True):
        sin_potencia(ctx, False)
        intento_gpio(ctx, [salida(base, base["pin"], n)], True)
        modo_ddp(ctx)
        fijar(ctx, brightness=255)
        total = 1 if k == "uno" else n
        rampa = bytes(v for i in range(total) for v in (i % 256, (i * 2) % 256, (255 - i) % 256))
        ddp_durante(ctx, rampa)
        px = pixeles(ctx, 0, min(300, total))
        for i, p in enumerate(px):
            ctx.comprobar(p[:3] == (i % 256, (i * 2) % 256, (255 - i) % 256), f"píxel {i} sale tal cual (sin gamma)", p)


@s.caso("PF-94", "Paquetes DDP inválidos", requisitos=["RF-29"])
def pf94(ctx):
    base, _ = base_un(ctx)
    n = base["ledCount"]
    with guarda(ctx, gpio=True, sync=True):
        sin_potencia(ctx, False)
        modo_ddp(ctx)
        fijar(ctx, brightness=255)
        malos = {"vacío": b"", "versión 0": bytes([0x01, 1, 1, 1, 0, 0, 0, 0, 0, 3, 9, 9, 9]), "tipo desconocido": bytes([0x41, 1, 0xFF, 1, 0, 0, 0, 0, 0, 3, 9, 9, 9]),
                 "longitud mayor que el paquete": bytes([0x41, 1, 1, 1, 0, 0, 0, 0, 0xFF, 0xFF, 9, 9, 9]), "cabecera truncada": b"\x41\x01\x01",
                 "solo basura": bytes(range(64))}
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for nombre, paquete in malos.items():
            sock.sendto(paquete, (host(ctx), 4048))
            time.sleep(0.2)
            ctx.paso(f"paquete «{nombre}» enviado")
        sock.close()
        vivo(ctx)
        ddp_durante(ctx, bytes([50, 60, 70]) * n)
        ctx.comprobar(pixeles(ctx, 0, 1)[0][:3] == (50, 60, 70), "el siguiente frame válido se muestra (R6)")


@s.caso("PF-95", "Fuzzing de paquetes UDP", requisitos=["RF-29"])
def pf95(ctx):
    base, _ = base_un(ctx)
    semilla = ctx.config.get("semilla_fuzz", 20261129)
    rng = random.Random(semilla)
    with guarda(ctx, gpio=True, sync=True):
        sin_potencia(ctx, False)
        modo_ddp(ctx)
        fijar(ctx, brightness=255)
        h0 = vivo(ctx)["heapMinFreeBytes"]
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for i in range(300):
            paquete = bytes(rng.getrandbits(8) for _ in range(rng.choice([0, 1, 9, 10, 11, 64, 500, 1450])))
            sock.sendto(paquete, (host(ctx), rng.choice([4048, 5568])))
            if i % 50 == 49:
                time.sleep(0.3)
                vivo(ctx, f"tras {i + 1} paquetes (semilla {semilla}) la placa sigue viva")
        sock.close()
        m = vivo(ctx)
        ctx.comprobar(h0 - m["heapMinFreeBytes"] <= 2048, "heapMinFreeBytes baja ≤ 2048 B", (h0, m["heapMinFreeBytes"]))
        ddp_durante(ctx, bytes([50, 60, 70]) * base["ledCount"])
        ctx.comprobar(pixeles(ctx, 0, 1)[0][:3] == (50, 60, 70), "el siguiente frame válido se muestra (R6)")


@s.caso("PF-96", "[Informativo] Frame DDP de otro tamaño (P-2)", requisitos=["RF-1"])
def pf96(ctx):
    base, _ = base_un(ctx)
    n = base["ledCount"]
    with guarda(ctx, gpio=True, sync=True):
        sin_potencia(ctx, False)
        modo_ddp(ctx)
        fijar(ctx, brightness=255)
        ddp_durante(ctx, bytes([10, 20, 30]) * n)
        ref = pixeles(ctx, 0, min(10, n))
        notas = []
        for nombre, k in (("menor", max(1, n // 2)), ("mayor", n + 5)):
            ddp_durante(ctx, bytes([90, 90, 90]) * k)
            px = pixeles(ctx, 0, min(10, n))
            estado = "descartado (sigue el frame anterior)" if px == ref else "aplicado (relleno o recorte)"
            notas.append(f"{nombre} ({k} px): {estado}")
            ddp_durante(ctx, bytes([10, 20, 30]) * n)
        vivo(ctx)
        ctx.observaciones.append("Informativo (P-2, sin esperado fijo): " + "; ".join(notas))
        ctx.evidencia("; ".join(notas))


@s.caso("PF-97", "La documentación no promete FFT (UAT-38)", requisitos=["RF-37", "RF-38"])
def pf97(ctx):
    objetivos = [RAIZ / "README.md"] + list((RAIZ / "docs/wiki").rglob("*.md")) + [RAIZ / "firmware/src/api/ApiService.cpp"]
    for d in ("data", "web"):
        if (RAIZ / d).is_dir():
            objetivos += [p for p in (RAIZ / d).rglob("*") if p.is_file() and p.suffix in (".html", ".js", ".md", ".json", ".txt")
                          and "node_modules" not in p.parts and p.stat().st_size < 2_000_000]
    ok = re.compile(r"reservad|sin efecto|no tiene efecto|no hay FFT|sin FFT|no se a[ñn]ade|no calcula|no se calcula", re.I)
    malas = []
    for p in objetivos:
        for n, linea in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if re.search(r"\bFFT\b|espectro de frecuencias", linea, re.I) and not ok.search(linea):
                malas.append(f"{p.relative_to(RAIZ)}:{n}: {linea.strip()[:100]}")
    ctx.comprobar(not malas, f"{len(malas)} líneas prometen FFT sin decir que no hay", malas[:15])


@s.caso("PF-98", "El código de efectos no lee s.brightness, no reserva canvas ni usa new/malloc", requisitos=["RF-1", "RF-10", "RF-14"])
def pf98(ctx):
    malas = []
    for p in (RAIZ / "firmware/src/effects").rglob("*"):
        if p.suffix not in (".cpp", ".h"):
            continue
        for n, l in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            code = l.split("//")[0]
            if re.search(r"\bs\.brightness\b|\ballocate\s*\(|\bnew\b\s*[\w(]|\bmalloc\s*\(", code):
                malas.append(f"{p.relative_to(RAIZ)}:{n}: {l.strip()[:90]}")
    ctx.comprobar(not malas, f"{len(malas)} apariciones", malas[:15])


@s.caso("PF-99", "Reconfiguraciones rápidas de ledCount con un efecto en marcha", requisitos=["RF-1", "RF-14"])
def pf99(ctx):
    base, _ = base_un(ctx)
    T = ctx.config.get("presupuesto_leds") or 1500
    tallas = [n for n in (60, 300, 1500) if n <= T]
    with guarda(ctx, gpio=True):
        fijar(ctx, power=True, effect="gradient_meteor")
        for n in tallas:  # calentamiento: alcanza el pico
            intento_gpio(ctx, [salida(base, 16, n)], True)
            time.sleep(0.5)
        h0 = vivo(ctx)["heapMinFreeBytes"]
        for i in range(40):
            n = tallas[i % len(tallas)]
            intento_gpio(ctx, [salida(base, 16, n)], True)
            time.sleep(0.4)
            ctx.comprobar(len(pixeles(ctx, 0, min(300, n))) == min(300, n), f"ledCount {n}: el volcado tiene el tamaño nuevo")
        m = vivo(ctx)
        ctx.comprobar(h0 - m["heapMinFreeBytes"] <= 2048, "heapMinFreeBytes baja ≤ 2048 B (sin reservas nuevas)", (h0, m["heapMinFreeBytes"]))


@s.caso("PF-100", "Mediciones de la puerta de R2", requisitos=["RF-11", "RNF-1", "RNF-2"])
def pf100(ctx):
    esc = escenas()
    resumen = {}
    with guarda(ctx):
        for nombre in ("lava_flow", "polar_ice", "trig_ribbon"):
            payload = next((e["payload"] for k, e in esc.items() if e["payload"].get("effect") == nombre), None)
            if payload is None:
                raise Bloqueo(f"test-scenes.json no tiene escena de {nombre}")
            medidas = []
            for _ in range(3):
                fijar(ctx, **payload)
                api(ctx, "POST", "/metrics/reset")
                time.sleep(40)
                medidas.append(metricas(ctx)["frameTimeAvgUs"])
            resumen[nombre] = (statistics.median(medidas), max(medidas) - min(medidas), medidas)
            ctx.comprobar(max(medidas) <= 8000, f"{nombre}: nunca supera 8000 µs", medidas)
        nota = "; ".join(f"{k}: mediana {v[0]} µs, dispersión {v[1]} µs {v[2]}" for k, v in resumen.items())
        ctx.observaciones.append("Puerta de R2 (comparar con el baseline de T-06): " + nota)
        ctx.evidencia(nota)


@s.caso("PF-101", "Gamma 2,2 aceptada a la vista (UAT-5)", requisitos=["RF-5"], tipo="mixta")
def pf101(ctx):
    with guarda(ctx):
        for b in (30, 120, 255):
            fijar(ctx, power=True, effect="gradient", brightness=b, primaryColors=["#FF4D00", "#FFD400", "#002BFF"])
            ctx.instruccion(f"Mira la tira con el degradado a brillo {b} (y tu perfil real).")
            ctx.confirmar(f"A brillo {b}: ¿los colores se ven bien, sin lavado ni saltos bruscos en brillo bajo (gamma 2,2 aceptada)?")


s.aceptacion("PF-102", "UAT de la entrega 1", requisitos=["RF-3", "RF-4", "RF-6", "RF-7", "RF-8", "RF-9", "RF-28"],
             pasos=["UAT-3: dos luces se cruzan en Gradient Meteor.", "UAT-4: un píxel aislado con blur en Scanning Pulse.",
                    "UAT-6: brillo 30, música fuerte, Stellar Twinkle y Audio Spectrum.", "UAT-7: transiciones fade y wipe de 1000 ms con límite de potencia.",
                    "UAT-8: cambios de efecto con transición; mira showCount en /metrics.", "UAT-9: cuatro salidas y Audio Spectrum con música.",
                    "UAT-28: lee showCount dos veces con 10 s y pide un volcado por Serie."],
             esperado=["UAT-3: el cruce es más claro, nunca una mancha oscura.", "UAT-4: los vecinos izquierdo y derecho son iguales.",
                       "UAT-6: nada supera el brillo elegido.", "UAT-7: sin parpadeo oscuro a mitad de la transición.",
                       "UAT-8: un solo show() por ciclo y salida.", "UAT-9: la cuarta salida repite la banda indicada.",
                       "UAT-28: contadores y bytes coherentes con lo enviado."])

s.aceptacion("PF-103", "UAT de la entrega 2", requisitos=["RF-15", "RF-16", "RF-17", "RF-18", "RF-19", "RF-20", "RF-21", "RF-27", "RF-31", "RF-32", "RF-33", "RF-34"],
             pasos=["UAT-15/16: PATCH con pin 7, 200, 34 y 38.", "UAT-17: pin 12.", "UAT-18: micrófono con ws 5, intercambio de pines por perfil y PATCH de micrófono sobre pin LED.",
                    "UAT-19: PATCH con 5 salidas.", "UAT-20: la secuencia de presupuesto.", "UAT-21: lee los códigos de rechazo y el OpenAPI.",
                    "UAT-27: PATCH /config/microphone {gainPercent:50} y reinicio.", "UAT-31/32: arranque con una salida inválida y con configuración limpia.",
                    "UAT-33/34: configRejectedCount y heapLargestBlockBytes."],
             esperado=["UAT-15/16: 400 en todos y sin cambios.", "UAT-17: HTTP 200 con warnings.", "UAT-18: se rechazan el primero y el tercero; se acepta el perfil.",
                       "UAT-19: too_many_outputs.", "UAT-20: cada paso según T y el pico.", "UAT-21: formato y códigos en el OpenAPI.",
                       "UAT-27: 200 y el micrófono conserva su configuración.", "UAT-31/32: output_disabled_<i> en el primero y [] en el segundo.",
                       "UAT-33/34: 3, 3 tras el reset y 0 tras reiniciar; campo presente y ≤ heapFreeBytes."])

s.aceptacion("PF-104", "UAT de la entrega 3", requisitos=["RF-1", "RF-2", "RF-5", "RF-10", "RF-11", "RF-12", "RF-13", "RF-14", "RF-29", "RF-35", "RF-36"],
             pasos=["UAT-2: estelas en Meteor, Scanning Pulse y Triple Chase.", "UAT-5: degradado y tu perfil real a brillo 30, 120 y 255.",
                    "UAT-10/12: volcado de lava_flow frente a RN-3 y con audioLevel 0 y 200 (DUX_DEBUG).", "UAT-13: efecto Fijo 10 s y un cambio de parámetro.",
                    "UAT-14: 10 min de un efecto y bajar/subir ledCount sin pasar del pico.", "UAT-29: frame DDP (100,100,100) a brillo 255 y 128.",
                    "UAT-35/36: bandera de depuración y golden."],
             esperado=["UAT-2: cola que se desvanece y ningún píxel fijo.", "UAT-5: aceptas lo que ves.", "UAT-10/12: coincide byte a byte y es idéntico en ambos niveles.",
                       "UAT-13: solo el refresco y el cambio se envía en ≤ 1000 ms.", "UAT-14: heapMinFreeBytes no baja más de 2048 B y sin reservas nuevas.",
                       "UAT-29: 100 y 50.", "UAT-35/36: volcados idénticos y un byte cambiado falla señalando efecto y brillo."])


# =====================================================================================================================
# F4 (G6)
# =====================================================================================================================
def modelo_g6(img, reverse, mirror, offset):
    n = len(img)
    x = list(img)
    if mirror:
        for i in range(n // 2):
            x[n - 1 - i] = x[i]
    if reverse:
        x = x[::-1]
    out = [None] * n
    for i in range(n):
        out[(i + offset) % n] = x[i]
    return out


def degradado(ctx, n):
    base, _ = base_un(ctx)
    intento_gpio(ctx, [salida(base, 16, n)], True)
    sin_potencia(ctx, False)
    fijar(ctx, power=True, effect="gradient", sectionCount=1, brightness=255, primaryColors=["#FF0000", "#0000FF", "#00FF00"], effectTransitionMs=0)
    time.sleep(1)
    img = pixeles(ctx, 0, n)
    if len(set(img)) < max(2, n // 2):
        raise Bloqueo(f"el degradado no da píxeles distintos ({img}); la prueba de geometría no distinguiría nada")
    return base, img


def con_opciones(ctx, base, n, **op):
    o = salida(base, 16, n)
    o.update(op)
    intento_gpio(ctx, [o], True)
    time.sleep(0.6)
    return pixeles(ctx, 0, n)


@s.caso("PF-105", "G6 invertir sentido", requisitos=["RF-22"])
def pf105(ctx):
    with guarda(ctx, gpio=True):
        base, img = degradado(ctx, 8)
        ctx.comprobar(con_opciones(ctx, base, 8, reverse=True) == img[::-1], "el píxel físico i es el lógico n−1−i")


@s.caso("PF-106", "G6 desplazamiento de inicio", requisitos=["RF-23"])
def pf106(ctx):
    with guarda(ctx, gpio=True):
        base, img = degradado(ctx, 8)
        ctx.comprobar(con_opciones(ctx, base, 8, offset=3) == modelo_g6(img, False, False, 3), "el volcado se rota 3 posiciones con vuelta")


@s.caso("PF-107", "G6 brillo propio", requisitos=["RF-24"])
def pf107(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True):
        sin_potencia(ctx, False)
        o0, o1 = salida(base, 16, 8), salida(base, 17, 8)
        o1["brightness"] = 128
        intento_gpio(ctx, [o0, o1], True)
        fijo(ctx, hex_(200, 100, 50), 255, 1.0)
        a, b = pixeles(ctx, 0, 1)[0], pixeles(ctx, 1, 1)[0]
        ctx.comprobar(a[:3] == tuple(esperado_salida(c, 255) for c in (200, 100, 50)), "la salida 0 (K=255) sale con la tabla", a)
        ctx.comprobar(b[:3] == tuple(esperado_salida(c, 255, 128) for c in (200, 100, 50)), "la salida 1 (K=128) sale con RN-3", b)


@s.variantes("PF-108", "G6 espejo con ledCount par e impar", etiquetas([8, 7]), requisitos=["RF-25"])
def pf108(ctx, n):
    with guarda(ctx, gpio=True):
        base, img = degradado(ctx, n)
        out = con_opciones(ctx, base, n, mirror=True)
        ctx.comprobar(out == modelo_g6(img, False, True, 0), "la segunda mitad repite la primera en orden inverso y el central no cambia", (out, img))


@s.caso("PF-109", "G6 las ocho combinaciones", requisitos=["RF-22", "RF-23", "RF-25"])
def pf109(ctx):
    with guarda(ctx, gpio=True):
        for n in (7, 8):
            base, img = degradado(ctx, n)
            for rev in (False, True):
                for mir in (False, True):
                    for off in (0, 3):
                        out = con_opciones(ctx, base, n, reverse=rev, mirror=mir, offset=off)
                        ctx.comprobar(out == modelo_g6(img, rev, mir, off), f"n={n} reverse={rev} mirror={mir} offset={off} según RN-12", out)


def opcion_g6(ctx, clave, valor, ok, n=8):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        o = salida(base, 16, n)
        o[clave] = valor
        intento_gpio(ctx, [o], ok, [f"invalid_{clave}_output_0"])


@s.variantes("PF-110", "Opciones G6 en los límites",
             [("offset 0", ("offset", 0, True)), ("offset 7", ("offset", 7, True)), ("offset 8", ("offset", 8, False)), ("offset -1", ("offset", -1, False)),
              ("brightness 0", ("brightness", 0, True)), ("brightness 255", ("brightness", 255, True)), ("brightness -1", ("brightness", -1, False)),
              ("brightness 256", ("brightness", 256, False)), ("reverse true", ("reverse", True, True)), ("mirror false", ("mirror", False, True))],
             requisitos=["RF-26"])
def pf110(ctx, v):
    opcion_g6(ctx, v[0], v[1], v[2])


@s.variantes("PF-111", "Opciones G6 con tipos inválidos",
             [(f"{c}={v!r}", (c, v)) for c, v in [("reverse", 1), ("reverse", "true"), ("mirror", 1), ("mirror", "x"), ("offset", "3"), ("offset", 1.5),
                                                   ("brightness", "128"), ("brightness", 12.5)]], requisitos=["RF-26"])
def pf111(ctx, v):
    opcion_g6(ctx, v[0], v[1], False)


@s.caso("PF-112", "Opciones G6 con valores hostiles", requisitos=["RF-26"])
def pf112(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        for clave, lim in (("offset", (0, 7)), ("brightness", (0, 255))):
            for etiqueta, v in vh.numeros_hostiles() + etiquetas([None, [], {}]):
                o = salida(base, 16, 8)
                o[clave] = v
                intento_gpio(ctx, [o], es_int(v, *lim), controlado=v is None)
        for etiqueta, cuerpo in vh.json_hostiles():
            est, t = raw(ctx, "PATCH", "/config/gpio", cuerpo)
            ctx.comprobar(est in (None, 200, 400, 413), f"JSON «{etiqueta}»: respuesta controlada", est)
            vivo(ctx)


@s.caso("PF-113", "Perfil antiguo con neutros y persistencia de las opciones", requisitos=["RF-26"])
def pf113(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False, perfil=True):
        try:
            est, r = api(ctx, "POST", "/profiles/save", {"profile": {"id": "pf113_viejo", "name": "viejo", "gpio": {"outputs": [salida(base, 16, 8)]}}})
            ctx.comprobar(est == 200, "perfil sin las cuatro claves guardado", (est, r))
            est, r = api(ctx, "POST", "/profiles/apply", {"profile": {"id": "pf113_viejo"}, "id": "pf113_viejo"})
            ctx.comprobar(est == 200, "perfil aplicado", (est, r))
            o = gpio_actual(ctx)["outputs"][0]
            ctx.comprobar((o.get("reverse"), o.get("offset"), o.get("brightness"), o.get("mirror")) == (False, 0, 255, False), "valores neutros", o)
        finally:
            api(ctx, "POST", "/profiles/delete", {"profile": {"id": "pf113_viejo"}})
        intento_gpio(ctx, [dict(salida(base, 16, 8), reverse=True, offset=2, brightness=100, mirror=True)], True)
        reiniciar(ctx)
        o = gpio_actual(ctx)["outputs"][0]
        ctx.comprobar((o.get("reverse"), o.get("offset"), o.get("brightness"), o.get("mirror")) == (True, 2, 100, True), "las opciones persisten tras reiniciar", o)


@s.caso("PF-114", "Bajar ledCount por debajo de un offset ya fijado", requisitos=["RF-23"])
def pf114(ctx):
    base, _ = base_un(ctx)
    with guarda(ctx, gpio=True, estado=False):
        intento_gpio(ctx, [dict(salida(base, 16, 8), offset=5)], True)
        antes = gpio_actual(ctx)
        est, r = api(ctx, "PATCH", "/config/gpio", {"gpio": {"outputs": [dict(salida(base, 16, 3), offset=5)]}})
        ctx.comprobar(est in (200, 400), "respuesta controlada", est)
        o = gpio_actual(ctx)["outputs"][0]
        if est == 200:
            ctx.comprobar(o["offset"] < o["ledCount"], "si se acepta, el offset queda dentro de ledCount", o)
        else:
            ctx.comprobar(gpio_actual(ctx) == antes, "si se rechaza, sin cambios")
        vivo(ctx)
        ctx.comprobar(len(pixeles(ctx, 0, min(3, o["ledCount"]))) > 0, "el volcado sigue funcionando")


s.aceptacion("PF-115", "UAT de G6", requisitos=["RF-22", "RF-23", "RF-24", "RF-25", "RF-26"],
             pasos=["UAT-22: tira en U con reverse activado.", "UAT-23: offset 10 con Meteor.", "UAT-24: brillo propio 128 en una de dos salidas con el mismo efecto.",
                    "UAT-25: mirror con Meteor.", "UAT-26: aplica un perfil guardado antes del cambio."],
             esperado=["UAT-22: el efecto recorre la tira al revés.", "UAT-23: el inicio se desplaza 10 píxeles con vuelta.", "UAT-24: la salida 2 sale al valor de RN-3.",
                       "UAT-25: las mitades son simétricas.", "UAT-26: valores neutros y sin cambios de geometría ni de brillo propio."])


if __name__ == "__main__":
    raise SystemExit(s.ejecutar())
