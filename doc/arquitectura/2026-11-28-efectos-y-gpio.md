# Arquitectura: Efectos, driver LED y validación GPIO (tres entregas)

- **Análisis de origen:** `doc/analisis/2026-11-28-efectos-y-gpio.md` (aprobado, 2026-11-28; opción C del comité, `doc/comite/2026-11-28-efectos-y-gpio/acta.md`)
- **Documento de diseño:** `doc/diseno/firmware-duxman-led.md` (commit `b36faff`)
- **Estado:** aprobado
- **Fecha:** 2026-11-28

## Contexto y alcance

Firmware del controlador DUXMAN LED (ESP32 DevKit probado; C3 y S3 solo compilan). Este documento dice cómo se construyen las 17 propuestas del análisis (E1–E5, E7, E8, R1–R5, G1–G4, G6) repartidas en las tres entregas de la opción C:

| Entrega | Qué cambia en la arquitectura |
|---|---|
| 1 · Correcciones visibles | Librería de lógica pura sin Arduino y entorno `native`; `frameColors_` sin límite; un solo `show()` por ciclo, que lo hace el gestor y cuenta el driver; volcado por Serie; en el streaming, cierre de las carreras (b) y (c) y descarte del frame de otro tamaño (DA-5, adelantado por el usuario el 2026-11-28); la carrera (a), streaming sin el mutex de CoreState, queda como riesgo aceptado (usuario, 2026-11-29). |
| 2 · Validación del ESP32 | Tabla de pines como dato por placa; reglas por sección dentro de cada `validate()`; choques y presupuesto en un validador común llamado en cada punto de confirmación; arranque que degrada por salida; avisos y contadores. |
| 3 · Render interno | Buffer lógico persistente (el `frameColors_` actual) con el lienzo como vista; etapa de salida en el driver (mezcla de transición → geometría → tabla → detector → envío); el streaming escribe en el buffer lógico y sale por la tabla sin gamma (sin el mutex de CoreState: riesgo aceptado, DA-5 a); bandera de depuración; al final, G6. |

**Verificaciones que el análisis dejó a la arquitectura (resueltas leyendo `b36faff`):**

- **RI-19 — confirmado: el backend digital no lee `frameColors_`.** `frameColors_` es privado de `LedDriver` (`LedDriver.h:110`); sus únicos lectores son `outputPixelColor` (`LedDriver.cpp:210-229`), que solo llaman `EffectManager` (transiciones, `EffectManager.cpp:183`, `:233`, `:244`) y `EffectEngine::getPixel` (`EffectEngine.cpp:293`, sin usos en efectos). `LedDriverDigital::show` lee `outputLevel(i)` (`LedDriverDigital.cpp:36`), que sale de `outputLevels_`, un array aparte calculado desde el color limitado (`LedDriver.cpp:166-167`, `:185-186`). NeoPixelBus y FastLED recalculan el límite desde el color de entrada (`LedDriverNeoPixelBus.cpp:393`, `LedDriverFastLed.cpp:154`). **RF-7 y UAT-7 se quedan en la entrega 1** (DA-3).
- **RI-21 — confirmado: ni `EffectCanvas1D` ni `EffectEngine` compilan en `native` tal como están.** `EffectCanvas1D.h:9-11` incluye `<Arduino.h>` y `LedDriver.h`, que arrastra `core/Config.h` (usa `String` de Arduino en todas sus estructuras); `EffectEngine.h:10-14` incluye además `CoreState.h`, que incluye `freertos/FreeRTOS.h` y `semphr.h` (`CoreState.h:10-12`). `addPixel` usa `min<uint8_t>` de Arduino (`EffectCanvas1D.cpp:89-91`). Además, `[env]` de `platformio.ini:9-22` impone `platform = espressif32@6.9.0`, `framework = arduino` y `lib_deps` a todo entorno. Solución: DA-2 (lógica pura en librería local) y DA-12 (entorno `native` que no hereda la placa). Los efectos completos y el golden de RF-36 se comprueban en el DevKit (DA-11).
- **RI-22 — confirmado, y hay tres carreras, no una** (la tercera la encontró el Cuestionador, ronda 1, objeción 1). (a) `SyncService::renderExternalFrame` corre en `dux-render` (núcleo 1, `main.cpp:124-126`) sin el mutex de CoreState (`SyncService.cpp:163-225`), mientras `ProfileService::applyActiveConfig` corre en `dux-control` (núcleo 0) con ese mutex y hace `delete[]`/`new` de `frameColors_` (`LedDriver.cpp:124-130`, `:285-288`) y destruye y crea los buses NeoPixelBus (`LedDriverNeoPixelBus.cpp:302-321`): el streaming puede escribir en memoria liberada o en un bus destruido. (b) `SyncService::ensureFrameBuffers` (en `tick`, núcleo 0) libera y vuelve a reservar `frontBuffer_` y `stagingBuffer_` **sin** `frameMutex_` (`SyncService.cpp:302-343`, `:57`) mientras `renderExternalFrame` los lee con `frameMutex_` (`:168-222`). (c) `dux-render` llama a `shouldRenderExternal()` sin cerrojo (`main.cpp:124`, `SyncService.cpp:164`), que compara los `String` `mode`, `role` e `inputProtocol` de `syncConfig_` (`SyncService.cpp:633-653`, `:159-161`), mientras `dux-control` los reasigna en `SyncConfig::applyPatchJson` (`*this = candidate`) desde la API sin cerrojo: un `String` que crece se realoja mientras el render lo lee. Solución: DA-5; la carrera (a) no se cierra: el usuario la acepta como riesgo (2026-11-29, entrada «Escritura del streaming sin el mutex» de la memoria de decisiones, otra vez vigente). No hay inversión de cerrojos hoy: nadie pide el de CoreState con `frameMutex_` tomado (`commitStagingFrame`, `:851-870`).

**Fuera de este documento:** lo que el análisis deja fuera de alcance (G5, G7, E6, G1–G4 en C3 y S3, OTA, segmentos virtuales, lectura del sensor de temperatura, recuperación de `gpio` sin reflashear, gamma configurable). El reparto de tareas y su orden fino es del Faseador; este documento solo fija las dependencias entre entregas que la estructura impone.

## Atributos de calidad

| ID | Atributo | Prioridad | Qué significa aquí | Origen |
|---|---|---|---|---|
| AC-1 | Corrección | 1 | El byte que sale al bus es el de RN-3 (o RF-29 en streaming) byte a byte; ninguna configuración inválida se acepta en ESP32 por ninguna vía (API HTTP y Serie, `config/all`, perfiles, arranque); transiciones sin doble límite (RF-7). | Análisis RF-5, RF-7, RF-10, RF-15..RF-21, RF-29 |
| AC-2 | Estabilidad y memoria | 2 | Cero reservas dinámicas alcanzables desde `renderFrame`; `heapFreeBytes` ≥ 30000 B y mayor bloque ≥ mayor buffer + 8192 B con la configuración máxima; 50 reconfiguraciones sin bajar más de 2048 B; streaming con reconfiguración sin reinicio. | Análisis RF-1, RF-14, RF-20, RNF-3, RNF-5, RNF-8 |
| AC-3 | Simplicidad | 3 | El cambio más pequeño que resuelve entera cada propuesta: sin capas ni opciones no pedidas; un desarrollador nuevo sigue el camino del píxel de la entrega 3 en un solo archivo de driver. | Análisis «Objetivo» (criterio del usuario) |
| AC-4 | Compatibilidad | 4 | Formato de error sin cambios y solo campos añadidos en la API; perfiles y `/config.json` antiguos cargan con valores neutros; C3 y S3 validan como hoy; compilan los cinco entornos. | Análisis RS-4, RF-21, RF-26, RNF-6; diseño Z-10 |
| AC-5 | Rendimiento | 5 | En ESP32 DevKit con las escenas del baseline: `fps` ≥ 40, `frameTimeAvgUs` ≤ 8000 µs, `frameTimeMaxUs` ≤ 15000 µs; `renderStackWords` ≥ 128. | Análisis RNF-1, RNF-4 |
| AC-6 | Testabilidad | 6 | La lógica de RF-30 se prueba con `pio test -e native` sin placa; las escenas de RF-12 y RF-36 son reproducibles byte a byte con la bandera de RF-35. | Análisis RF-30, RF-35, RF-36; RS-7 |
| AC-7 | Reversibilidad por entrega | 7 | Cada entrega se libera, se acepta y se puede deshacer por su etiqueta sin arrastrar la siguiente; G6 se corta sin tocar lo anterior. | Análisis RS-9, RF-22..RF-26 |
| AC-8 | Observabilidad | 8 | Lo que el arranque restauró y lo que la API rechazó se ve por red; los `show()` por salida y el byte enviado se pueden medir. | Análisis RF-28, RF-32, RF-33, RF-34 |

## Restricciones

| ID | Restricción | Origen |
|---|---|---|
| RS-1 | PlatformIO con `espressif32@6.9.0`, framework Arduino (núcleo 2.0.17), particiones `huge_app.csv`. | `platformio.ini:9-14`; análisis RS-1 |
| RS-2 | Se prueba solo en ESP32 DevKit; C3 y S3 solo compilan. G1–G4 solo en `esp32dev` (`CONFIG_IDF_TARGET_ESP32`). | Análisis RS-2, SP-1 |
| RS-3 | Backend principal NeoPixelBus; FastLED (un solo pin fijado al compilar) y digital son alternativos y deben compilar. | `platformio.ini`; diseño D-4 |
| RS-4 | Dos tareas: `dux-control` (núcleo 0, 10 ms, pila 8192) y `dux-render` (núcleo 1, 16 ms, pila 4096 B); el mutex de CoreState es no recursivo, se retiene todo el frame y hace de mutex del driver. | `main.cpp:57-59`, `:195-211`; diseño D-1, Z-12 |
| RS-5 | Máximo 4 salidas (`kMaxLedOutputs`), canales RMT 0–3 (0–1 en C3). Watchdog de 5 s. | `Config.h:125`; `LedDriverNeoPixelBus.cpp:198-231`; `main.cpp:144` |
| RS-6 | API v1: errores HTTP 400 `{"ok":false,"error":"<código>"}` en texto plano; avisos en `warnings` aparte; sin recortes. | Análisis RS-4, SP-5 |
| RS-7 | Sin dependencias nuevas de producción. En pruebas, solo la plataforma `native` y Unity (autorizadas como requisito, RF-30); dar de alta los entornos lo autoriza el usuario en su tarea. | Análisis RS-7 |
| RS-8 | Tres entregas con UAT, versión SemVer (`tools/version.py`), CHANGELOG y etiqueta propias; la siguiente no empieza sin la anterior aceptada. | Análisis RS-9 |

## Plataformas y versiones

| Plataforma | Versión | Tipo de soporte | Fuente y fecha | Motivo |
|---|---|---|---|---|
| PlatformIO `espressif32` | 6.9.0 | impuesta por el proyecto | `platformio.ini:10`; GitHub `platformio/platform-espressif32` releases, consultado 2026-11-28 (la última es 8.0.0, con núcleo Arduino 3.3.12 e IDF 5.5.5) | Migrar cambia la línea mayor del núcleo Arduino (2.x → 3.x) y de ESP-IDF; queda fuera del análisis (RS-1). |
| Núcleo Arduino-ESP32 | 2.0.17 (ESP-IDF 4.4.7) | impuesta por el proyecto | Notas de la versión v6.9.0 de `platform-espressif32` en GitHub, consultado 2026-11-28 | Lo trae `espressif32@6.9.0`. |
| PlatformIO `native` (pruebas) | 1.2.1 | estable sin LTS | GitHub `platformio/platform-native` releases (marcada «Latest»), consultado 2026-11-28 | Entorno de host para RF-30, sin placa. |
| Unity (pruebas) | 2.7.0 | estable sin LTS | GitHub `ThrowTheSwitch/Unity` releases (marcada «Latest»), consultado 2026-11-28 | Marco de pruebas que PlatformIO integra con `test_framework = unity` (RF-30, PA-13). |
| ArduinoJson | ^7.0.4 | impuesta por el proyecto | `platformio.ini:16`, 2026-11-28 | Sin cambio. |
| NeoPixelBus | ^2.8.3 | impuesta por el proyecto | `platformio.ini:18`, 2026-11-28 | Sin cambio. |
| FastLED | ^3.9.13 | impuesta por el proyecto | `platformio.ini:17`, 2026-11-28 | Sin cambio. |
| Python (herramientas de `tools/`) | la del equipo (`python.exe`), sin fijar | impuesta por el proyecto | `CLAUDE.md` («Datos de este proyecto»), 2026-11-28 | El comparador de RF-36 usa la biblioteca estándar y `pyserial`, que `tools/arnes_pruebas.py` ya usa de forma opcional. |

## Alternativas

| ID | Alternativa | A favor | En contra | Veredicto |
|---|---|---|---|---|
| ALT-1 | Mantener lo que hay y corregir cada propuesta dentro de su archivo (gamma y brillo en cada efecto, lienzo local, `show()` en cada efecto, validación repartida) | Menos archivos tocados por propuesta; no hay pieza nueva. | No cumple RF-1, RF-10, RF-13 ni RF-14: la gamma y el brillo quedarían en 22 sitios, el detector de R4 no tiene dónde vivir y el lienzo local reserva en cada frame. | descartada: no cumple AC-1 ni AC-2 |
| ALT-2 | Cambios mínimos en los componentes existentes: librería de lógica pura sin Arduino, etapa de salida dentro de `LedDriver` (dueño del buffer lógico), validación por sección en cada `validate()` y validador común de choques y presupuesto | Un solo camino del píxel en el driver, que ya es el punto común de efectos y streaming; ninguna capa nueva; la lógica pura se prueba en `native`; cada entrega toca solo lo suyo. | `LedDriver` crece (buffer, tablas, detector, picos); el validador común hay que llamarlo en cada punto de confirmación. | elegida |
| ALT-3 | Subsistema de render nuevo entre efectos y driver (`FrameBuffer`, `OutputStage`, `RenderPipeline`) con el driver reducido a backend | Responsabilidades más repartidas. | Tres clases nuevas y migración de 22 efectos y del streaming de una vez; nadie pide extensibilidad; no se puede entregar por partes sin dos caminos a la vez. | descartada: AC-3 y AC-7 |
| ALT-4 | Compilar efectos y driver completos en `native` con imitaciones de `Arduino.h`, `String` y FreeRTOS | Permitiría el golden de RF-36 y Stellar Twinkle en el host. | Imitar `String`, `millis`, semáforos y las clases de Config es mantener un segundo Arduino; diverge del real sin avisar. | descartada: AC-3 (y AC-1: probaría el doble, no el firmware) |

## Decisiones

| ID | Decisión | Justifican | Alternativa descartada | Consecuencias | Reversibilidad |
|---|---|---|---|---|---|
| DA-1 | Se mantiene la arquitectura vigente (dos tareas, mutex de CoreState como mutex del driver, formato de la API, patrón candidato → parche → `validate()`) y se cambia solo dentro de los componentes existentes más una librería pura (ALT-2). | AC-3, AC-4, AC-7 | ALT-3 (subsistema de render nuevo) | Cada entrega se fasea por componente y se deshace por su etiqueta. `LedDriver` concentra el camino del píxel. | fácil |
| DA-2 | La lógica sin hardware vive en una librería local sin Arduino ni FreeRTOS, `firmware/lib/dux_logic/` (`lib_dir = firmware/lib`), que compilan las placas y `native`: operaciones de píxel y ganancia (C-1), matemática de salida (C-2) y reglas de pines (C-3). Solo incluye `<stdint.h>`, `<stddef.h>`, `<string.h>` y `<math.h>`. Las clases existentes la llaman; primero se extrae el comportamiento actual sin cambiarlo (caracterización) y después se corrige. | AC-6, AC-3, AC-1 | ALT-4 (imitaciones de Arduino); `test_build_src = yes` con filtro de fuentes (la documentación de PlatformIO lo marca «NOT RECOMMENDED» y recomienda `lib_dir`) | RF-30 corre sin placa desde la entrega 1. Los efectos completos, Stellar Twinkle a B = 50 y el golden de RF-36 se comprueban en el DevKit con el volcado (lo permite RF-30 si RI-21 sale negativo). | fácil |
| DA-3 | Desde la entrega 1, `LedDriver::setPixelColor` y `setOutputColor` guardan en `frameColors_` el color **sin** límite; `outputLevels_` sigue con el límite (lo usa el digital); los backends siguen limitando al escribir el bus. Las transiciones leen y mezclan frames sin limitar y el límite se aplica una vez, al escribir la mezcla. | AC-1, AC-3 | Copia aparte sin limitar en `EffectManager` (4 B por LED más) | RF-7 se cumple sin esperar al buffer lógico de la entrega 3 (RI-19 resuelto). `EffectEngine::getPixel` pasa a devolver el color sin límite (sin usos hoy). | fácil |
| DA-4 | Un solo `show()` por ciclo de render: lo llama `EffectManager` al final del frame (después de la transición) y los efectos dejan de llamarlo. `LedDriver::show()` deja de ser virtual: recorre las salidas activas, llama a la virtual `bool showOutput(i)` del backend y suma `showCount[i]` solo si devuelve `true` (envío real; un bus no creado o una salida que FastLED no controla devuelven `false`). El streaming hace su propio `show()` (otro camino del mismo ciclo, nunca los dos). | AC-1, AC-8, AC-3 | `show()` diferido con bandera de «frame abierto» que convierte el `show()` de los efectos en una petición (comportamiento implícito); contar en cada backend (tres contadores) | Se tocan los 22 efectos en la entrega 1 (una línea cada uno, todos terminan hoy en `show()` en todos sus caminos); en la entrega 3 ya están limpios para quitar el brillo. El contador por salida y R4 por salida (entrega 3) usan el mismo `showOutput`. | fácil |
| DA-5 | Carreras de RI-22: (a) **no se cierra** (decisión del usuario, 2026-11-29, que sustituye a la del 2026-11-28): `renderExternalFrame` sigue escribiendo en el driver **sin** el mutex de CoreState, como hoy; la carrera con la reconfiguración queda como riesgo aceptado (Z-11, RG-3) y solo se documenta. Si en el futuro algo toma los dos cerrojos, el orden es **CoreState → `frameMutex_`**; (b) `ensureFrameBuffers` toma `frameMutex_` con espera acotada para liberar y reservar `frontBuffer_` y `stagingBuffer_` y, si no lo obtiene, no toca nada y reintenta en el siguiente `tick`; (c) `SyncService::tick` (en `dux-control`) calcula cada 10 ms un `std::atomic<bool>` con lo que hoy devuelve `shouldRenderExternal()`, y `dux-render` (`main.cpp:124`, `SyncService.cpp:164`) solo lee ese booleano: ninguna función llamada desde el render lee `syncConfig_`. (b) y (c) no usan el mutex de CoreState y son carreras distintas de la (a): (b) libera buffers que el render está leyendo y (c) lee un `String` mientras se realoja, y ninguna depende de que coincidan streaming y reconfiguración de `gpio` (PQ-3). (d) **Un frame de otro tamaño tras la reconfiguración se descarta** (decisión del usuario, 2026-11-29, PA-2 del documento de tareas; manda RF-1). **Se mantiene, con `frameMutex_` tomado y sin el mutex de CoreState**, porque cubre una ventana que (a) nunca cubrió: la reconfiguración ya terminó, pero los buffers del streaming siguen con el tamaño anterior hasta el siguiente `tick`, y el frame dimensionado para la configuración anterior se escribiría sobre la nueva. Con `frameMutex_` tomado, `renderExternalFrame` compara el tamaño para el que están dimensionados los buffers del streaming (`frameBufferSize_`, el de la configuración con la que se recibió el frame) con el que pide la configuración vigente del driver (3 B por píxel lógico de las salidas activas). Si no coinciden, el frame no se escribe ni se envía (ni `show()` ni `showCount`): la tira conserva el último frame hasta que `ensureFrameBuffers` redimensiona en el siguiente `tick` y llega uno nuevo. Fuera de ese caso no cambia nada: un frame recibido más corto o más largo que su buffer se sigue rellenando con 0 o recortando como hoy. Sin el mutex de CoreState, la lectura del tamaño vigente del driver no está protegida: el descarte no cubre el frame que coincide con la propia reconfiguración (ese cae en el riesgo aceptado de (a)). | AC-2, AC-1, AC-3 | Para (a): tomar el mutex de CoreState en el streaming (la decisión del 2026-11-28, descartada por el usuario el 2026-11-29: en su uso real no coinciden streaming y reconfiguración) y mutex propio del driver más contador de generación (tecnologo:P-1: segundo cerrojo con el mismo efecto y un orden más que vigilar); para (c), tomar el mutex de CoreState en los cuatro puntos que parchean `sync` (más puntos que vigilar); para (d), quitarlo con (a) (dejaría escribir un frame de otra configuración en la ventana hasta el siguiente `tick`, que no depende del mutex) | Cierra el uso de memoria liberada de las carreras (b) y (c); la (a) sigue abierta: una reconfiguración de `gpio` o un perfil aplicado durante el streaming puede dar un resultado incorrecto o, en el peor caso, escribir en memoria liberada (RG-3). Cambiar de modo `sync` tarda hasta 10 ms más en notarse en el render. **(b), (c) y (d) van en la entrega 1** (PQ-1; T-19 lleva (b) y (d), T-20 lleva (c)). El criterio de RF-1 con 30 s de DDP y reconfiguración (UAT-1, entrega 3) ya no lo garantiza la arquitectura: es una limitación conocida y no bloqueante (PQ-4, usuario, 2026-11-29). | fácil |
| DA-6 | Validación de pines: la tabla de cada placa es un dato `constexpr` en C-3 (ESP32 con RN-9; C3 y S3 con la regla de hoy, −1..48, 34/35/36/39 rechazados, sin avisos ni choques) y la lógica es común. Las reglas de una sola sección van en el propio modelo, así que valen por todas las vías: las que el parseo destruiría hoy (más de 4 salidas, recortadas en `Config.cpp:693`; valor fuera del rango del tipo, descartado en `:184-189`) se detectan en el parseo (`GpioConfig::parsePatchJson` y el de micrófono, solo con `CONFIG_IDF_TARGET_ESP32`; en C3 y S3, recortar e ignorar como hoy); las demás (rango de la tabla, flash, inexistentes, solo entrada, G6) en `validate()`. Los choques entre secciones (RN-10) y el presupuesto (RN-11) los comprueba un validador común (C-5) en cada punto de confirmación listado en «Interfaces y contratos», siempre **sobre candidatos y antes de asignar** (copia → parche → C-5 con la otra sección viva → asignar solo si pasa, el patrón de `config/all`). En el arranque, C-5 se llama una sola vez en `setup()` (después de `storageService.begin()` y `applyStartupProfile()`, antes de `ledDriver.configure()`), lo que cubre carga, migración de archivos antiguos y perfil de arranque. Los avisos (G2) se calculan sobre la configuración resultante, no sobre el cambio. | AC-1, AC-4, AC-3 | Un servicio único por el que pasen todas las mutaciones de configuración (refactor de seis rutas de `ApiService`, perfiles y arranque); meter C-5 en `ProfileService::applyActiveConfig` (corre con la configuración ya asignada y `PATCH /config/microphone` no pasa por ella) | Añadir una placa es añadir su tabla. El riesgo es olvidar un punto de confirmación (RG-1); se cubre con una prueba de API por punto y un `Grep` de las asignaciones de `gpioConfig_` y `microphoneConfig_` al cerrar la entrega 2. Un pin de arranque avisa en cada respuesta mientras siga configurado. | fácil |
| DA-7 | Presupuesto de LEDs: tope fijo T en LEDs por placa, constante en la tabla de C-3, medido en el DevKit (RN-11) con el caso más caro que acepta la API: todas las salidas RGBW (4 B de bus por LED frente a 3 en RGB), los LEDs repartidos en 4 salidas, tras una transición y con el efecto de menor `heapMinFreeBytes`; esa condición se escribe junto a T. El pico por salida pasa de `LedDriverNeoPixelBus::peakLedCounts_` a la base `LedDriver` (se actualiza en `configure`), que lo expone al validador: total = Σ max(`ledCount_i`, pico_i) de las salidas con pin ≥ 0. | AC-2, AC-1 | Comprobar el heap libre en el momento de aplicar (depende de la fragmentación y del momento; no es repetible) | La entrega 2 fija T contando ya los buffers de la entrega 3; como DA-9 reutiliza `frameColors_`, la entrega 3 no añade coste por LED. Un reinicio pone los picos a cero. | fácil |
| DA-8 | Arranque (RF-31): `GpioConfig::applyPatchJson` se parte en `parsePatchJson` (rellena sin validar; `applyPatchJson` la usa por dentro y la API no cambia) y `validate()`, cuyo bucle por salida se extrae a `validateOutput(i)`. `parsePatchJson` lee siempre todas las salidas (hasta `kMaxLedOutputs`), devuelve el primer código de parseo y marca en una máscara de 8 bits las salidas que traían un valor fuera del rango del tipo (ese valor no se puede guardar: 200 no cabe en `int8_t`). En la API se rechaza con ese código (DA-6). Al arrancar, `StorageService` parsea `gpio` y trata como inválida toda salida marcada o cuyo `validateOutput(i)` falle (incluido el pin repetido de mayor índice): primero la pone a `pin` −1; si sigue fallando (por ejemplo, `ledType` inválido), la sustituye entera por la salida de `GpioConfig::defaults()` con `pin` −1 e `id = i`; en ambos casos, aviso `output_disabled_<i>`. Una salida marcada nunca se queda con un pin que el usuario no configuró. Un error no atribuible a una salida (más de 4 salidas, sección `power` inválida) deja `gpio` por defecto como hoy (RF-31, UAT-31). El presupuesto solo avisa. Los choques entre secciones al arrancar desactivan la función que cede (micrófono `enabled = false`; sensor `thermalThrottlingEnabled = false`), conservan sus pines y avisan. Los avisos van a un registro fijo de 8 códigos (C-14) escrito solo en `setup()`. | AC-4, AC-8, AC-1 | Leer el índice de la salida del sufijo del código de error (`…_output_<i>`): depende del texto | Una salida inválida ya no apaga las demás. El registro no usa memoria dinámica ni cerrojo (solo se escribe antes de crear las tareas). | fácil |
| DA-9 | Entrega 3 — etapa de salida en `LedDriver`: (1) `frameColors_` es el buffer lógico persistente, con capacidad Σ max(`ledCount`, pico), reservado con `new (std::nothrow)` al configurar, a cero tras reconfigurar; (2) `EffectCanvas1D` es una vista (puntero y tamaño) sobre la parte de una salida, sin memoria propia; (3) los efectos y el streaming solo escriben en el buffer lógico; (4) `show(fuente, brillo, mezcla)` hace por salida: mezcla de transición en espacio lógico → geometría G6 → tabla de salida de 256 B por salida (gamma solo si la fuente es «efectos», brillo B·K, límite de potencia) → bytes al backend → detector de 32 bits → `showOutput(i)` si cambió o pasaron 1000 ms. El brillo lo pasa quien llama; el driver no lee CoreState. | AC-1, AC-2, AC-3, AC-5 | Gamma en `show()` sin mover el brillo (conservador:P-3, descartada por el usuario); ALT-3; mezclar la transición escribiendo en el buffer lógico (destruiría la estela persistente de RF-2) | Un solo sitio aplica gamma, brillo y límite (RF-10, RN-3); el streaming usa la misma tabla sin gamma (RF-29); R4 y G6 caen en el mismo bucle. Cambiar de streaming a efectos vacía el buffer lógico (RF-2: el buffer parte a cero). | costosa |
| DA-10 | Memoria de render (RF-14): ninguna reserva en el frame. `blur` se hace en sitio con el valor anterior guardado en una variable (sin temporal); el frame de transición sigue la misma regla de capacidad que el buffer lógico; toda reserva de configuración propia usa `new (std::nothrow)`; `configure` y `begin` devuelven `bool` (`begin` da `false` si alguna salida activa no tiene bus, hoy se salta en silencio en `LedDriverNeoPixelBus.cpp:315-317`). Los picos por salida y la capacidad del buffer lógico solo se confirman cuando `configure` y `begin` terminan bien (se guardan antes y se restauran si falla). En cada punto de confirmación el orden es: asignar → aplicar al driver → solo si va bien, `requestSaveConfig` y `syncDefaultProfileFromActiveConfig` (hoy van antes de aplicar, `ApiService.cpp:1402-1412`). Si falla, se restauran la copia de la configuración y los picos, se vuelve a aplicar, la API responde `insufficient_memory` y queda traza por Serie; ni el archivo ni el perfil por defecto guardan la configuración que falló. Las comprobaciones de `nullptr` tras `new` normal se quitan. | AC-2, AC-1 | Reservar al configurar un temporal de `blur` del tamaño máximo (4 B por LED más, sin necesidad); comprobar el mayor bloque libre antes de destruir los buses con una estimación del tamaño interno del bus de NeoPixelBus (acopla el driver al interior de la librería; T ya garantiza que la configuración nueva cabe en el ESP32) | `nothrow` devuelve `nullptr` por norma de C++ con o sin excepciones en el núcleo (RI-12 no cambia la decisión). Crecer por encima del pico reserva el bloque nuevo antes de liberar el viejo: lo cubre el margen de `heapLargestBlockBytes`. La vuelta a la configuración anterior es de mejor esfuerzo: en ESP32 la cubre T; en C3 y S3 (sin presupuesto) puede no lograrse y queda la traza. | fácil |
| DA-11 | Diagnóstico: el volcado de RF-28 lee el buffer del backend (lo que se envía), no lo recalcula; es una orden solo por Serie con la gramática existente. Reserva un temporal en `dux-control` (`new (std::nothrow)`, como mucho 300 × 4 B) **antes** de tomar el mutex (si devuelve `nullptr`, responde `insufficient_memory` sin tomarlo), copia los bytes con el mutex tomado, lo suelta e imprime fuera, para no parar el render mientras se escribe por Serie (unos 0,35 s a 115200 baudios) y tener un frame coherente. La bandera de RF-35 vive en `core/DebugScene.*`, solo con `DUX_DEBUG`, y la leen el reloj de efectos, los dos efectos con azar y el gestor (que fija `audioLevel` al empezar el frame, con el mutex tomado). El golden de RF-36 se captura y compara en el DevKit con un script de `tools/` que usa el volcado; la referencia se guarda en `firmware/test/golden/`. | AC-6, AC-8, AC-3 | Volcado por HTTP (la orden por Serie es la del análisis); golden en `native` (imposible sin ALT-4) | El firmware normal no lleva la bandera. El golden necesita placa y el puerto serie; las medidas de rendimiento se hacen con la compilación normal (SP-21). | fácil |
| DA-12 | Entorno `native` de pruebas: `platform = native`, `test_framework = unity`, sin heredar de `[env]` el framework Arduino, la plataforma de la placa ni `lib_deps`; compila `firmware/lib/dux_logic/` y `firmware/test/` con el mismo `-std` que la placa (leído de `pio run -e esp32dev -v` y fijado con `build_unflags`/`build_flags`). Cómo se evita la herencia lo decide el programador con tres condiciones: `pio test -e native` corre; la configuración resuelta de los **nueve** entornos de placa (los cinco de RNF-6, `esp32c3supermini_neopixelbus` y los tres `upload_*`) sale idéntica antes y después (`pio project config --json-output`, diff vacío adjunto a la tarea); y `native` no tiene `framework` ni `lib_deps` de la placa. | AC-6, AC-4 | Partir hoy `[env]` en una sección con nombre y `extends` en cada placa sin saber si hace falta (más cambio en `platformio.ini`) | Si la sobrescritura en el propio entorno no basta, se mueve `[env]` a `[esp32_common]` con `extends`, sin cambiar ninguna opción efectiva de las placas. | fácil |

## Componentes

| ID | Componente | Responsabilidad | Depende de | Ubicación | Entregas |
|---|---|---|---|---|---|
| C-1 | Operaciones de píxel | Funciones puras sobre `uint32_t` 0x00RRGGBB y arrays: suma saturada, atenuación, `blur` de 3 puntos en sitio, mezcla, pasos de estela por tiempo, curva de ganancia reactiva y escala con tope; byte alto a 0. | — | `firmware/lib/dux_logic/src/PixelOps.*` | 1, 3 |
| C-2 | Matemática de salida | Funciones puras: tabla gamma 2,2, construcción de la tabla de salida de una salida (con o sin gamma, B, K, escala de potencia), correspondencia física → lógica de G6 y detector de 32 bits. | — | `firmware/lib/dux_logic/src/OutputMath.*` | 3 |
| C-3 | Reglas de pines | Tablas de pines por placa como dato y reglas comunes sobre estructuras planas: validez de un pin, avisos de arranque, choques, límite de salidas y presupuesto; devuelve código y avisos. | — | `firmware/lib/dux_logic/src/PinRules.*` | 2 |
| C-4 | Modelos de configuración | `GpioConfig` y `MicrophoneConfig`: parseo (`parsePatchJson`, que en ESP32 rechaza más de 4 salidas y valores fuera del rango del tipo y marca las salidas afectadas) separado de la validación por sección con C-3 (`validate`, `validateOutput(i)`), y campos de G6. | C-3 | `firmware/src/core/Config.*` | 2, 3 |
| C-5 | Validador de hardware | Convierte `GpioConfig`, `MicrophoneConfig` y los picos del driver en la vista de C-3 y comprueba choques y presupuesto; un único punto llamado por cada vía de confirmación. | C-3, C-4 | `firmware/src/core/HardwareValidation.*` | 2 |
| C-6 | Driver LED base | Dueño del buffer lógico (`frameColors_`, sin límite), de los picos por salida, del `show()` único con `showCount` y, desde la entrega 3, de la etapa de salida de DA-9. | C-2, C-4 | `firmware/src/drivers/LedDriver.*` | 1, 2, 3 |
| C-7 | Backends LED | Escriben bytes en su bus, envían una salida (`showOutput`) y leen el bus para el volcado; desde la entrega 3 reciben bytes ya procesados. | C-6 | `firmware/src/drivers/LedDriver{NeoPixelBus,FastLed,Digital}.*` | 1, 3 |
| C-8 | Lienzo 1D | Operaciones de lienzo con C-1; desde la entrega 3, vista sin memoria propia sobre el buffer lógico de una salida. | C-1, C-6 | `firmware/src/effects/EffectCanvas1D.*` | 1, 3 |
| C-9 | Base de efectos | Ganancia reactiva y escala con tope (vía C-1), reloj de efectos (congelable con C-15) y primitivas sobre el driver sin reservas. | C-1, C-6, C-15 | `firmware/src/effects/EffectEngine.*` | 1, 3 |
| C-10 | Efectos | Pintan su frame en el buffer lógico; no llaman a `show()` (entrega 1) ni leen el brillo (entrega 3); estelas, Audio Spectrum, R2 y R3. | C-8, C-9, C-15 | `firmware/src/effects/{visual-only,audio-reactive}/*` | 1, 3 |
| C-11 | Gestor de efectos | Ciclo de un frame con el mutex: cambio de efecto, captura del frame saliente sin límite, mezcla de transición y el único `show()`; fija `audioLevel` con la bandera. | C-6, C-10, C-15 | `firmware/src/effects/EffectManager.*` | 1, 3 |
| C-12 | Render externo | Escribe el frame DDP/E1.31 en el driver sin el mutex de CoreState (riesgo aceptado, DA-5 a) y `show()` sin gamma; protege sus buffers con `frameMutex_` también al redimensionarlos; descarta el frame si sus buffers no tienen el tamaño de la configuración vigente (DA-5 d, con `frameMutex_` tomado); publica al render un booleano atómico de «render externo» calculado en `tick`. | C-4, C-6 | `firmware/src/services/SyncService.*` | 1, 3 |
| C-13 | Arranque y perfiles | Carga con degradación por salida, cesión en choques, perfil Gledopto solo en ESP32 y registro de avisos de arranque; aplica la configuración al driver con rollback. | C-4, C-5, C-6, C-14 | `firmware/src/services/{StorageService,ProfileService}.*` | 2, 3 |
| C-14 | Registro de avisos de arranque | Lista fija de hasta 8 códigos, escrita solo en `setup()` y leída por la API. | — | `firmware/src/core/BootReport.*` | 2 |
| C-15 | Escena de depuración | Bandera de RF-35 (reloj congelado, semilla, `audioLevel`), solo con `DUX_DEBUG`, en RAM. | — | `firmware/src/core/DebugScene.*` | 3 |
| C-16 | Métricas de render | Añade `heapLargestBlockBytes` a las métricas existentes. | — | `firmware/src/services/RenderMetricsService.*` | 2 |
| C-17 | API HTTP y Serie | Llama a C-5 en cada punto de confirmación, añade `warnings`, `bootWarnings`, `showCount`, `heapLargestBlockBytes`, `configRejectedCount`, los códigos nuevos del OpenAPI, la orden de volcado y la de la bandera, y los campos de G6. | C-4, C-5, C-6, C-12, C-13, C-14, C-15, C-16 | `firmware/src/api/ApiService.*` | 1, 2, 3 |
| C-18 | Pruebas `native` | Pruebas Unity de C-1, C-2 y C-3 (incluido el barrido de RF-2 y la tabla de referencia de G6). | C-1, C-2, C-3 | `firmware/test/`, entorno `native` de `platformio.ini` | 1, 2, 3 |
| C-19 | Comparador de referencia en placa | Script que captura y compara el golden de los 13 efectos visuales con el volcado por Serie en compilación `DUX_DEBUG`. | C-17 | `tools/` (script nuevo), `firmware/test/golden/` | 3 |

## Interfaces y contratos

**API HTTP y Serie (externo; solo se añaden campos).**

- Errores: sin cambio de forma (RS-6). Códigos nuevos (RN-13): `pin_reserved_output_<i>`, `pin_conflict_<a>_<b>`, `led_budget_exceeded`, `insufficient_memory`, `invalid_reverse_output_<i>`, `invalid_offset_output_<i>`, `invalid_brightness_output_<i>`, `invalid_mirror_output_<i>`; se reutilizan `invalid_pin_output_<i>`, `pin_input_only_output_<i>` y `too_many_outputs`. En `config/all` y en perfiles llevan el prefijo de sección como hoy, **salvo `pin_conflict_…`, que va sin prefijo** (RF-18). Todos en el enum de `errorResponse` del OpenAPI (RF-21).
- **Nombres de `<a>` y `<b>` en `pin_conflict_<a>_<b>`** (lo fija esta arquitectura; el análisis no los nombra): `output_<i>`, `mic_bclk`, `mic_ws`, `mic_din`, `temp_sensor`; primero la salida LED, después el micrófono y después el sensor; entre dos salidas, el índice menor primero. Ejemplo: `pin_conflict_output_0_mic_ws`.
- `warnings`: array de códigos (`boot_pin_output_<i>`), **siempre presente** (vacío si no hay) en las respuestas de éxito de `PATCH /config/gpio`, `PATCH /config/microphone`, `POST /config/all` y aplicar perfil, por HTTP y por Serie. Describe la configuración resultante.
- `GET /api/v1/state`: añade `bootWarnings` (array de hasta 8 códigos, siempre presente).
- `GET /api/v1/metrics`: añade `showCount` (array por índice de salida, `uint32`; `POST /metrics/reset` lo pone a cero como al resto de métricas de render), `heapLargestBlockBytes` (entero) y `configRejectedCount` (entero; cuenta las respuestas 400 de las vías de configuración desde el arranque; `POST /metrics/reset` no lo toca).
- Orden por Serie (solo Serie, no se registra en HTTP; entrega 1): `GET /api/v1/debug/pixels {"output":<i>,"count":<n>}` con `n` de 1 a 300 → `{"ok":true,"output":<i>,"pixels":[[r,g,b],…]}` (y `w` en RGBW) en orden lógico de color, tal como están en el bus. Fuera de rango: `invalid_parameter`.
- Orden por Serie con `DUX_DEBUG` (entrega 3): `POST /api/v1/debug/scene {"freeze":true,"timeMs":<t>,"seed":<s>,"audioLevel":<0..255>}` y `{"freeze":false}`. En la compilación normal la orden no existe (respuesta de orden desconocida, como hoy).
- `gpio.outputs[i]` (entrega 3, al final): `reverse` (bool), `offset` (0..`ledCount`−1), `brightness` (0..255), `mirror` (bool). Ausentes → `false`, 0, 255, `false` (RF-26). Se documentan en `Configuration-Schema.md` y `API-v1.md` (análisis RS-6).

**Puntos de confirmación de hardware (donde C-5 se llama siempre, sobre candidatos y antes de asignar).** `PATCH /config/gpio` y `PATCH /config/microphone` por HTTP y por Serie (`ApiService.cpp:1396`, `:1357`, `:628`, `:589`; hoy parchean la configuración viva y pasan a copia → parche → C-5 → asignar), `POST /config/all` por HTTP y por Serie (`:2133-2245`, `:786-850`; ya usan candidatos), guardar y aplicar perfil (`ProfileService::applyProfileById`, `applyProfileFromJson`, guardado de perfil) e importación. **Arranque:** una sola llamada en `setup()` después de `storageService.begin()` (carga y `migrateFromLegacyFiles`) y de `applyStartupProfile()`, antes de `ledDriver.configure()` (`main.cpp:141-153`); ahí C-5 no rechaza: informa y C-13 degrada o cede (DA-8). Un punto nuevo de mutación de `gpio` o `microphone` tiene que llamar a C-5; se deja escrito en el comentario de C-5.

**Interfaz interna del driver (C-6 con C-7, C-10, C-11, C-12).**

- Entrega 1: `setPixelColor`/`setOutputColor` guardan el color sin límite en el buffer lógico y, en los backends, siguen escribiendo el bus con el límite; `show()` no virtual → `bool showOutput(i)` virtual por salida activa y `showCount[i]++` solo si devolvió `true`; `readBusPixel(i, p)` virtual para el volcado.
- Entrega 2: `outputPeakLedCount(i)`; `configure` y `begin` devuelven `bool` (DA-10).
- Entrega 3: `setPixelColor`/`setOutputColor` escriben solo el buffer lógico; `pixelSpan(i)` da al lienzo la vista de la salida; `show(fuente, brillo, mezcla)` con `fuente` ∈ {efectos, externo} y `mezcla` opcional (frame anterior, `t256`, estilo); el backend recibe bytes procesados con `writeBusPixel(i, p, color)` / `writeBusLevel(i, nivel)` y los envía con `showOutput(i)`.

**Librería pura (C-1, C-2, C-3).** Funciones libres sobre tipos de `<stdint.h>`; sin `String`, sin `millis`, sin memoria dinámica. Su comportamiento es el de RN-1, RN-2, RN-3, RN-4, RN-7, RN-9..RN-12 y RN-15; las pruebas de C-18 son su contrato.

**Pines (hardware).** Tabla de ESP32 de RN-9 (rango 0–39; flash 6–11; inexistentes 20, 24, 28–31; solo entrada 34–39; arranque 0, 2, 12, 15; `-1` desactivada). C3 y S3: la validación de hoy. No cambia ningún pin por defecto (el 5 de `esp32dev` se mantiene, RI-4).

## Datos

| Dato | Dueño | Tamaño | Ciclo de vida |
|---|---|---|---|
| Buffer lógico (`frameColors_`), 0x00RRGGBB, byte alto 0 | C-6 | 4 B por píxel lógico, capacidad Σ max(`ledCount`, pico) | Se reserva en `configure` solo si se supera la capacidad; a cero tras reconfigurar, al activar un efecto con estela y al pasar de streaming a efectos. Desde la entrega 1 sin límite de potencia. |
| Frame de transición | C-11 | 4 B por píxel lógico, misma regla de capacidad (entrega 3) | Se llena al cambiar de efecto con el buffer lógico del efecto saliente. |
| Tabla de salida por salida | C-6 | 256 B × 4 salidas | Se recalcula cuando cambian B, K, la escala de potencia o la fuente; nunca dentro del bucle de píxeles. |
| Detector R4 por salida | C-6 | 4 B de firma + 4 B de instante del último envío | Se invalida tras `begin()` o reconfiguración (se envía siempre). |
| Picos por salida | C-6 | 2 B × 4 | Solo suben; un reinicio los pone a cero. |
| Buffers del streaming | C-12 | 3 B por píxel × 2 (`front`, `staging`) | Como hoy (cuentan en T). Si RNF-8 falla en la entrega 2, se les aplica también la regla de capacidad (RG-4). |
| Avisos de arranque | C-14 | 8 códigos de hasta 47 caracteres, estáticos | Se escriben en `setup()`; no se persisten. |
| `configRejectedCount` | C-17 | `uint32` | Desde el arranque; solo se escribe en `dux-control`. |
| Bandera de depuración | C-15 | unos pocos bytes | Solo con `DUX_DEBUG`; en RAM; se borra al reiniciar. |
| Tablas de pines y T | C-3 | `constexpr` en flash | Se cambian al compilar. |
| Opciones de G6 | C-4 | 4 campos por salida | En `/config.json` y perfiles; ausentes → neutros; sin migración. |

Persistencia: no cambia ningún archivo ni su esquema salvo las cuatro claves opcionales de G6. No hay migración de datos: una configuración guardada que ya no valide en ESP32 se degrada al arrancar (DA-8). No aplica el Experto en bases de datos (no hay almacén nuevo).

En la pila de `dux-render` (4096 B) no se ponen arrays proporcionales al número de LEDs.

## Errores, concurrencia y seguridad

**Errores.** Validación en el borde (API, Serie, perfiles, importación, arranque) con códigos estables (RN-13) y sin cambios parciales; el arranque nunca rechaza: degrada, cede o restaura con aviso por Serie y en `bootWarnings`. Un fallo de reserva al configurar responde `insufficient_memory` y restaura la configuración anterior (DA-10). Cada 400 de configuración incrementa `configRejectedCount`. Dentro del frame no hay caminos de error: no hay reservas y los índices se acotan con la configuración vigente; un frame de streaming con buffers de otro tamaño que la configuración vigente se descarta en silencio (DA-5 d), porque la situación se corrige sola en el siguiente `tick`.

**Concurrencia.**

| Qué | Quién escribe | Quién lee | Protección |
|---|---|---|---|
| Driver (buffer lógico, buses, tablas, detector, picos, `showCount`) | `dux-render` (frame), `dux-control` (reconfigurar, volcado) | ambos | Mutex de CoreState (D-1). El render de efectos lo retiene todo el frame; el streaming no lo toma (riesgo aceptado por el usuario, DA-5 a, Z-11, RG-3). `/metrics` lee `showCount` con el mutex. |
| Buffers del streaming | `dux-control` (`tick`, recepción y redimensionado) | `dux-render` | `frameMutex_`, también en `ensureFrameBuffers` (DA-5). |
| Configuración `sync` (`String`) | `dux-control` (API) | solo `dux-control` | Ninguna: el render solo lee el `std::atomic<bool>` que publica `tick` (DA-5 c). |
| Orden de cerrojos | — | — | Siempre CoreState → `frameMutex_`. Prohibido pedir el de CoreState con `frameMutex_` tomado; se deja escrito en `SyncService`. |
| `audioLevel` fijado por la bandera | `dux-render` al empezar el frame | efectos | Con el mutex de CoreState ya tomado por el frame. |
| Bandera de depuración | `dux-control` (orden por Serie) | `dux-render` | Mutex de CoreState. |
| Avisos de arranque | `setup()` antes de crear las tareas | `dux-control` | Ninguna: inmutables después de crear las tareas. |
| `configRejectedCount` | `dux-control` | `dux-control` | Ninguna: una sola tarea. |

Ningún efecto ni la etapa de salida llaman a métodos de CoreState que bloqueen (Z-12): el brillo llega como parámetro.

**Seguridad.** No aplica la seguridad de aplicación (firmware, análisis «Nivel de seguridad: no aplica»). Se valida en cada borde: valores fuera del rango del tipo rechazados en ESP32, frames DDP/E1.31 acotados por su longitud, órdenes de depuración solo por Serie y la de la bandera solo en `DUX_DEBUG`.

## Trazabilidad

| Requisito | Componentes |
|---|---|
| RF-1 | C-6, C-8, C-10, C-12 |
| RF-2 | C-1, C-8, C-10, C-18 |
| RF-3 | C-1, C-8, C-18 |
| RF-4 | C-1, C-8, C-18 |
| RF-5 | C-2, C-6, C-18 |
| RF-6 | C-1, C-9, C-18 |
| RF-7 | C-6, C-11 |
| RF-8 | C-6, C-7, C-10, C-11 |
| RF-9 | C-10 |
| RF-10 | C-2, C-6, C-7, C-9, C-10, C-12 |
| RF-11 | C-1, C-10 |
| RF-12 | C-10, C-15 |
| RF-13 | C-2, C-6, C-7 |
| RF-14 | C-6, C-8, C-11 |
| RF-15 | C-3, C-4, C-17 |
| RF-16 | C-3, C-4 |
| RF-17 | C-3, C-5, C-17 |
| RF-18 | C-3, C-5, C-13, C-17 |
| RF-19 | C-3, C-4 |
| RF-20 | C-3, C-5, C-6, C-16 |
| RF-21 | C-17 |
| RF-22 | C-2, C-6, C-4 |
| RF-23 | C-2, C-6, C-4 |
| RF-24 | C-2, C-6, C-4 |
| RF-25 | C-2, C-6, C-4 |
| RF-26 | C-4, C-13, C-17 |
| RF-27 | C-3, C-4, C-13 |
| RF-28 | C-6, C-7, C-17 |
| RF-29 | C-2, C-6, C-12 |
| RF-30 | C-18 |
| RF-31 | C-4, C-5, C-13, C-14 |
| RF-32 | C-14, C-17 |
| RF-33 | C-17 |
| RF-34 | C-16, C-17 |
| RF-35 | C-15, C-9, C-11, C-17 |
| RF-36 | C-19, C-17, C-15 |
| RNF-1 | C-6, C-10 |
| RNF-3 | C-3, C-6, C-16 |
| RNF-5 | C-6, C-8, C-11 |
| RNF-6 | C-18 |
| RNF-8 | C-6, C-11, C-12 |

## Impacto en lo existente

**Zonas frágiles que se tocan y caracterización previa** (identificadores del documento de diseño, con el prefijo `diseño:` para no confundirlos con los componentes; se hacen antes de cambiar la zona, en la entrega que la toca):

| Entrega | Zona | Caracterización (doc. de diseño) | Cómo, con esta arquitectura |
|---|---|---|---|
| 1 | diseño:Z-1 `addPixel`, diseño:Z-2 `blur` | diseño:C-1, diseño:C-2 | Se extraen al componente C-1 **sin cambiar el comportamiento**, se fija el actual en `native` (200 + 100 = 44; pesos asimétricos) y después se corrige. |
| 1 | diseño:Z-7 ganancia | diseño:C-4 | Igual: curva y tope actuales al componente C-1, tabla de referencia en `native`, después RN-4. |
| 1 | diseño:Z-4, diseño:Z-5 camino del píxel y transiciones | diseño:C-5, diseño:C-14 | En el DevKit con el volcado de RF-28 (entra primero en la entrega 1) y `showCount`: no hay `LedDriver` en `native` (RI-21). |
| 1 | diseño:Z-8 Audio Spectrum | diseño:C-6 | En el DevKit con 4 salidas o revisión del bucle `bandIdx < 3`. |
| 1 | — | diseño:C-10 baseline | Antes de tocar código (RS-8 del análisis). |
| 2 | diseño:Z-9 validación y arranque, diseño:Z-10 errores | diseño:C-7, diseño:C-8, diseño:C-9, diseño:C-15 | Respuestas de `tools/test-api.py` guardadas como referencia antes del cambio; arranque con LittleFS preparado. |
| 3 | diseño:Z-3 lienzo, diseño:Z-6 gamma, diseño:Z-11 streaming, diseño:Z-19 | diseño:C-3, diseño:C-16 | En el DevKit con el volcado y, tras el grupo de RF-1/RF-2/RF-5/RF-10/RF-14, el golden de RF-36. |

**Compatibilidad.** API: solo campos y códigos nuevos; cambia la conducta en cuatro puntos que van al CHANGELOG (análisis RS-5): `outputs` con más de 4 elementos pasa de recortarse a rechazarse (ESP32), un pin fuera del rango del tipo pasa de ignorarse a rechazarse (ESP32), la gamma cambia el aspecto (entrega 3) y el redondeo del brillo del streaming pasa a «al más cercano» (entrega 3). C3 y S3: misma validación que hoy; reciben los cambios comunes sin prueba en placa (riesgo aceptado, RI-14 del análisis).

**Código existente que se toca sin que el análisis lo nombre.** Los 22 efectos pierden su `show()` final (DA-4, entrega 1). `LedDriverNeoPixelBus::peakLedCounts_` sube a la base (DA-7). `EffectEngine::blur1D` y el resto de primitivas sobre el driver (sin usos hoy, Z-14) se quedan y pasan a usar C-1 sin reservas (RF-14 nombra `blur1D`); quitarlas sería un borrado que pide autorización y no se propone aquí. `platformio.ini` gana `lib_dir` y el entorno `native` (autorización del usuario en su tarea, análisis RS-7).

**Grafo.** Comunidades afectadas según `graphify-out/GRAPH_REPORT.md`: `LedDriver` (67 aristas), `EffectEngine` (59), `ApiService` (146), `SyncService` (124), `ProfileService` (54); sin ciclos de importación hoy y C-1..C-19 no crean ninguno. Al cerrar cada entrega se ejecuta `graphify update .` (cambio relevante).

## Riesgos

| ID | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| RG-1 | Se olvida llamar a C-5 en una vía de confirmación y entra un choque por ella. | media | alto | Lista de puntos en «Interfaces y contratos»; una prueba de API por punto en `tools/test-api.py` (UAT-18 cubre tres) y revisión de código al cerrar la entrega 2. |
| RG-2 | El entorno `native` rompe la herencia de `[env]` y cambia la configuración de las placas sin romper su compilación (sistema de archivos, puertos, filtros del monitor). | media | medio | DA-12: diff vacío de `pio project config --json-output` de los nueve entornos de placa antes y después, y los cinco de RNF-6 compilados; si la sobrescritura no basta, `[esp32_common]` con `extends`. |
| RG-3 | Sin el mutex de CoreState en el streaming (DA-5 a, decisión del usuario 2026-11-29), cambiar el GPIO o aplicar un perfil durante el streaming puede dar un resultado incorrecto o escribir en memoria liberada o en un bus destruido, con reinicio (Z-11, RI-22 a). | baja | alto | Riesgo aceptado por el usuario: en su uso real no coinciden streaming y reconfiguración. Documentado en la memoria de decisiones y en `doc/funcional/` (Limitaciones) y `doc/tecnica/` (Puntos delicados); comentario en `renderExternalFrame`; el watchdog de 5 s reinicia; DA-5 (d), que se mantiene con `frameMutex_` tomado y sin el mutex de CoreState, cubre la ventana posterior a la reconfiguración, no el frame que coincide con ella. Se revisa si cambia el uso real, con la alternativa ya escrita en DA-5. |
| RG-4 | Los buffers del streaming (6 B por LED) se reservan y liberan en cada cambio de `ledCount` aunque no haya streaming y fragmentan el heap en RNF-8. | media | medio | Se mide en la entrega 2 (UAT-37); si baja más de 2048 B, la regla de capacidad de RF-14 se aplica también a `ensureFrameBuffers` (ampliación de la cláusula de RF-20). |
| RG-5 | El código de C-1..C-3 compila en el host y no en la cadena de la placa por una diferencia de estándar de C++ o de `math.h`. | baja | bajo | `native` fija el mismo `-std` que la placa (DA-12), así el fallo aparece primero en el host; además la librería la compilan los cinco entornos de placa en cada tarea. |
| RG-6 | R4 deja de enviar y el contenido del bus del backend no es el que se cree (doble buffer de NeoPixelBus). | baja | medio | El detector se calcula sobre los bytes procesados del frame; refresco de 1000 ms (RN-7); UAT-13 en el DevKit. |
| RG-7 | En la entrega 1 un efecto deja de verse porque dependía de su propio `show()`. | baja | medio | Todos terminan hoy en `show()` en todos sus caminos (revisado); el gestor llama siempre; UAT-8 y el baseline de los 22 efectos. |
| RG-8 | Crecer por encima del pico reserva el bloque nuevo antes de liberar el viejo y falla por fragmentación. | media | medio | `insufficient_memory` con rollback (DA-10); `heapLargestBlockBytes` ≥ mayor buffer + 8192 B (RNF-3); T medido con esa condición. |
| RG-9 | El golden de RF-36 en placa es frágil (puerto serie, compilación `DUX_DEBUG`, escena no congelada del todo). | media | medio | Bandera de RF-35 primero en la entrega 3; dos volcados idénticos antes de capturar (UAT-35); el script falla señalando efecto y brillo. |
| RG-10 | Alguien pide el mutex de CoreState con `frameMutex_` tomado en un cambio futuro y bloquea las dos tareas. | baja | alto | Regla escrita en `SyncService` y en este documento; el watchdog de 5 s reinicia y deja traza. |
| RG-11 | DA-5 (b), (c) y (d) llegan en la entrega 1, pero su criterio de aceptación con DDP (RF-1, UAT-1) está en la UAT de la entrega 3: durante las entregas 1 y 2 el cierre de esas carreras solo se comprueba por revisión de código. | baja | medio | Revisión de código al cerrar la entrega 1 (ninguna función del render lee `syncConfig_`; `ensureFrameBuffers` con `frameMutex_`; descarte del frame de otro tamaño con `frameMutex_` tomado). La carrera (a) no se revisa como cerrada: es riesgo aceptado (RG-3). |
| RG-12 | Una salida degradada al arrancar se sustituye entera (DA-8) y el usuario pierde su tipo y su número de LEDs guardados. | baja | bajo | Solo cuando poner el pin a −1 no basta; queda apagada de todos modos; aviso `output_disabled_<i>` en `bootWarnings` y por Serie. |

## Lo que no se decide aquí

- Los nombres internos de funciones y archivos dentro de `firmware/lib/dux_logic/` y la partición exacta en cabeceras.
- La función del detector de 32 bits (FNV-1a u otra) mientras cumpla RN-7.
- La forma de calcular la tabla de salida (coma flotante al configurar o entera) mientras dé RN-3 byte a byte contra la referencia en coma flotante de RF-30.
- Cómo se acumulan los pasos de estela de 25 ms entre frames (resto acumulado) mientras cumpla RN-15 y el barrido de RF-2.
- El mecanismo exacto para que `native` no herede de `[env]` (DA-12) y cómo se selecciona la tabla de la placa con `CONFIG_IDF_TARGET_*`.
- El formato de línea del volcado si no cabe en un `String` (se puede emitir en trozos) y cómo se mide `heapLargestBlockBytes` con el núcleo 2.0.17.
- Las tablas de seno o coseno de R2, si la puerta de RF-11 lo permite.
- El orden de las tareas dentro de cada entrega, con estas dependencias estructurales: en la entrega 1, C-1 y C-18 antes de corregir `addPixel`, `blur` y la ganancia, el volcado antes de RF-7 y RF-8, y DA-5 independiente del resto; en la entrega 2, C-3 antes de C-4 y C-5, y C-5 antes de los puntos de confirmación; en la entrega 3, C-15 primero, después el grupo RF-1/RF-2/RF-5/RF-10/RF-14/RF-29, después RF-36, R3, R2 y R4, y G6 al final.

## Preguntas abiertas

| ID | Pregunta | Bloquea |
|---|---|---|
| PQ-1 | ¿Se adelanta DA-5 (cierre de las tres carreras de RI-22) a la entrega 1? | Cerrada (usuario, 2026-11-28): **sí, a la entrega 1**. Desde el 2026-11-29 deja de aplicar a (a), el mutex, que el usuario descarta; sigue para (b), (c) y (d), este último con `frameMutex_` tomado y sin el mutex de CoreState. |
| PQ-2 | ¿Se rechaza también un `ledCount` fuera del rango del tipo (70000), que hoy se ignora en silencio (diseño R-7)? | Cerrada (usuario, 2026-11-28): **queda como hoy**. |
| PQ-3 | La aceptación del riesgo del 2026-11-29 nombra el mutex de CoreState (carrera a). ¿Cubre también las carreras (b) (`ensureFrameBuffers` sin `frameMutex_`) y (c) (el render lee los `String` de `syncConfig_`), que no usan ese mutex y no dependen de que coincidan streaming y reconfiguración de `gpio`? Mientras no se diga, siguen decididas (DA-5). | Cerrada (usuario, 2026-11-29): **no las cubre**. (b) y (c) siguen decididas; T-19 y T-20 se quedan. |
| PQ-4 | Sin el mutex, la arquitectura no garantiza el criterio de RF-1 (30 s de DDP con una reconfiguración de `ledCount` por segundo, sin reinicio; SP-17, UAT-1). ¿Se ajusta RF-1 y UAT-1 en el análisis (por ejemplo, sin reconfiguración durante el flujo) o se mantiene sabiendo que puede fallar? | Cerrada (usuario, 2026-11-29): la UAT-1 de DDP con reconfiguración pasa a **limitación conocida, no bloqueante**; el Analista ajustó RF-1 y UAT-1 en el análisis. |
| PQ-5 | ¿Se revierte PA-2 (descartar el frame de otro tamaño, DA-5 d) al quitar el mutex? | Cerrada sin objeto (2026-11-29): el usuario nunca revirtió PA-2, que sigue vigente; (d) se mantiene con `frameMutex_` tomado y sin el mutex de CoreState (T-19, T-65). |

## Cambios

- 2026-11-28: primera versión (borrador) a partir del análisis aprobado (opción C) y del código en `b36faff`; RI-19, RI-21 y RI-22 verificados en el código.
- 2026-11-28: ronda 1 del Cuestionador (10 objeciones: 0 bloqueantes, 7 importantes, 3 menores), todas incorporadas. #1 tercera carrera de RI-22 y DA-5 (c); #2 y #4 reglas de parseo y `parsePatchJson` en DA-6, DA-8 y C-4 (sin la parte de «quedarse con las 4 primeras salidas» al arrancar: contradice RF-31 y UAT-31); #3 C-5 sobre candidatos y una sola llamada de arranque en `setup()`; #5 T con RGBW en DA-7; #6 `begin` que devuelve `bool` en DA-10 (con vuelta a la configuración anterior en lugar de estimar el bus de NeoPixelBus); #7 diff de `pio project config` en DA-12 y RG-2; #8 `bool showOutput` en DA-4; #9 `-std` de la placa en `native`; #10 copia del volcado fuera del mutex en DA-11. Nuevo RG-12.
- 2026-11-28: ronda 2 del Cuestionador: 10/10 de la ronda 1 resueltas; tres nuevas incorporadas sin tercera ronda (límite de dos rondas; se verifican al cierre de la entrega 2): #11 picos y guardado solo tras aplicar bien, con restauración (DA-10); #12 máscara de salidas con valor fuera del tipo en `parsePatchJson` y su uso al arrancar (DA-8, C-4); #13 prefijo `diseño:` en la tabla de impacto. Precisiones de #10 en DA-11. Estado: `cuestionado`.
- 2026-11-28: **aprobado de forma expresa por el usuario.** PQ-1: DA-5 pasa a la entrega 1 (alcance, DA-5, C-12, RG-11, orden de tareas); su criterio de aceptación con DDP sigue en la UAT de la entrega 3. PQ-2: `ledCount` fuera del rango del tipo queda como hoy. Estado: `aprobado`.
- 2026-11-29: decisión del usuario (PA-2 del documento de tareas): en el streaming, un frame de otro tamaño durante la reconfiguración se descarta, no se rellena ni recorta (manda RF-1). DA-5 gana el punto (d); ajustados C-12 y «Errores». Fuera de la reconfiguración, sin cambios. Sigue `aprobado`.
- 2026-11-29: decisión del usuario: **el streaming no toma el mutex de CoreState**; la carrera (a) de RI-22 queda como riesgo aceptado y solo se documenta (vuelve a estar vigente la entrada «Escritura del streaming sin el mutex» de la memoria de decisiones). PQ-1 deja de aplicar al mutex. Ajustados el alcance de las entregas 1 y 3, RI-22, DA-5 ((a) descartada con su alternativa; (d) se mantiene, con su motivo y su límite sin el mutex), C-12, la tabla de concurrencia, RG-3 (ahora el riesgo aceptado) y RG-11. Nuevas PQ-3 (si la aceptación cubre (b) y (c)) y PQ-4 (criterio de RF-1). Sigue `aprobado`, pendiente de PQ-3 y PQ-4.
- 2026-11-29: corrección. Por un aviso erróneo del faseo, DA-5 (d) llegó a figurar como «no se implementa» y se abrió PQ-5. El Orquestador lo corrigió: el usuario nunca revirtió PA-2. DA-5 (d) queda como estaba: se mantiene, con `frameMutex_` tomado y sin el mutex de CoreState (en T-19 y T-65). Restaurados DA-5, C-12, «Errores», RG-11 y PQ-1; precisado RG-3; PQ-5 cerrada sin objeto. (b) sigue en T-19 y (c) en T-20.
- 2026-11-29: respuestas del usuario. PQ-3: la aceptación del riesgo no cubre (b) ni (c); T-19 y T-20 se quedan. PQ-4: la UAT-1 de DDP con reconfiguración pasa a limitación conocida, no bloqueante (RF-1 y UAT-1 ajustados por el Analista). Ajustada la consecuencia de DA-5. Sin preguntas abiertas. Estado: `aprobado`.
