# Plan de pruebas funcionales: efectos, driver LED y validación GPIO

- **Origen:** `doc/analisis/2026-11-28-efectos-y-gpio.md` (RF-1 a RF-38, RN, RNF, UAT-1 a UAT-39), `doc/tareas/2026-11-28-efectos-y-gpio.md` (fases y «Verificación de fase»), `doc/arquitectura/2026-11-28-efectos-y-gpio.md`, `doc/diseno/firmware-duxman-led.md`, `docs/baseline/HOW-TO-BASELINE.md`, `tools/test-api.py`. Novedades del Orquestador del 2026-11-29 (T-18 descartada, UAT-1 de DDP informativa).
- **Alcance:** F0 (preparar), F1 (entrega 1), F2 (entrega 2), F3 (entrega 3) y F4 (G6, cortable). Pruebas en placa solo en ESP32 DevKit (`esp32dev`). Solo se compila `esp32dev` mientras `esp32c3supermini`, `esp32s3`, `esp32c3supermini_fastled` y `esp32c3supermini_digital` sigan comentados en `platformio.ini`; el que se reactive vuelve a exigirse (RNF-6).
- **Estado:** borrador
- **Script:** `python.exe pruebas/funcionales/efectos-y-gpio/run.py --config pruebas/funcionales/efectos-y-gpio/config.json --hasta-fase F1 --nivel fase --entorno esp32dev` (para una entrega: `--nivel entrega`; con `--no-interactivo` lo manual queda pendiente)

## Entorno y precondiciones

- **Hardware:** ESP32 DevKit con el firmware de la fase subido por el usuario (`pio run -e esp32dev -t upload`; subir firmware lo lanza el usuario y el arnés lo pregunta). Una tira o ninguna: los volcados leen el buffer del bus, no la luz. Para PF-34 se configuran 4 salidas en pines 16, 17, 18 y 19 con pocos LEDs; no hace falta cablearlas.
- **Red y Serie:** `url` de la placa en `config.json` (copiar `config.ejemplo.json`, sin secretos). `puerto_serie` para el volcado `GET /api/v1/debug/pixels` (que solo existe por Serie, T-14) y para `debug/scene` (T-46). El script abre el puerto con DTR y RTS desactivados para no reiniciar la placa. Sin Serie, los casos que lo necesitan quedan `bloqueado`.
- **Estado de la placa:** cada caso que cambia configuración guarda antes `config/gpio`, `config/microphone` y `state`, y los restaura al terminar (también si falla). Importante: la configuración se persiste de forma diferida, así que no se reinicia la placa con una configuración de prueba puesta.
- **Compilaciones:** `DUX_DEBUG` para PF-82, PF-83, PF-85 y PF-86 (`debug_activo: true`); compilación normal para PF-84 (`debug_activo: false`) y para todas las medidas de rendimiento (SP-21).
- **Música:** PF-31, PF-33 y PF-34 piden una fuente de sonido cerca del micrófono; sin micrófono quedan `pendiente manual`.
- **Arranque con datos inválidos (PF-72 a PF-79):** el script genera las variantes de `config.json` y `profiles.json` en `pruebas/funcionales/efectos-y-gpio/_generado/` (carpeta sin versionar: puede contener la red de la placa) y guía al usuario para copiarlas a `data/`, ejecutar `pio run -e esp32dev -t uploadfs` y reiniciar. Al terminar se restaura la copia de seguridad que el script pide hacer antes con `GET /api/v1/config/all`.
- **Herramientas:** `pio` (el script usa la clave `pio` de `config.json`; si no está, el de `~/.platformio/penv`; si no, el del PATH), `tools/test-api.py` (se reutiliza tal cual en PF-40, sin duplicarlo), `tools/golden_efectos.py` (T-59) y `docs/postman` como contrato de la API. `tools/ddp_emisor.py` (T-45) no se necesita: el script trae su propio emisor DDP mínimo para F1.
- **Valores del tope de LEDs:** `presupuesto_leds` (T de RN-11) en `config.json`, que se fija en T-36; sin él, PF-61 y PF-64 quedan `bloqueado`.
- **Riesgo conocido, no probado como éxito:** la carrera del streaming con la reconfiguración (driver sin mutex, decisión del usuario 2026-11-29). PF-36 y PF-96 la ejecutan, anotan lo observado y no hacen fallar la fase.

## Inventario de entradas

| ID | Entrada | Tipo | Válido según especificación | Límites | Origen |
|---|---|---|---|---|---|
| E-1 | `gpio.outputs[i].pin` | número | ESP32: −1 o pin de RN-9 (0–39 salvo flash 6–11, inexistentes 20, 24, 28–31 y solo entrada 34–39); 0, 2, 12, 15 con aviso | sí | análisis DE-1, RN-9 |
| E-2 | `gpio.outputs` (longitud y forma) | json | Lista de 1 a 4 objetos; en ESP32 más de 4 se rechaza | sí | análisis DE-2, RF-19 |
| E-3 | `gpio.outputs[i].ledCount` | número | Entero 1..1500 por salida y total dentro del presupuesto T | sí | análisis DE-3, RN-11 |
| E-4 | `microphone.pins.bclk/ws/din` | número | ESP32: −1 o pin de la tabla, solo validado con micrófono activo, sin choque | sí | análisis DE-4, RF-27 |
| E-5 | `gpio.power.temperatureSensorPin` | número | ESP32: −1 o pin de la tabla, sin choque (solo cuenta con `thermalThrottlingEnabled`) | sí | análisis DE-5 |
| E-7 | Cuerpo JSON de `PATCH /state` y de `/config/*` | json | Objeto JSON; mal formado → 400 `invalid_json`; vacío → `invalid_payload` | sí | `API-v1.md` |
| E-8 | Perfiles (`/profiles/save`, `/apply`, `/default`) | json | Perfil con `gpio` válido; un perfil que no valida se rechaza con prefijo de sección | no | análisis RF-18, RF-21, diseño |
| E-9 | Importación `POST /config/all` | json | Esquema canónico; una sección inválida rechaza la importación sin cambios parciales | no | `Configuration-Schema.md`, RF-21 |
| E-10 | `brightness` global | número | Entero 0..255 | sí | `API-v1.md`, DE-10 |
| E-11 | `effectTransitionMs` | número | Entero 0..1500 | sí | `API-v1.md`, DE-9 |
| E-12 | `effectTransitionStyle` | enumerado | `fade` o `wipe` | no | `API-v1.md`, DE-9 |
| E-13 | `reactiveToAudio` y nivel de audio | booleano | `true` o `false`; el nivel sale del micrófono (0..255) | no | análisis DE-10 |
| E-14 | `primaryColors`, `backgroundColor` | texto | Hexadecimal de seis dígitos o RGB numérico válido | no | `API-v1.md` |
| E-15 | Frame DDP / E1.31 por UDP | mensaje | Paquete DDP con cabecera válida y 3 B por píxel | sí | análisis DE-12, RF-29 |
| E-16 | `microphone.fftSize` | enumerado | 256, 512, 1024 o 2048 (por defecto 512); sin efecto en el audio | sí | análisis RN-17, RF-38 |
| E-17 | Opciones G6 por salida: `reverse`, `mirror`, `offset`, `brightness` | config | `reverse`/`mirror` booleanos, `offset` 0..ledCount−1, `brightness` 0..255 | sí | análisis DE-6 a DE-8, RN-12 |
| E-18 | `/config.json` y `/profiles.json` guardados | archivo | Los de RF-31; lo inválido degrada según RF-31 y RN-10 | no | análisis RF-31, RF-32 |
| E-19 | Órdenes por Serie de depuración (`debug/pixels`, `debug/scene`) | mensaje | `{"output":i,"count":1..300}`; `{"freeze":bool,"timeMs","seed","audioLevel":0..255}` | sí | tareas T-14, T-46 |
| E-20 | Efecto elegido (`effect`) | enumerado | Uno de los 22 efectos de `availableEffects` (`GET /state`) | no | catálogo de efectos |
| E-22 | Verificación de F0: entornos `-e`, pruebas native, documentación | evento | `esp32dev` y los entornos de RNF-6 activos en `platformio.ini` compilan; `pio test -e native` pasa; los enlaces de `docs/` se resuelven | no | análisis RNF-6; tareas, «Verificación de fase» de F0 |

## Casos

| ID | Fase | Clase | Caso | Entradas | Requisitos | Tipo | Cuándo | Prioridad | Origen del esperado |
|---|---|---|---|---|---|---|---|---|---|
| PF-01 | F0 | positiva | `pio run -e esp32dev` termina con 0 errores, y también el de cada uno de `esp32c3supermini`, `esp32s3`, `esp32c3supermini_fastled` y `esp32c3supermini_digital` que esté activo (sin comentar) en `platformio.ini`; los comentados no se exigen; `esp32dev` comentado o ausente es fallo | E-22 | RNF-6 | automática | siempre | alta | análisis RNF-6 |
| PF-02 | F0 | inválida | Un entorno inexistente y un enlace roto sintético se rechazan con mensaje y sin traza (la herramienta de verificación no da por bueno lo malo) | E-22 | RNF-6 | automática | siempre | media | invariantes R1, R3 |
| PF-03 | F0 | positiva | `pio test -e native` ejecuta al menos una prueba y todas pasan | E-22 | RF-30 | automática | siempre | alta | análisis RF-30, UAT-30 |
| PF-04 | F0 | positiva | Los enlaces relativos de `docs/`, `README.md` y `CHANGELOG.md` se resuelven y no queda ninguna referencia a los tres documentos borrados | E-22 | F0-DOC | automática | siempre | media | tareas T-03, T-04, «Verificación de fase» F0 |
| PF-05 | F0 | positiva | Existe el baseline `docs/baseline/BASELINE_v1.0.0-beta1_*.md` con las cinco escenas y sus lecturas de `fps`, `frameTimeAvgUs`, `heapMinFreeBytes` y `renderStackWords` | E-22 | RNF-1, RNF-4 | automática | siempre | media | tareas T-06 |
| PF-116 | F0 | positiva | La matriz del job `build` de `.github/workflows/firmware-build-release.yml` contiene solo los entornos de placa (`esp32c3supermini`, `esp32dev`, `esp32s3`) activos en `platformio.ini` (hoy `[esp32dev]`), sin `native`, depuración, variantes de backend ni `include:`; un comentario nombra los que se reponen y el job compila el entorno de la matriz | E-22 | RNF-6 | automática | siempre | alta | tareas T-74, DT-16, «Verificación de fase» F0 |
| PF-06 | F1 | positiva | `GET /metrics` trae `showCount` como lista de enteros, una entrada por salida activa; `POST /metrics/reset` la pone a cero | E-20 | RF-28 | automática | siempre | alta | análisis RF-28, tareas T-13 |
| PF-07 | F1 | positiva | Con Lava Flow, 10 s: `showCount` sube lo mismo que `frameCount` (un `show()` por ciclo y salida, nunca más) | E-20 | RF-8, RF-28 | automática | siempre | alta | análisis RF-8, UAT-8 |
| PF-08 | F1 | positiva | Durante una transición `fade` de 1500 ms con cambios constantes de efecto, la diferencia de `showCount` por salida activa es igual a la de `frameCount` en el mismo intervalo (±2 de lectura) y nunca hay más de un `show()` por ciclo | E-11, E-12 | RF-8 | automática | siempre | alta | análisis RF-8, UAT-8; tareas T-15, criterio 3 |
| PF-09 | F1 | positiva | Efecto Fijo naranja `#FF8000`: el volcado de 10 píxeles de la salida 0 es uniforme, en orden lógico R ≥ G ≥ B y sin superar el color pedido | E-19, E-14 | RF-28 | mixta | siempre | alta | análisis RF-28, tareas T-14 |
| PF-10 | F1 | inválida | `debug/pixels` con `count` 0, 301, −1, salida 9, salida −1 y textos: `invalid_parameter` y la placa sigue viva | E-19 | RF-28 | automática | siempre | alta | tareas T-14; invariantes R1, R3 |
| PF-11 | F1 | límite | `debug/pixels` con `count` 1 y con el máximo que cabe en la salida (hasta 300): respuesta completa y coherente | E-19 | RF-28 | automática | siempre | media | tareas T-14, P-10 |
| PF-12 | F1 | hostil | Tramas hostiles por Serie (vacía, binaria, 4 KB, dos órdenes juntas, partidas, CRLF, UTF-8): la placa no se reinicia y la siguiente orden correcta responde | E-19 | RF-28 | automática | siempre | alta | invariantes R1, R4, R6 |
| PF-13 | F1 | positiva | Cada uno de los 22 efectos de `availableEffects` (`GET /state`) se activa y su volcado por Serie no es todo ceros (con sonido cerca del micrófono para los de audio); la placa sigue viva | E-20, E-19 | RF-28 | automática | siempre | alta | tareas F1, «Verificación de fase», T-15 |
| PF-14 | F1 | inválida | `effect` inexistente, vacío, numérico fuera de rango y `effectId` 256 o −1: 400 y el efecto activo no cambia | E-20 | RF-28 | automática | siempre | media | `API-v1.md`; invariantes R2, R3 |
| PF-15 | F1 | positiva | Con brillo 30, 50 y 255 y los efectos con factores > 1 (Stellar Twinkle, Trig Ribbon, Bouncing Physics) con `reactiveToAudio`, ningún canal del volcado supera el brillo elegido | E-10, E-13 | RF-6 | automática | siempre | alta | análisis RF-6, RN-4, UAT-6 |
| PF-16 | F1 | límite | Brillo 0, 1, 254 y 255 se aceptan y se ven en el volcado (0 apaga); −1, 256 y los extremos de 32 y 64 bits se rechazan sin cambios | E-10 | RF-6 | automática | siempre | alta | `API-v1.md`, RS-4 |
| PF-17 | F1 | inválida | `brightness` con texto, `null`, booleano, lista, objeto y decimal: 400 y sin cambios | E-10 | RF-6 | automática | siempre | media | `API-v1.md`, RS-4; invariantes R2, R3 |
| PF-18 | F1 | hostil | `brightness` con el catálogo de números hostiles (NaN, infinitos, `1,5`, `0x1A`, dígitos árabes…): rechazado sin cambios o aceptado solo si es un entero 0..255 | E-10 | RF-6 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-19 | F1 | positiva | Transición `fade` de 1000 ms entre dos efectos del mismo color fijo con límite de potencia activo (escala < 1): ningún frame muestreado es más oscuro que el color estable y cada canal queda entre origen y destino; y entre colores distintos queda entre ambos | E-11, E-12 | RF-7 | mixta | siempre | alta | análisis RF-7 (a)–(d), UAT-7 |
| PF-20 | F1 | positiva | Transición `wipe` de 1500 ms entre rojo y azul con límite de potencia activo (escala < 1), muestreando la salida activa de más LEDs (a igualdad, la última): cada píxel muestreado es exactamente el de origen o el de destino | E-12 | RF-7 | mixta | siempre | alta | análisis RF-7 (c), UAT-7 |
| PF-21 | F1 | límite | `effectTransitionMs` 0, 1, 1499 y 1500 aceptados (0 sin transición); −1, 1501 y los extremos de 32 y 64 bits rechazados sin cambios | E-11 | RF-7 | automática | siempre | alta | `API-v1.md` |
| PF-22 | F1 | inválida | `effectTransitionMs` con texto, `null`, booleano, lista y decimal: 400 y sin cambios | E-11 | RF-7 | automática | siempre | media | `API-v1.md`, RS-4 |
| PF-23 | F1 | hostil | `effectTransitionMs` con el catálogo de números hostiles | E-11 | RF-7 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-24 | F1 | inválida | `effectTransitionStyle` con `dissolve`, vacío, número, `null`: 400 y sin cambios (mayúsculas: solo se exige que sea controlado, P-5) | E-12 | RF-7 | automática | siempre | media | `API-v1.md` |
| PF-25 | F1 | inválida | Colores `#GGGGGG`, `#FFF`, `red`, `#FF00001`, `-1`, lista vacía: 400 y sin cambios | E-14 | RF-3 | automática | siempre | media | `API-v1.md` |
| PF-26 | F1 | hostil | Colores con el catálogo de textos hostiles (NUL, 100 000 caracteres, HTML, `%s%n`…): rechazados sin cambios, sin reinicio ni traza | E-14 | RF-3 | automática | siempre | media | invariantes R1, R3, R5 |
| PF-27 | F1 | inválida | Cuerpos sin cerrar, vacío, lista, `null` y número en `PATCH /state` y `/config/gpio`: 400 `invalid_json` o `invalid_payload` y sin cambios | E-7 | RF-28 | automática | siempre | alta | `API-v1.md`; invariantes R2, R3 |
| PF-28 | F1 | hostil | Catálogo de JSON hostiles (claves duplicadas, NaN, anidado de 10 000 niveles, número enorme) contra `PATCH /state`: controlado, sin reinicio y la siguiente petición correcta funciona | E-7 | RF-28 | automática | siempre | alta | invariantes R1, R4, R6 |
| PF-29 | F1 | límite | Cuerpos de 1 KB, 16 KB y 64 KB válidos pero grandes, y uno de 1 MB (si `probar_1mb`): la placa responde o corta, no se reinicia y sigue sirviendo | E-7 | RF-28 | automática | siempre | media | invariantes R1, R4, P-7 |
| PF-30 | F1 | robustez | Ráfaga de 60 cambios de efecto con transición de 1500 ms: sin reinicio, `showCount` ≤ `frameCount`, `heapMinFreeBytes` baja ≤ 2048 B | E-11, E-20 | RF-8 | automática | siempre | alta | análisis RF-8, RNF-5; invariantes R1, R6 |
| PF-31 | F1 | positiva | Dos luces se cruzan en Gradient Meteor: en el cruce el píxel es más claro que cada una, nunca más oscuro (UAT-3) | E-20 | RF-3 | mixta | en entrega | alta | análisis RF-3, UAT-3 |
| PF-32 | F1 | positiva | Un píxel aislado con `blur` en Scanning Pulse: los vecinos izquierdo y derecho se ven iguales (UAT-4) | E-20 | RF-4 | mixta | en entrega | alta | análisis RF-4, UAT-4 |
| PF-33 | F1 | positiva | Con música fuerte, brillo 30 y Stellar Twinkle y Audio Spectrum: ningún canal del volcado supera 30 (UAT-6) | E-13, E-10 | RF-6 | mixta | en entrega | alta | análisis RF-6, UAT-6 |
| PF-34 | F1 | positiva | Cuatro salidas (pines 16–19) y Audio Spectrum con música: la cuarta salida tiene píxeles encendidos (UAT-9) | E-2, E-13 | RF-9 | mixta | en entrega | alta | análisis RF-9, RN-6, UAT-9 |
| PF-35 | F1 | inválida | `reactiveToAudio` con `"yes"`, 2, `null`, lista: 400 y sin cambios | E-13 | RF-6 | automática | siempre | baja | `API-v1.md`, RS-4 |
| PF-36 | F1 | robustez | Informativo (limitación conocida): 30 s de DDP con una reconfiguración de `ledCount` por segundo; se anota si hubo reinicio y la bajada de `heapMinFreeBytes`; no hace fallar la fase | E-15, E-3 | RF-1 | automática | en entrega | media | análisis RF-1, UAT-1; decisión del usuario 2026-11-29 |
| PF-37 | F1 | positiva | `fftSize` 256, 512, 1024 y 2048 responden 200 como hoy | E-16 | RF-38 | automática | siempre | media | análisis RF-38, UAT-39 |
| PF-38 | F1 | inválida | `fftSize` 300, 0, −1, 4096, `"512"`, `null`: `invalid_microphone_fft_size` y sin cambios | E-16 | RF-38 | automática | siempre | media | análisis RF-38, UAT-39 |
| PF-39 | F1 | límite | `fftSize` 255, 256, 2048 y 2049 en el borde del conjunto | E-16 | RF-38 | automática | siempre | baja | análisis RN-17 |
| PF-40 | F1 | positiva | Regresión de contrato: `tools/test-api.py --non-interactive` sale con 0 | E-20 | RF-28 | automática | siempre | alta | tareas, «Verificación de fase» F1 |
| PF-41 | F1 | positiva | Las cinco escenas del baseline (lecturas a los 10 s y 40 s): `fps` ≥ 40, `frameTimeAvgUs` ≤ 8000, `frameTimeMaxUs` ≤ 15000, `heapFreeBytes` ≥ 30000, `renderStackWords` ≥ 128 | E-20, E-10 | RNF-1, RNF-3, RNF-4 | automática | en entrega | alta | análisis RNF-1, RNF-3, RNF-4 |
| PF-42 | F1 | robustez | Efecto Lava Flow 10 min: `heapMinFreeBytes` baja ≤ 2048 B respecto a los 60 s | E-20 | RNF-5 | automática | en entrega | media | análisis RNF-5, UAT-14 |
| PF-43 | F2 | positiva | Pin 16 y −1 aceptados en la salida 0 (−1 la desactiva), y se restaura | E-1 | RF-15 | automática | siempre | alta | análisis RF-15, RN-9 |
| PF-44 | F2 | inválida | Pines 6–11 (flash), 20, 24, 28–31 (inexistentes) y 34–39 (solo entrada): 400 `pin_reserved_output_0`, `invalid_pin_output_0` o `pin_input_only_output_0` y sin cambios | E-1 | RF-15, RF-16, RF-21 | automática | siempre | alta | análisis RF-15, RF-16, RN-9, UAT-15, UAT-16 |
| PF-45 | F2 | límite | −2, −1, 0, 1, 33, 34, 39, 40, 127, 128, 200, 255, 256 y los extremos de 32 y 64 bits: aceptado solo si es −1 o un pin válido; `pin: 200` se rechaza | E-1 | RF-15 | automática | siempre | alta | análisis RF-15, UAT-15 |
| PF-46 | F2 | hostil | Pin con el catálogo de números hostiles, textos, `null`, lista y objeto: rechazado sin cambios o aceptado solo si es un entero válido | E-1 | RF-15 | automática | siempre | alta | invariantes R1, R2, R3 |
| PF-47 | F2 | positiva | Pines 0, 2, 12 y 15: 200, `ok:true`, `warnings` con `boot_pin_output_0` y la configuración queda aplicada | E-1 | RF-17 | automática | siempre | alta | análisis RF-17, UAT-17 |
| PF-48 | F2 | inválida | PATCH con 5 salidas y con 8: 400 `too_many_outputs` y sin cambios | E-2 | RF-19 | automática | siempre | alta | análisis RF-19, UAT-19 |
| PF-49 | F2 | límite | 4 salidas (pines 16–19) aceptadas; 1 salida aceptada; 5 y 100 rechazadas; lista vacía controlada (P-4) | E-2 | RF-19 | automática | siempre | alta | análisis RF-19, DE-2 |
| PF-50 | F2 | hostil | `outputs` como texto, objeto, `null`, número y lista con elementos no objeto (`1`, `"a"`, `null`, `[]`): controlado y sin cambios | E-2 | RF-19 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-51 | F2 | inválida | Pin LED igual a `ws`, `bclk` o `din` con el micrófono activo, por `PATCH /config/gpio` y por `PATCH /config/microphone`: 400 `pin_conflict_…` y sin cambios | E-4, E-1 | RF-18 | automática | siempre | alta | análisis RF-18, RN-10, UAT-18 |
| PF-52 | F2 | positiva | Perfil que mueve el LED del pin 5 al 4 y el `ws` del 4 al 5 se acepta (comprobación sobre la configuración completa) | E-4, E-8 | RF-18 | automática | siempre | alta | análisis RF-18, UAT-18 |
| PF-53 | F2 | límite | Pines del micrófono −1, 0, 39, 40, 200 y 6–11 con micrófono activo: aceptado solo si es −1 o válido (34–39: controlado, P-3) | E-4 | RF-27 | automática | siempre | media | análisis RF-27, RN-9 |
| PF-54 | F2 | hostil | Pines del micrófono con números hostiles y textos, micrófono activo: rechazado sin cambios o entero válido | E-4 | RF-27 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-55 | F2 | inválida | Pin 7 en el micrófono: con el micrófono desactivado se acepta (RF-27) y con él activo se rechaza | E-4 | RF-27 | automática | siempre | alta | análisis RF-27 |
| PF-56 | F2 | positiva | De fábrica, `PATCH /config/microphone {"gainPercent":50}` responde 200, conserva el perfil Gledopto y tras reiniciar la placa no vuelve a los valores por defecto | E-4 | RF-27 | automática | en entrega | alta | análisis RF-27, UAT-27 |
| PF-57 | F2 | inválida | `temperatureSensorPin` igual a un pin LED con `thermalThrottlingEnabled` true: `pin_conflict_…`; con él en false se acepta | E-5 | RF-18 | automática | siempre | alta | análisis RF-18, RN-10 |
| PF-58 | F2 | límite | `temperatureSensorPin` −1, 0, 39, 40, 200 y 6–11 con `thermalThrottlingEnabled` true: fuera de rango o de flash rechazado | E-5 | RF-18 | automática | siempre | media | análisis DE-5, RN-9 |
| PF-59 | F2 | hostil | `temperatureSensorPin` con números hostiles y textos | E-5 | RF-18 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-60 | F2 | inválida | `micrófono.enabled` y `thermalThrottlingEnabled` con `"yes"`, 2, `null`, lista: 400 y sin cambios | E-4, E-5 | RF-27 | automática | siempre | baja | RS-4 |
| PF-61 | F2 | positiva | Secuencia de UAT-20 con el tope T y el pico de RN-11 (1500 → 10 → 1500, otra salida a 1500, 4 × 1500): se acepta si el total ≤ T y se rechaza `led_budget_exceeded` si > T; con la configuración máxima, `heapFreeBytes` ≥ 30000 y `heapLargestBlockBytes` ≥ mayor buffer + 8192 | E-3 | RF-20, RNF-3 | automática | siempre | alta | análisis RF-20, RN-11, UAT-20 |
| PF-62 | F2 | límite | `ledCount` 0, 1, 1500, 1501, −1, 65535 y 65536: aceptado solo 1..1500 dentro del presupuesto | E-3 | RF-20 | automática | siempre | alta | análisis DE-3 |
| PF-63 | F2 | hostil | `ledCount` con números hostiles, textos, `null`, lista y decimal | E-3 | RF-20 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-64 | F2 | inválida | Configuración que supera el presupuesto (T + 1 LEDs en total): 400 `led_budget_exceeded` y sin cambios | E-3 | RF-20, RF-21 | automática | siempre | alta | análisis RF-20, RN-11 |
| PF-65 | F2 | positiva | Todo rechazo del run tiene forma `{"ok":false,"error":"<código>"}` con HTTP 400, los avisos van en `warnings` aparte y los códigos nuevos están en el OpenAPI | E-1 | RF-21 | automática | siempre | alta | análisis RF-21, UAT-21, RS-4 |
| PF-66 | F2 | positiva | `heapLargestBlockBytes` es entero, ≥ 0 y ≤ `heapFreeBytes` | E-20 | RF-34 | automática | siempre | media | análisis RF-34, UAT-34 |
| PF-67 | F2 | positiva | `configRejectedCount` sube 3 con tres rechazos (PATCH, perfil, importación), no sube con uno válido, sigue igual tras `POST /metrics/reset` y vuelve a 0 al reiniciar | E-1, E-8, E-9 | RF-33 | automática | siempre | alta | análisis RF-33, UAT-33 |
| PF-68 | F2 | inválida | Perfil guardado y aplicado con pin 7, con 5 salidas y con choque con el micrófono: 400 con el prefijo de sección (`gpio_…`) o `pin_conflict_…` y el perfil activo no cambia | E-8 | RF-21 | automática | siempre | alta | análisis RF-18, RF-21, diseño |
| PF-69 | F2 | hostil | Perfiles con el catálogo de JSON hostiles y con `id` de texto hostil (rutas `../`, NUL, 100 000 caracteres): controlado y la lista de perfiles queda intacta | E-8 | RF-21 | automática | siempre | media | invariantes R1, R2, R5 |
| PF-70 | F2 | inválida | `POST /config/all` con `gpio` inválido (pin 7), con una sección buena y otra mala y con 5 salidas: 400 y ninguna sección cambia (sin cambios parciales) | E-9 | RF-21 | automática | siempre | alta | `API-v1.md`, RF-21; invariante R2 |
| PF-71 | F2 | hostil | `POST /config/all` con JSON hostiles y con un export válido modificado (tipos cambiados, claves duplicadas): controlado y la configuración sigue intacta | E-9 | RF-21 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-72 | F2 | inválida | Arranque con 1 de 3 salidas inválida: queda en `pin` −1, las otras dos y las demás secciones se conservan y `bootWarnings` trae `output_disabled_<i>` (UAT-31, UAT-32) | E-18 | RF-31, RF-32 | mixta | en entrega | alta | análisis RF-31, RF-32, UAT-31, UAT-32 |
| PF-73 | F2 | inválida | Arranque con `gpio` que solo supera el presupuesto: se conserva entera y hay aviso `led_budget_exceeded` | E-18 | RF-31 | mixta | en entrega | alta | análisis RF-31, RN-11 |
| PF-74 | F2 | inválida | Arranque con 5 salidas: `gpio` por defecto con aviso `section_restored_gpio` | E-18 | RF-31 | mixta | en entrega | alta | análisis RF-31, SP-20 |
| PF-75 | F2 | inválida | Arranque con dos salidas en el mismo pin: la de mayor índice pasa a −1 con `output_disabled_<i>` | E-18 | RF-31 | mixta | en entrega | alta | análisis RF-31 |
| PF-76 | F2 | inválida | Arranque con el perfil de arranque inválido: se descarta (`profile_discarded`), arranca el perfil por defecto y no se pierde ninguna otra sección ni perfil | E-18 | RF-31 | mixta | en entrega | alta | análisis RF-31, UAT-31 |
| PF-77 | F2 | positiva | Arranque limpio: `GET /state` trae `bootWarnings` y vale `[]` (y vuelve a `[]` tras un reinicio posterior sin problemas) | E-18 | RF-32 | mixta | en entrega | alta | análisis RF-32, UAT-32 |
| PF-78 | F2 | límite | Arranque con más de 8 avisos (salidas inválidas, secciones inválidas y perfiles descartados): `bootWarnings` tiene exactamente 8 códigos, los 8 primeros | E-18 | RF-32 | mixta | en entrega | media | análisis RF-32 |
| PF-79 | F2 | hostil | Arranque con `config.json` vacío, solo BOM, UTF-16, con NUL, truncado y de 1 línea larga: la placa arranca, no entra en bucle de reinicio y deja valores por defecto utilizables (R1, R6) | E-18 | RF-31 | mixta | en entrega | alta | análisis RF-31; invariantes R1, R6, R7 |
| PF-80 | F2 | robustez | Fuzzing de 150 cuerpos de `PATCH /config/gpio` con semilla: respuesta 200 o 400, sin reinicio, y la configuración resultante siempre válida (sin pines prohibidos, sin duplicados, ≤ 4 salidas, dentro del presupuesto) | E-1, E-2, E-3 | RF-15, RF-19, RF-20 | automática | siempre | alta | invariantes R1, R2, R3, R6 |
| PF-81 | F2 | robustez | 50 ciclos de `PATCH /config/gpio` (1500 → 10 → 1500) en 60 min: `heapMinFreeBytes` baja ≤ 2048 B respecto al primer ciclo (en F2 se anota; desde F3 bloquea con `rnf8_bloquea`) | E-3 | RF-20 | automática | en entrega | alta | análisis RNF-8, UAT-37 |
| PF-82 | F3 | positiva | Con `DUX_DEBUG`, `debug/scene` con `freeze:true`: dos volcados idénticos; con `freeze:false` el efecto vuelve a moverse; tras reiniciar la bandera está desactivada | E-19 | RF-35 | automática | siempre | alta | análisis RF-35, UAT-35 |
| PF-83 | F3 | inválida | `debug/scene` con `audioLevel` 256 y −1, `timeMs` negativo, `seed` enorme, `freeze` textual y campos que faltan: rechazo claro y sin caída | E-19 | RF-35 | automática | siempre | media | tareas T-46; invariantes R1, R3 |
| PF-84 | F3 | positiva | En la compilación normal, `debug/scene` no existe (orden desconocida) | E-19 | RF-35 | automática | siempre | media | análisis RF-35, UAT-35 |
| PF-85 | F3 | positiva | `tools/golden_efectos.py --comparar`: los 13 efectos de `visual-only` a brillo 30, 120 y 255 coinciden byte a byte | E-20, E-10 | RF-36, RF-12 | automática | siempre | alta | análisis RF-36, RF-12, UAT-12, UAT-36 |
| PF-86 | F3 | positiva | Se cambia un byte a mano en una copia del golden: la comparación falla y señala efecto y brillo | E-20 | RF-36 | mixta | en entrega | media | análisis RF-36, UAT-36 |
| PF-87 | F3 | positiva | Con Fijo y colores 0, 14, 15, 16, 127, 128, 254 y 255 a brillo 0, 1, 30, 120 y 255 (límite de potencia apagado): el volcado coincide byte a byte con `⌊LUT[c]·B/255 + 0,5⌋` | E-10, E-14 | RF-5, RF-10 | automática | siempre | alta | análisis RN-3, RF-5, RF-10, UAT-10 |
| PF-88 | F3 | límite | Gris Fijo con brillo 0..255: la salida es no decreciente, 0 en brillo 0 y `LUT[c]` en brillo 255 | E-10 | RF-10 | automática | siempre | alta | análisis RN-3 |
| PF-89 | F3 | positiva | Gradient Meteor, Scanning Pulse y Triple Chase (escenas `show` y `aggressive`): en el volcado ningún píxel queda fijo por encima del fondo durante más de 4 s y se ve cabeza con cola degradada (UAT-2) | E-20 | RF-2 | mixta | en entrega | alta | análisis RF-2, RN-15, UAT-2 |
| PF-90 | F3 | positiva | Efecto Fijo 10 s: `showCount` solo sube por el refresco de ~1000 ms (8 a 12) mientras `frameCount` sigue subiendo | E-20 | RF-13 | automática | siempre | alta | análisis RF-13, RN-7, UAT-13 |
| PF-91 | F3 | robustez | 60 cambios mínimos de un byte (brillo ±1, color ±1) a 300 ms: cada uno se refleja en el volcado en ≤ 1000 ms y no queda ninguno sin enviar | E-10 | RF-13 | automática | siempre | alta | análisis RF-13, RN-7 |
| PF-92 | F3 | positiva | Frame DDP (100,100,100) con brillo 255 llega como 100 (sin gamma) y con brillo 128 como 50 (límite de potencia apagado) | E-15, E-10 | RF-29 | automática | siempre | alta | análisis RF-29, RN-16, UAT-29 |
| PF-93 | F3 | límite | Frame DDP de 1 píxel, de `ledCount` píxeles y de 1500 píxeles con rampa: el volcado muestra cada valor tal cual (sin gamma) | E-15 | RF-29 | automática | siempre | media | análisis RF-29 |
| PF-94 | F3 | inválida | Paquetes DDP con versión 0, tipo de dato desconocido, longitud mayor que el paquete, cabecera truncada y vacío: ignorados, sin reinicio, y el siguiente frame válido se muestra | E-15 | RF-29 | automática | siempre | alta | invariantes R1, R3, R6 |
| PF-95 | F3 | hostil | Fuzzing de 300 paquetes UDP aleatorios hacia 4048 y 5568 con semilla: sin reinicio, `heapMinFreeBytes` baja ≤ 2048 B y el siguiente frame válido se muestra | E-15 | RF-29 | automática | siempre | alta | invariantes R1, R4, R6 |
| PF-96 | F3 | límite | Informativo: frame DDP de tamaño distinto a `ledCount` (menor y mayor); se anota si se descarta (DA-5 (d), novedad del Orquestador) o se rellena/recorta; no hace fallar la fase (P-2) | E-15 | RF-1 | automática | en entrega | media | análisis RF-1; novedad del Orquestador 2026-11-29 |
| PF-97 | F3 | positiva | Búsqueda de «FFT» y «espectro de frecuencias» en README, wiki y ayuda de la interfaz: ninguna afirma que el firmware calcula una FFT; `fftSize` figura como reservado sin efecto | E-16 | RF-37, RF-38 | automática | siempre | media | análisis RF-37, UAT-38 |
| PF-98 | F3 | positiva | En `firmware/src/effects/` ninguna lectura de `s.brightness`, ninguna reserva de canvas (`allocate`) y ningún `new`/`malloc` | E-20 | RF-1, RF-10, RF-14 | automática | siempre | media | análisis RF-1, RF-10, RF-14 (revisión de código) |
| PF-99 | F3 | robustez | 40 reconfiguraciones rápidas de `ledCount` (60 ↔ 300 ↔ 1500) con Gradient Meteor: el volcado tiene el tamaño nuevo, sin reinicio y sin bajar `heapMinFreeBytes` más de 2048 B | E-3 | RF-1, RF-14 | automática | siempre | alta | análisis RF-1, RF-14, UAT-14 |
| PF-100 | F3 | positiva | Escenas baseline de Lava Flow, Polar Ice y Trig Ribbon: 3 mediciones de `frameTimeAvgUs` a los 40 s, medianas y dispersión anotadas, y puerta de R2 calculada; nada supera 8000 µs | E-20 | RF-11, RNF-1, RNF-2 | automática | en entrega | media | análisis RF-11, UAT-11 |
| PF-101 | F3 | positiva | Degradado y el perfil real del usuario a brillo 30, 120 y 255 con y sin gamma: el usuario acepta lo que ve (UAT-5, riesgo RI-2 aceptado) | E-10 | RF-5 | mixta | en entrega | media | análisis RF-5, UAT-5 |
| PF-102 | F1 | positiva | UAT de la entrega 1 (UAT-3, 4, 6, 7, 8, 9, 28, 30) recorrida con el usuario siguiendo el manual | E-20 | RF-3, RF-4, RF-6, RF-7, RF-8, RF-9, RF-28 | aceptación | en entrega | alta | análisis, UAT de la entrega 1 |
| PF-103 | F2 | positiva | UAT de la entrega 2 (UAT-15 a 21, 27, 30, 31 a 34) recorrida con el usuario | E-1 | RF-15, RF-16, RF-17, RF-18, RF-19, RF-20, RF-21, RF-27, RF-31, RF-32, RF-33, RF-34 | aceptación | en entrega | alta | análisis, UAT de la entrega 2 |
| PF-104 | F3 | positiva | UAT de la entrega 3 (UAT-1, 2, 5, 10 a 14, 29, 35, 36, 38, 39) recorrida con el usuario | E-20 | RF-1, RF-2, RF-5, RF-10, RF-11, RF-12, RF-13, RF-14, RF-29, RF-35, RF-36 | aceptación | en entrega | alta | análisis, UAT de la entrega 3 |
| PF-105 | F4 | positiva | `reverse` true: el píxel físico i es el lógico `ledCount−1−i` (degradado fijo, volcado antes y después) | E-17 | RF-22 | automática | siempre | alta | análisis RF-22, UAT-22 |
| PF-106 | F4 | positiva | `offset` N: el volcado es el original rotado N posiciones con vuelta | E-17 | RF-23 | automática | siempre | alta | análisis RF-23, UAT-23 |
| PF-107 | F4 | positiva | `brightness` 128 en la salida 1 y 255 en la 0: la salida 1 sale al valor de RN-3 con K = 128 | E-17 | RF-24 | automática | siempre | alta | análisis RF-24, RN-3, UAT-24 |
| PF-108 | F4 | positiva | `mirror` con `ledCount` par e impar: la segunda mitad repite la primera en orden inverso y el píxel central queda como lo pinta el efecto | E-17 | RF-25 | automática | siempre | alta | análisis RF-25, RN-12, UAT-25 |
| PF-109 | F4 | positiva | Las ocho combinaciones de `reverse`, `mirror` y `offset` con `ledCount` 7 y 8 coinciden con el modelo de RN-12 (espejo, invertir, desplazar) | E-17 | RF-22, RF-23, RF-25 | automática | siempre | alta | análisis RN-12 |
| PF-110 | F4 | límite | `offset` 0, `ledCount`−1 aceptados; `ledCount` y −1 rechazados; `brightness` 0 (apaga), 255 aceptados y −1, 256 rechazados con `invalid_<opción>_output_<i>` | E-17 | RF-26 | automática | siempre | alta | análisis RF-26, RN-12 |
| PF-111 | F4 | inválida | `reverse`/`mirror` con 1, `"true"`, `null`; `offset` y `brightness` con texto, decimal, `null`: `invalid_<opción>_output_<i>` y sin cambios | E-17 | RF-26 | automática | siempre | media | análisis RF-26, RS-4 |
| PF-112 | F4 | hostil | Opciones G6 con números y textos hostiles y JSON hostiles: rechazo sin cambios ni reinicio | E-17 | RF-26 | automática | siempre | media | invariantes R1, R2, R3 |
| PF-113 | F4 | positiva | Perfil guardado sin las cuatro claves: al aplicarlo salen los neutros (`false`, 0, 255, `false`); y las cuatro opciones persisten tras reiniciar | E-17, E-8 | RF-26 | automática | siempre | alta | análisis RF-26, UAT-26 |
| PF-114 | F4 | robustez | Bajar `ledCount` por debajo de un `offset` ya fijado: o se rechaza con 400 o se acepta con el `offset` coherente (< `ledCount`); nunca se queda un `offset` fuera de rango ni se reinicia (P-4) | E-17, E-3 | RF-23 | automática | siempre | alta | análisis RN-12; invariantes R1, R2, R3 |
| PF-115 | F4 | positiva | UAT de G6 (UAT-22 a 26) recorrida con el usuario: tira en U, desplazamiento con Meteor, brillo propio, espejo y perfil antiguo | E-17 | RF-22, RF-23, RF-24, RF-25, RF-26 | aceptación | en entrega | media | análisis, UAT-22 a UAT-26 |

### Detalle de los casos con pasos manuales

- **PF-09, PF-19, PF-20 (mixtas):** el script actúa por API y Serie y mide; el usuario solo confirma que el volcado coincide con lo que ve en la tira si la hay. Sin tira, la confirmación visual se omite y el caso se decide por el volcado.
- **PF-31, PF-32, PF-33, PF-34, PF-101:** el script prepara la escena y el usuario mira la tira o pone música; cada paso dice qué ver y qué significa un fallo (columna «Resultado en fallo» de la UAT).
- **PF-56:** el script pide al usuario que reinicie (o lo hace con `POST /system/restart`) y espera a que la placa responda.
- **PF-72 a PF-79:** el script genera cada variante, la deja en `_generado/` y guía: copia a `data/`, `pio run -e esp32dev -t uploadfs`, reinicio; después lee `GET /state` y `GET /config/gpio`. Al final restaura la copia de seguridad.
- **PF-82 y PF-86:** necesitan la compilación `DUX_DEBUG` y `tools/golden_efectos.py`; sin ellos `bloqueado`.

## Requisitos

| ID | Requisito |
|---|---|
| RF-1 | Buffer lógico persistente; streaming sin escribir en memoria liberada (30 s DDP con reconfiguración: informativo) |
| RF-2 | Estela persistente en Gradient Meteor, Scanning Pulse y Triple Chase |
| RF-3 | `addPixel` satura en 255 |
| RF-4 | `blur` simétrico |
| RF-5 | Gamma 2,2 en toda salida con color por píxel salvo el streaming |
| RF-6 | `reactiveGain` con tope: nunca por encima del brillo elegido |
| RF-7 | Transición sin doble límite de potencia ni gamma |
| RF-8 | Como mucho un `show()` por salida y ciclo |
| RF-9 | Audio Spectrum dibuja la cuarta salida |
| RF-10 | Tabla de salida: gamma, brillo global, brillo propio y límite |
| RF-11 | R2 con puerta de medida |
| RF-12 | R3: volcados idénticos con `audioLevel` 0 y 200 |
| RF-13 | R4: no hay `show()` si el frame no cambió |
| RF-14 | Memoria de render reservada al configurar |
| RF-15 | Validación de pines con la tabla de ESP32 |
| RF-16 | Pines 34–39 rechazados como salida |
| RF-17 | Pines de arranque aceptados con aviso |
| RF-18 | Choques entre salida LED, micrófono y sensor |
| RF-19 | Más de 4 salidas rechazado |
| RF-20 | Presupuesto de LEDs |
| RF-21 | Formato de errores y avisos, y OpenAPI |
| RF-22 | G6 invertir sentido |
| RF-23 | G6 desplazamiento |
| RF-24 | G6 brillo propio |
| RF-25 | G6 espejo |
| RF-26 | G6 por API y perfiles, con neutros |
| RF-27 | Micrófono: pines solo con micrófono activo y Gledopto solo en ESP32 |
| RF-28 | `showCount` y volcado por Serie |
| RF-29 | Streaming con brillo, límite y G6; sin gamma |
| RF-30 | Entorno native |
| RF-31 | Arranque con datos inválidos |
| RF-32 | `bootWarnings` |
| RF-33 | `configRejectedCount` |
| RF-34 | `heapLargestBlockBytes` |
| RF-35 | Bandera de depuración `DUX_DEBUG` |
| RF-36 | Golden de los 13 efectos |
| RF-37 | Documentación sin promesa de FFT |
| RF-38 | `fftSize` reservado |
| RNF-1 | Rendimiento: fps ≥ 40, media ≤ 8000 µs, máximo ≤ 15000 µs |
| RNF-2 | R2: mediana mejor que la dispersión (se anota) |
| RNF-3 | Memoria: heap libre ≥ 30000 B y bloque mayor |
| RNF-4 | `renderStackWords` ≥ 128 |
| RNF-5 | Estabilidad: 10 min con bajada ≤ 2048 B |
| RNF-6 | Compila `esp32dev` con 0 errores; los entornos C3 y S3 de RNF-6 solo se exigen si están activos en `platformio.ini` |
| F0-DOC | La documentación de `docs/` queda unificada y sin enlaces rotos (T-01 a T-05) |

## Fuera de alcance

- **Pruebas unitarias de las tareas tdd** (`firmware/test/`): son del Probador en modo *pruebas unitarias*; aquí solo se comprueba que `pio test -e native` pasa (PF-03).
- **C3 y S3:** no se prueban en placa y, mientras sus entornos sigan comentados en `platformio.ini`, tampoco se compilan; el que se reactive vuelve a exigirse en PF-01 (RNF-6). El perfil Gledopto en esas placas se verifica por prueba native o revisión (RF-27).
- **Carrera del streaming sin mutex:** riesgo aceptado; PF-36 y PF-96 solo la anotan.
- **RF-1 (parte «30 s de DDP» como criterio de aceptación):** pasa a informativo por decisión del usuario (2026-11-29).
- **`insufficient_memory` por falta real de RAM** (RF-14): no hay forma externa y segura de agotar el heap; se verifica por revisión de código (PF-98) y por el comportamiento de `led_budget_exceeded`.
- **Criterios no observables desde fuera:** `EffectCanvas1D` como vista sin memoria propia, el barrido V 0..255 × fade 18..24 (RF-2) y la referencia en coma flotante de RN-3 para todo B, K y canal: son de las pruebas native de sus tareas.
- **G5, G7, E6, FFT, OTA, segmentos virtuales:** fuera del análisis.

## Preguntas abiertas

| ID | Pregunta | Efecto en el plan |
|---|---|---|
| P-1 | El análisis habla de `PATCH /api/v1/gpio` y `/microphone`; las rutas reales son `/api/v1/config/gpio` y `/api/v1/config/microphone`. ¿Se confirma que las reales son las correctas? | El script usa las reales. |
| P-2 | Para un frame DDP de tamaño distinto: el Orquestador dice que DA-5 (d) «se mantiene: se descarta», pero el documento de tareas (PA-2, T-22, T-65) dice que no se implementa y que se rellena o recorta. ¿Cuál es el esperado? | PF-96 es informativo y anota lo observado. |
| P-3 | ¿Los pines 34–39 son válidos para `din` del micrófono (solo entrada) o se rechazan igual que como salida (RN-9)? | PF-53 solo exige comportamiento controlado para 34–39. |
| P-4 | ¿Qué se espera de `outputs: []` (cero salidas) y de reducir `ledCount` por debajo de un `offset` fijado? | PF-49 y PF-114 exigen solo R1–R3 y coherencia. |
| P-5 | ¿Un valor numérico como texto (`"60"`) o con decimales (`60.0`) se rechaza (RS-4, tipos) o se acepta? ¿`FADE` en mayúsculas? | Se asume rechazar texto y decimales; mayúsculas, solo controlado. |
| P-6 | ¿Cuál es la forma exacta del perfil (secciones `gpio` y `microphone`) en `/profiles/save` para el intercambio de UAT-18? | PF-52 intenta `{"profile":{"gpio":…,"microphone":…}}` y queda `bloqueado` si el firmware no lo admite. |
| P-7 | ¿Qué tamaño máximo de cuerpo HTTP admite el firmware? | PF-29 limita a 64 KB; 1 MB solo con `probar_1mb`. |
| P-8 | Para pines de flash o inexistentes, ¿es `pin_reserved_output_<i>` o `invalid_pin_output_<i>`? (RF-15 dice «o») | PF-44 acepta cualquiera de los dos. |
| P-9 | En `debug/pixels`, ¿qué devuelve un `count` mayor que `ledCount` de la salida? | PF-11 acepta `ok:true` con menos píxeles o `invalid_parameter`. |
| P-10 | ¿Qué cuenta como «rechazo» de `configRejectedCount`: un `PATCH /state` 400 o un JSON mal formado en `/config/*`? | PF-67 usa solo rechazos de validación de `gpio`, perfil e importación. |
| P-11 | El CLI de `tools/golden_efectos.py` y si el golden incluye `audioLevel` 0 y 200 (RF-12) aún no existen. | PF-85 usa la orden de `config.json` (`golden_comando`). |
| P-12 | ¿El límite de la mezcla de transición (RF-7 b) se mide sobre la salida final (tras el límite)? | Sí, sobre el volcado. |

## Cambios

- 2026-11-29: primera versión (borrador) con 115 casos (F0 5, F1 41, F2 39, F3 20, F4 11 y 3 de aceptación de entrega); novedades del Orquestador del 2026-11-29 incorporadas (T-18 descartada, UAT-1 informativa, P-2).
- 2026-11-29: PF-01, E-22, alcance y RNF-6 ajustados a la decisión del usuario: solo se exige compilar esp32dev y los entornos de RNF-6 que estén activos.
- 2026-11-29: T-07, rojo TDD sin registrar (tarea bloqueada en este express). Pruebas escritas en `pruebas/funcionales/t07-entorno-native/` y `firmware/test/test_native_smoke/` (10 de 15 pruebas Python fallan por aserción; C++ sin compilar). Motivo: falta la revisión previa del programador (modo «revisar pruebas»), que `tools/tdd.py` exige.
- 2026-11-29: humo y regresión de F0 (`pio run -e esp32dev`, sin subir) sin verificar: tres intentos con PIO Core 6.1.19 fallan al escribir los archivos `.d` en `.pio/build/esp32dev/src/`. Causa probable, no comprobada: otro PIO (6.2.0) usando a la vez `.pio`. Repetir sin otras compilaciones en marcha.
- 2026-12-01: añadido PF-116 (F0, matriz de la CI; DT-16, T-74), 116 casos. El script localiza `pio` en `~/.platformio/penv` (el del PATH está roto). PF-04 sigue nombrando los tres documentos borrados en T-03 a propósito: es la comprobación de que no existen ni se citan.
- 2026-12-01: F0 apto (`informe-2026-12-01-112602.md`) tras cerrar DEF-1. Fuera del plan, comprobación del usuario: subió el firmware actual a la placa y el arranque y los efectos funcionan igual que antes.
- 2026-12-05: PF-13 y E-20 toman el catálogo de `availableEffects` (`GET /state`), porque `GET /effects` devuelve la persistencia. El esperado de PF-13 pasa de «no vacío» a «no todo ceros» (T-15); pendiente de aprobación del usuario.
- 2026-12-05: PF-08 pasa de «showCount no sube más que frameCount» a «Δ showCount = Δ frameCount (±2 de lectura) y nunca más de uno por ciclo» (T-15, criterio 3); pendiente de aprobación del usuario. PF-19 compara todos los píxeles muestreados y fuerza una escala < 1 según los LEDs configurados; PF-19 y PF-20 quedan `bloqueado` si no captan un instante intermedio.
- 2026-12-05: PF-20 pasa de 1000 a 1500 ms y muestrea la salida activa de más LEDs (a igualdad, la última), porque el wipe recorre las salidas una tras otra y con 4x50 la salida 0 terminaba antes de la primera muestra (`informe-2026-12-05-181907.md`). El esperado no cambia; la duración difiere de los 1000 ms de T-16 y UAT-7; pendiente de aprobación del usuario.
