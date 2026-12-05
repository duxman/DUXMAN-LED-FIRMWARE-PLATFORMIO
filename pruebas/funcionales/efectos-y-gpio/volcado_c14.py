#!/usr/bin/env python3
"""Captura C-14 (T-16): volcado de una transición fade con límite de potencia activo y escala < 1.

Versión: 1.0.0
Fecha: 2026-12-05 19:14 +01:00
Función: caracteriza el firmware ACTUAL antes de T-16 y guarda el resultado en docs/baseline/.

Ejecutar desde la raíz del repositorio, con el monitor Serie cerrado:
    python.exe pruebas/funcionales/efectos-y-gpio/volcado_c14.py

No es un caso del plan: no juzga el firmware, solo anota lo que hace. Durante la captura deja una sola salida de
30 LED con el límite en 900 mA (escala 0,5) y al terminar restaura gpio, potencia y estado.
Sale con 0 si la captura es válida, 1 si es dudosa (se guarda igual) y 2 si no se pudo capturar.
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import run  # helpers del plan (misma carpeta); también deja tools/ en sys.path
from arnes_pruebas import Bloqueo, Contexto, Fallo

LEDS = 30                # LED de la salida 0 durante la captura
MA_POR_LED = 60          # valor por defecto del firmware
MAX_MA = 900             # 900 / (30 * 60) = escala 0,5
TRANSICION_MS = 1000
INSTANTES_S = (0.15, 0.40, 0.65)  # desde la respuesta al cambio de efecto
MUESTRA = 10             # píxeles volcados

ESCENARIOS = (
    ("mismo color (blanco → blanco)", "#FFFFFF", "#FFFFFF"),
    ("colores distintos (rojo → azul)", "#FF0000", "#0000FF"),
)


def capturar(ctx, de: str, a: str) -> dict:
    run.fijar(ctx, power=True, brightness=255, sectionCount=1, effectTransitionMs=0, effect="fixed",
              primaryColors=run.tres(de))
    time.sleep(1.5)
    origen = run.pixeles(ctx, 0, MUESTRA)
    run.fijar(ctx, effectTransitionMs=TRANSICION_MS, effectTransitionStyle="fade")
    time.sleep(0.5)
    run.fijar(ctx, effect="gradient", primaryColors=run.tres(a))
    t0 = time.monotonic()
    muestras = []
    for instante in INSTANTES_S:
        time.sleep(max(0.0, t0 + instante - time.monotonic()))
        pedido = time.monotonic() - t0
        px = run.pixeles(ctx, 0, MUESTRA)
        muestras.append({"pedido_ms": round(pedido * 1000), "recibido_ms": round((time.monotonic() - t0) * 1000),
                         "pixels": px})
    time.sleep(1.5)
    return {"origen": origen, "muestras": muestras, "destino": run.pixeles(ctx, 0, MUESTRA)}


def mas_oscuro(datos: dict) -> bool:
    """¿Algún canal de alguna muestra queda por debajo del mínimo de origen y destino?"""
    return any(p[c] < min(o[c], d[c])
               for m in datos["muestras"]
               for p, o, d in zip(m["pixels"], datos["origen"], datos["destino"])
               for c in range(3))


def commit() -> str:
    try:
        r = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=run.RAIZ, capture_output=True, text=True,
                           timeout=10)
        return r.stdout.strip() or "desconocido"
    except (OSError, subprocess.SubprocessError):
        return "desconocido"


def informe(resultados: list, avisos: list, restaurado: str) -> Path:
    ahora = datetime.now()
    ruta = run.RAIZ / "docs/baseline" / f"VOLCADO-FADE-LIMITE_{ahora:%Y-%m-%d-%H%M%S}.md"
    t = ["# Volcado de una transición fade con límite de potencia (C-14, antes de T-16)", "",
         f"- **Fecha:** {ahora:%Y-%m-%d %H:%M:%S}",
         f"- **Repositorio:** {commit()} (el firmware subido a la placa no se puede comprobar desde el script)",
         f"- **Configuración de la captura:** salida 0 con {LEDS} LED, {MA_POR_LED} mA por LED, límite {MAX_MA} mA, "
         f"escala {MAX_MA / (LEDS * MA_POR_LED):.2f}, brillo 255, fade de {TRANSICION_MS} ms, fixed → gradient",
         f"- **Restauración:** {restaurado}",
         f"- **Avisos:** {'; '.join(avisos) if avisos else 'ninguno'}", "",
         "Valores del volcado de RF-28 (buffer del backend, tras el límite). Los tiempos se cuentan desde la respuesta "
         "al cambio de efecto y son aproximados."]
    for titulo, datos in resultados:
        t += ["", f"## {titulo}", "", "| Instante | ms (pedido–recibido) | Píxel 0 | Todos iguales |", "|---|---|---|---|"]
        filas = [("estable de origen", "—", datos["origen"])]
        filas += [(f"transición {i}", f"{m['pedido_ms']}–{m['recibido_ms']}", m["pixels"])
                  for i, m in enumerate(datos["muestras"], 1)]
        filas.append(("estable de destino", "—", datos["destino"]))
        t += [f"| {n} | {ms} | {list(px[0])} | {'sí' if len(set(px)) == 1 else 'no'} |" for n, ms, px in filas]
        t += ["", f"Alguna muestra más oscura que origen y destino: {'sí' if mas_oscuro(datos) else 'no'}.", "",
              "```json", json.dumps(datos, separators=(",", ":")), "```"]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(t) + "\n", encoding="utf-8")
    return ruta


def main() -> int:
    ap = argparse.ArgumentParser(description="Volcado C-14 de T-16 (modifica la placa y la restaura).")
    ap.add_argument("--config", default=str(Path(__file__).with_name("config.json")))
    args = ap.parse_args()
    ctx = Contexto(json.loads(Path(args.config).read_text(encoding="utf-8-sig")), True)

    resultados, avisos, original = [], [], None
    restaurado, error = "no se llegó a cambiar la configuración", None
    try:
        run.puerto(ctx)
        time.sleep(3)  # por si abrir el puerto reinicia la placa
        original = copy.deepcopy(run.gpio_actual(ctx))
        base = original["outputs"][0]
        if base.get("pin", -1) < 0 or base.get("ledType") == "digital":
            raise Bloqueo(f"la salida 0 no es direccionable: {base}")
        with run.guarda(ctx, gpio=True):
            run.fijar(ctx, power=False)  # apaga toda la tira antes de acortar la salida
            time.sleep(1)
            cuerpo = {"outputs": [dict(base, ledCount=LEDS)],
                      "power": {"powerLimitEnabled": True, "maxTotalCurrentmA": MAX_MA,
                                "milliAmpsPerLedBase": MA_POR_LED}}
            est, r = run.api(ctx, "PATCH", "/config/gpio", {"gpio": cuerpo})
            ctx.comprobar(est == 200, "configuración de captura aceptada", (est, r))
            time.sleep(2)
            for titulo, de, a in ESCENARIOS:
                resultados.append((titulo, capturar(ctx, de, a)))
    except (Bloqueo, Fallo) as e:
        error = str(e)
    except KeyboardInterrupt:
        error = "interrumpido por el usuario"
    finally:
        if original is not None:
            try:
                despues = run.gpio_actual(ctx)
                restaurado = ("gpio y potencia iguales a los de antes" if despues == original
                              else "REVISAR: gpio no coincide con el de antes: " + json.dumps(original))
            except (Bloqueo, Fallo) as e:
                restaurado = f"REVISAR: no se pudo comprobar ({e}); antes era " + json.dumps(original)

    print(f"\nRestauración: {restaurado}")
    for linea in ctx.evidencias:
        print(f"Aviso: {linea}")
    if error or len(resultados) < len(ESCENARIOS):
        print(f"No se pudo capturar: {error}\nNo se ha guardado nada en docs/baseline/.")
        return 2

    for titulo, datos in resultados:
        if any(m["recibido_ms"] >= TRANSICION_MS for m in datos["muestras"]):
            avisos.append(f"{titulo}: alguna muestra llegó con la transición ya terminada")
        if datos["origen"][0] == (0, 0, 0) or datos["destino"][0] == (0, 0, 0):
            avisos.append(f"{titulo}: un estado estable está apagado")
    mismo = resultados[0][1]
    if mismo["origen"] != mismo["destino"]:
        avisos.append("mismo color: origen y destino no coinciden byte a byte")
    if not mas_oscuro(mismo):
        avisos.append("mismo color: no se observa el oscurecimiento previsto por C-14")
    ruta = informe(resultados, avisos, restaurado)
    print(f"Guardado en {ruta}")
    for a in avisos:
        print(f"Aviso: {a}")
    return 1 if avisos or restaurado.startswith("REVISAR") else 0


if __name__ == "__main__":
    sys.exit(main())
