# Documento de diseño: DUXMAN LED (firmware)

- **Estado:** borrador
- **Fecha:** 2026-11-29
- **Versión documentada:** 1.0.0-beta1 (commit `b36faff`)
- **Fuentes:** `doc/diseno/firmware-duxman-led.md` (inventario del Ingeniero inverso, con certezas), código de `firmware/src/`, `platformio.ini`, `doc/decisiones-arquitectura.md`, `docs/MEMORIA_PROYECTO.md` (historial), `docs/wiki/` (contratos detallados: se enlazan, no se copian).
- **Cubre:** estado actual del firmware. Las mejoras del análisis de 2026-11-28 no están construidas y no se describen como hechas.

Para qué lo lee: quien va a mantener o ampliar el firmware. El documento funcional (`doc/funcional/funcional-duxman-led.md`) explica qué hace; este explica cómo está hecho.

## 1. Resumen en una página

Firmware en Arduino sobre ESP-IDF y FreeRTOS para ESP32. Se divide en dos tareas que corren en paralelo:
- **Tarea de control** (núcleo 0, cada 10 ms): atiende la API HTTP y la consola Serie, la red, el audio y la sincronización, y vigila el watchdog.
- **Tarea de render** (núcleo 1, cada 16 ms): calcula el efecto, aplica el límite de corriente y envía los colores a las tiras.

Un estado central (`CoreState`) guarda lo que se ve. Un mutex lo protege. La configuración vive en modelos (`Config`) y se guarda en LittleFS con escritura diferida. Las tiras se manejan con una capa de drivers intercambiables (NeoPixelBus por defecto, FastLED y digital como alternativas, elegidas al compilar).

## 2. Mapa de componentes

```mermaid
flowchart LR
  API[ApiService: HTTP y Serie] --> CS[CoreState]
  API --> CFG[Config: modelos]
  API --> PROF[ProfileService]
  PROF --> CFG
  STO[StorageService] --> CFG
  EM[EffectManager] --> CS
  EM --> FX[Efectos visuales y de audio]
  FX --> LD[LedDriver base]
  LD --> NB[NeoPixelBus]
  LD --> FL[FastLED]
  LD --> DG[Digital]
  SYNC[SyncService: DDP, E1.31, clúster] --> LD
  AUD[AudioService: I2S] --> CS
```

Tabla de piezas (IDs del inventario de `doc/diseno/firmware-duxman-led.md`):

| Pieza | Ruta | Qué hace | Depende de |
|---|---|---|---|
| Arranque y tareas (M-1) | `main.cpp` | Crea servicios, lanza las dos tareas y el watchdog. | Todos |
| Estado (M-2) | `core/CoreState.*` | Estado visual, validación y JSON. Mutex no recursivo. | Config (mínimo) |
| Configuración (M-3) | `core/Config.*` | Red, GPIO y energía, micrófono, general y sincronización: valores por defecto, parche JSON, validación. | Ninguno |
| Gestor de efectos (M-4) | `effects/EffectManager.*` | Catálogo fijo, cambio con transición, apagado, render del frame. | CoreState, driver |
| Base y lienzo (M-5, M-6) | `effects/EffectEngine.*`, `EffectCanvas1D.*` | Utilidades de color y ganancia de audio. Lienzo 1D por salida. | Driver |
| Efectos (M-7, M-8) | `effects/visual-only/*`, `effects/audio-reactive/*` | 13 visuales y 9 de audio. | Lienzo, driver, audio |
| Catálogo (M-9) | `effects/EffectRegistry.*` | Id, clave, etiqueta, descripción, uso de velocidad y de audio. | Ninguno |
| Drivers (M-10 a M-13) | `drivers/*` | Mapea salidas, caché de frame, límite de corriente y backends. | Config |
| API y Serie (M-14) | `api/ApiService.*` | Rutas `/api/v1`, interfaz embebida, OpenAPI y consola de órdenes. | Casi todo |
| Perfiles (M-15) | `services/ProfileService.*` | Perfiles integrados y de usuario. Aplica la configuración en caliente. | Config, driver, almacenamiento |
| Almacenamiento (M-16) | `services/StorageService.*` | Carga y guarda en LittleFS, incluidos formatos antiguos. | Config |
| Sincronización (M-17) | `services/SyncService.*` | DDP, E1.31, clúster y reloj de fase. | Driver, estado |
| Audio (M-18) | `services/AudioService.*` | Lectura I2S, nivel de volumen y golpes. | CoreState |
| Optimizador de tensión (M-19) | `services/VoltageOptimizer.*` | Sin conectar: nadie lo crea. | Ninguno |
| Interfaz web (M-21) | `data/ui/*` y HTML en `ApiService.cpp` | Panel y páginas de configuración. | API |

## 3. Cómo funciona por dentro

**Flujo 1. Un frame de un efecto visual.** La tarea de render toma el mutex de CoreState durante todo el frame. El efecto crea un lienzo local, pinta, aplica desvanecido y mezcla, y lo vuelca al driver. El driver aplica el límite de corriente y guarda el color en su caché. Después llama a `show()`. Si hay transición activa, se mezcla con el frame anterior y se llama a `show()` otra vez (riesgo Z-5).

**Flujo 2. Un frame de un efecto de audio.** Igual que el flujo 1, pero el efecto escribe directamente en el driver con `setPixelColor`, multiplicando por la ganancia de audio.

**Flujo 3. `PATCH /api/v1/config/gpio`.**
1. La tarea de control recibe la petición en `ApiService::handle`.
2. `GpioConfig::applyPatchJson` copia la configuración en un candidato, aplica el parche campo a campo y valida. Los valores fuera del rango del tipo se ignoran en silencio (riesgo Z-9).
3. Si hay error, responde HTTP 400 con su código.
4. Si cambió, se programa el guardado diferido, se sincroniza el perfil por defecto y se reconfigura el driver con `lock → configure → begin → unlock`.

**Flujo 4. Carga al arrancar.** `StorageService::loadConfig` lee `/config.json` y aplica cada sección sobre sus valores por defecto. Si una sección no valida, se queda entera con los valores por defecto y avisa por Serie. Si el JSON no se puede leer, todo vuelve a los valores por defecto y se guarda de inmediato. Los perfiles que no validan se descartan.

**Flujo 5. Streaming (modo cliente).** `SyncService::renderExternalFrame` se ejecuta en la tarea de render, con su propio mutex de 2 ms, sin el mutex de CoreState (riesgo Z-11). Escribe el brillo con su escala, pinta cada píxel y llama a `show()`.

## 4. Los datos

- **CoreState.** Estado visual. Lo escriben la API, el audio, el clúster y el arranque. El render lo lee bajo el mutex. Valores por defecto: brillo 128, efecto 0, 3 secciones, velocidad 10, nivel 5 y colores `FF4D00`, `FFD400`, `00B8D9`.
- **GpioConfig.** Una instancia global compartida por la API, los perfiles, el almacenamiento, el driver (copia en `configure`) y el sincronizador (por referencia).
- **LedDriver.** Cuatro salidas. Caché de frame `frameColors_` en el heap, con un valor por píxel lógico. NeoPixelBus guarda además el pico de LEDs de cada salida (`peakLedCounts_`).
- **EffectManager.** Un buffer de transición en el heap, del tamaño de los píxeles lógicos.
- **Formato de color interno:** `uint32_t 0x00RRGGBB`, sin canal W.
- **Persistencia en LittleFS:** `/config.json`, `/state.json`, `/profiles.json`, `/startup-profile.json`, `/effects-persistence.json`, `/user-palettes.json`. Los formatos antiguos `/device-config.json` y `/gpio-config.json` se migran al arrancar.
- **Esquema de configuración:** `docs/wiki/Configuration-Schema.md`. En los perfiles, la sección general se llama `debug`.

## 5. Interfaces y contratos

- **HTTP:** base `/api/v1`. Rutas completas en `docs/wiki/API-v1.md` y en `GET /api/v1/openapi.json` (generado por el propio firmware). Se sirve con el `WebServer` síncrono de Arduino en el puerto 80, atendido en la tarea de control.
- **Respuestas:**
  - Éxito: `{"ok":true,"updated":<bool>,"<sección>":{…}}`.
  - Error: HTTP 400 y `{"ok":false,"error":"<código>"}`. Los códigos son estables y en `snake_case`. Ejemplo: `invalid_pin_output_0`.
  - Texto plano sin escapar. La interfaz, `tools/test-api.py` y la colección de Postman lo consumen tal cual (riesgo Z-10).
- **Serie:** órdenes con la forma `MÉTODO /ruta {json}`. Las respuestas de validación no llegan igual que por HTTP (ver sección 10).
- **UDP:** DDP en el puerto 4048 (tipos de dato `0x00`, `0x01` y `0x0B`); E1.31 en el 5568; clúster en el 21324 (`_duxsync._udp`).
- **I2S:** micrófono en `I2S_NUM_0`.
- **Rangos de `/state`:** brillo 0–255, secciones 1–10, velocidad 1–100, nivel 1–10, transición 0–1500 ms, estilo `fade` o `wipe`.

## 6. Seguridad

- **Autenticación:** no hay. La API y la interfaz están abiertas en la red de la placa.
- **Autorización:** no hay roles.
- **Secretos:** la contraseña Wi-Fi forma parte de `/config.json` y `GET /api/v1/config/network` la devuelve en claro. Es decisión del usuario (2026-11-28, `doc/decisiones-arquitectura.md`).
- **Entradas:** cada orden se valida antes de aplicarse (`CoreState.cpp:169-248` para estado, `Config.cpp` para configuración, `ApiService.cpp:108-128` para la forma de la respuesta). Un error no deja cambios parciales en la sección afectada.
- **Límites de uso:** no hay límite de peticiones ni de tamaño documentado.
- **Bloqueos:** watchdog de 5 s con reinicio automático (`main.cpp:144`, `:215-216`).
- **Registro:** trazas por Serie y `/metrics`. No se registra quién cambió qué.
- **Lo que falta frente a `seguridad-minimos.instructions.md`:** esa instrucción es para aplicaciones empresariales, pero sus principios (denegar por defecto, sesión, límites de intentos, secretos fuera del código) no se cumplen aquí. Se deja escrito como deuda, sin exigirlo para este firmware.

## 7. Decisiones y alternativas descartadas

Las decisiones de la memoria del proyecto (`docs/MEMORIA_PROYECTO.md`) y de `doc/decisiones-arquitectura.md`. Para las que la memoria no registra alternativa, se dice así: se asumieron, no se decidieron con alternativas.

| Decisión | Dónde se registra | Alternativa registrada |
|---|---|---|
| Dos tareas FreeRTOS, control y render, en núcleos separados | `docs/wiki/Architecture.md` | No registrada |
| NeoPixelBus como backend principal (RMT, 800 kbps) | `docs/wiki/Architecture.md`, `platformio.ini` | No registrada. FastLED y digital como alternativas compilables |
| Estado con validación previa (candidato, parche, validación, asignación) | `CoreState`, `Config` | No registrada |
| LittleFS con escritura diferida para proteger la flash | `docs/wiki/Architecture.md` | No registrada |
| Interfaz en LittleFS con HTML embebido de respaldo | `docs/wiki/Architecture.md` | No registrada |
| API `/api/v1` con formato de error `{"ok":false,"error":…}` | `docs/wiki/API-v1.md` | No registrada |
| Límite de corriente como escala fija del peor caso | `LedDriver.cpp:132-139` | No registrada |
| Gamma no aplicada | Inventario, R-11 y Z-6 | No registrada. Pendiente de análisis (RF-5). |
| Una sección o perfil inválido vuelve a sus valores por defecto al arrancar | Decisión del usuario (2026-11-28) | No registrada |

## 8. Configuración y entornos

- **Entornos de PlatformIO** (`platformio.ini`): `esp32dev` (ESP32, LED en GPIO 5, 60 LEDs), `esp32c3supermini` (LED en GPIO 8), `esp32s3` (LED en GPIO 48), y `esp32c3supermini_fastled` y `esp32c3supermini_digital` (backends alternativos).
- **Backend LED:** la macro `DUX_LED_BACKEND` lo elige al compilar: 1 NeoPixelBus, 2 FastLED, 3 digital.
- **Macros `DUX_*`:** en `core/BuildProfile.h`.
- **Particiones:** `huge_app`. 3 MB de aplicación y 960 KB de LittleFS, sin OTA.
- **Puerto de subida fijado:** `COM4` en `platformio.ini`, líneas 19 y 20.
- **Entornos (desarrollo, pruebas, producción):** hoy no hay separación. La configuración de cada placa es la que guarda LittleFS.
- **Versión:** 1.0.0-beta1, en `platformio.ini`. Debe coincidir con `README.md`, `CHANGELOG.md` y `firmware/config/release-info.json`.

## 9. Cómo se construye, se prueba y se despliega

Órdenes exactas (`README.md`):

```powershell
pio run -e esp32dev
pio run -e esp32c3supermini
pio run -e esp32s3
pio run -e esp32dev -t upload
pio run -e esp32dev -t uploadfs
.\tools\flash.ps1 -Profile esp32dev -Action upload
```

- `pio` puede no estar en el PATH: `C:\Users\<usuario>\.platformio\penv\Scripts\pio.exe` (según `CORE_FULL_F0_AUDIT.md`; la ruta exacta conviene verificarla antes de usarla).
- Subir firmware o el sistema de archivos siempre pide confirmación.
- Pruebas de API contra la placa: `python.exe tools/test-api.py --url http://<ip> [--non-interactive]`. Son 38 pruebas de contrato. Los registros van a `log/`.
- No hay pruebas unitarias ni entorno `native`. `firmware/test/` solo tiene un README.
- Publicación: `docs/RELEASE_CHECKLIST.md` (lista manual). El workflow `.github/workflows/firmware-build-release.yml` compila los tres entornos y publica el release.

## 10. Qué mirar cuando falla

- **Puerto Serie a 115200.** Trazas de arranque, latido con FPS y memoria, y avisos de configuración (`[storage] config.json <sección> error: …`, `[profiles] skipping …`).
- **`GET /api/v1/diag`, `/api/v1/metrics`, `/api/v1/sync/state`.** Memoria, FPS, tiempo por frame, paquetes recibidos y descartados.
- **Configuración que vuelve a valores por defecto.** Primera comprobación: el aviso de arranque por Serie.
- **Sin imagen de LedFx.** Comprobar `sync/state`: `sourceAlive`, `packetsReceived`. Después, puerto, universos y firewall.
- **Reinicios.** Watchdog de 5 s. El historial registra un desbordamiento de pila en `dux-control` al generar OpenAPI; se resolvió subiendo la pila a 8192 bytes.
- **Pines que no aceptan.** Mirar el código de error de la respuesta (`invalid_pin_output_<i>`, `invalid_led_count_output_<i>`…).

## 11. Puntos delicados y deuda conocida

| ID | Qué | Riesgo |
|---|---|---|
| Z-1 | `EffectCanvas1D::addPixel` convierte a 8 bits antes de saturar. 200 + 100 da 44. | Efectos con esa suma se ven mal. Sin pruebas. |
| Z-2 | `blur` mezcla de forma asimétrica. La luz se desplaza hacia índices menores. | Efectos con `blur` se ven desplazados. Reserva una memoria por llamada. |
| Z-3 | Lienzo nuevo con `new` en cada frame de los 13 efectos visuales. | Fragmentación del heap en el render. |
| Z-4 | Tres copias y tres llamadas virtuales por píxel. El límite se calcula dos veces. | Coste de CPU. |
| Z-5 | Doble `show()` en transiciones. El brillo cae con el cuadrado de la escala y salta al final. Puede leer fuera del buffer si cambia la configuración durante la transición. | Parpadeo y posible fallo de memoria. |
| Z-7 | Ganancia de audio: supera el brillo elegido. Hay doble modulación. | Brillo mayor del esperado. |
| Z-8 | Audio Spectrum: la cuarta salida no se dibuja en el modo A. | Salida apagada. |
| Z-9 | Validación de pines incompleta (sin choques, sin rango del tipo, sin pines de arranque). | Configuración aceptada que no funciona. |
| Z-11 | Streaming escribe en el driver sin el mutex de CoreState. | Carrera si cambia el GPIO durante el streaming. Riesgo aceptado (2026-11-28). |
| Z-12 | El mutex de render no es recursivo y se retiene durante todo el frame. Un efecto que llame a métodos bloqueantes del estado se bloquea. | Bloqueo mutuo. La API espera al frame. |
| Z-13 | Comprobación de `nullptr` tras `new`. Puede que `new` aborte en lugar de devolver `nullptr`. | Comprobación que no sirve. |
| Z-14 | Código sin usar: `VoltageOptimizer`, primitivas de `EffectEngine` sobre el driver, `applyGamma`, `fftSize`, `smartDimming`, `voltageSag`, `thermal`. | Falsa sensación de funcionalidad. |
| Z-15 | `GET /config/network` devuelve la contraseña Wi-Fi. Decisión del usuario. | Riesgo aceptado. |
| Z-16 | En el C3 (un solo núcleo) `renderTask` se fija al núcleo 1. No se sabe si falla. | No probado. |
| Z-17 | Entornos `esp32c3supermini_fastled` y `_digital` redefinen macros. | Macro inesperada. Supuesto. |
| Z-18 | Sin pruebas unitarias. | Regresiones no detectadas salvo por la API. |
| Z-19 | El streaming aplica el brillo antes del driver. Si se añade gamma en el driver, el streaming recibiría gamma y brillo dos veces. | Hay que diferenciar los dos caminos. |
| Z-20 | R2 no se puede medir en el C3. | No probado. |

**Discrepancias entre la documentación publicada y el código.** Lo que dice la documentación pública y lo que hace el código:

| Documento | Dice | El código |
|---|---|---|
| `README.md` y `docs/wiki/Architecture.md` | FFT y pipeline FFT | No hay FFT. Ver `doc/decisiones-arquitectura.md` (2026-11-29). La corrección se hace con RF-32 (`/express`). |
| `README.md` | Corrección de caída de tensión y escalado automático | `VoltageOptimizer` no está conectado. El límite es fijo. |
| `README.md` | Servidor `ESPAsyncWebServer` | Es el `WebServer` síncrono de Arduino. |
| `README.md` | 8 efectos visuales y 8 de audio | 13 visuales y 9 de audio. |
| `docs/wiki/API-v1.md` y `FAQ.md` | Serie equivalente 1:1 a HTTP | Por Serie, `PATCH /state` no devuelve errores de validación. |
| `docs/wiki/API-v1.md` | «Los valores fuera de rango no se recortan» | Cierto en `/state`. En salidas y otras secciones se ignoran en silencio. |
| `docs/wiki/*.md` (cabeceras) | Versión v0.6.3-alpha | Firmware en 1.0.0-beta1. |
| `docs/IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md` | Primitivas F2 usadas por los efectos | Ningún efecto las usa. |
| `docs/CORE_FULL_BUILD_PLAN.md` | Error recomendado como objeto `{code, field, message}` | Implementado como texto plano. |
| `firmware/config/release-info.json` | Referencia a `docs/palettes.md` | El archivo no existe. |

## 12. Cómo ampliarlo

Receta general para un efecto nuevo. Los pasos exactos los revisa el programador antes de tocar código.

1. Añadir la entrada en el catálogo de `effects/EffectRegistry.cpp` (id, clave, etiqueta, descripción, si usa velocidad y si usa audio). Actualiza el número de efectos.
2. Implementar la clase en `effects/visual-only/` o `effects/audio-reactive/`, siguiendo `EffectEngine`.
3. Darlo de alta en `EffectManager` para que el render lo llame.
4. Documentar el efecto en `docs/wiki/API-v1.md` (lista de efectos) y en el manual de usuario cuando haya un informe de pruebas.
5. Si usa audio, comprobar el consumo de CPU (`/api/v1/metrics`) en la ESP32 DevKit.

Para un campo nuevo de configuración: añadirlo al modelo de `Config`, a su parche JSON, a su validación y a `docs/wiki/Configuration-Schema.md`. Si el campo llega por API, actualizar también el esquema OpenAPI de `ApiService`.

## 13. Glosario

- **Candidato, parche, validación, asignación:** el patrón de configuración del firmware. Se copia, se aplica el cambio, se valida y solo entonces se guarda.
- **Clúster:** varias placas que comparten estado y reloj de fase.
- **DDP, E1.31:** protocolos de imagen por red (ver el documento funcional).
- **Lienzo:** buffer de píxeles en RAM por salida, para pintar antes de enviar.
- **Mutex:** cerrojo que impide que dos tareas toquen lo mismo a la vez.
- **RMT:** módulo de hardware del ESP32 que genera la señal de las tiras.
- **Watchdog:** temporizador que reinicia la placa si el firmware se bloquea.

## 14. Trazabilidad

| Sección | Piezas y hallazgos | Archivos de código |
|---|---|---|
| 1. Resumen | M-1, M-2 | `main.cpp` |
| 2. Mapa de componentes | M-1 a M-22 | `firmware/src/**` |
| 3. Flujos | Flujos 1 a 5; Z-4, Z-5, Z-11 | `EffectManager.cpp:271-319`, `LedDriver.cpp:180-201`, `ProfileService.cpp:150-159`, `StorageService.cpp:138-213`, `SyncService.cpp:163-225` |
| 4. Datos | M-2, M-3, D-1 | `CoreState.h:14-41`, `Config.h:125-133`, `LedDriver.h:104-111` |
| 5. Interfaces | Z-10 | `ApiService.cpp:108-128`, `:2133-2245`, `:2266-2298` |
| 6. Seguridad | Z-15, Z-12 | `Config.cpp:870-872`, `ApiService.cpp:1296-1298`, `main.cpp:144` |
| 7. Decisiones | D-1 a D-6 | `doc/decisiones-arquitectura.md`, `docs/MEMORIA_PROYECTO.md` |
| 8. Configuración | M-22 | `platformio.ini`, `core/BuildProfile.h` |
| 9. Construcción y pruebas | Z-18 | `README.md`, `tools/test-api.py` |
| 10. Qué mirar | Z-16, Z-17 | `main.cpp:204-221` |
| 11. Deuda | Z-1 a Z-20 | Ver la tabla de la sección 11 |
| 12. Ampliación | M-4, M-9 | `effects/EffectRegistry.cpp`, `EffectManager.cpp` |

## 15. Cambios

| Fecha | Versión documentada | Cambio |
|---|---|---|
| 2026-11-29 | 1.0.0-beta1 (`b36faff`) | Creación. FFT descrita como no implementada y no prevista. Discrepancias con `README.md` y `docs/wiki/` registradas. |
