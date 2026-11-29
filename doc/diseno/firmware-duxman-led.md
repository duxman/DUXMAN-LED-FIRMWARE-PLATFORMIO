# Diseño: firmware DUXMAN LED

- **Alcance analizado:** `firmware/src/` entero en el mapa; en detalle `effects/` (EffectManager, EffectEngine, EffectCanvas1D y los efectos), `drivers/`, `core/Config.*`, `core/CoreState.*`, las rutas de estado y configuración de `api/ApiService.cpp`, la carga de configuración de `services/StorageService.cpp` y `services/ProfileService.cpp`, y `SyncService::renderExternalFrame`. También `platformio.ini`, `README.md`, `CHANGELOG.md`, `docs/wiki/*`, `docs/*.md` y `graphify-out/GRAPH_REPORT.md`.
- **Commit analizado:** `b36faff` (2026-11-28). Los fuentes de `firmware/` no tienen cambios locales en ese commit. El grafo se generó desde el mismo commit (`b36faff4`).
- **Estado:** en curso
- **Última sesión:** 2026-11-29

## Finalidad

- Firmware para un controlador autónomo de tiras LED direccionables sobre ESP32, ESP32-C3 y ESP32-S3. Tiene efectos visuales y audio-reactivos (micrófono I2S), API REST y Serial, una interfaz web servida desde LittleFS, recepción de streaming (LedFx por DDP o E1.31) y sincronización en clúster entre nodos. Certeza: `confirmado` (2026-11-28, P-1). Evidencia de partida: `README.md:9-11`, el «Objetivo» de la memoria del proyecto (ahora en `doc/decisiones-arquitectura.md`) y `firmware/src/main.cpp:136-222`.
- No depende de la nube: la placa hace de punto de acceso (`192.168.4.1`) o se une a la Wi-Fi de casa. Certeza: `leído` (`Config.cpp:766-791`, `README.md:142-146`).
- La única placa en la que se usa y se prueba es la **ESP32 DevKit** (`esp32dev`). C3, S3 y Gledopto se compilan y se ofrecen, pero no se prueban en placa. Certeza: `confirmado` (2026-11-28, P-1).
- Los clientes externos son LedFx y el clúster. Certeza: `confirmado` (2026-11-28, P-1). Que también lo usen Home Assistant o scripts de terceros sigue siendo `supuesto` (solo lo dice `README.md:59`).
- Hay un perfil integrado para el controlador Gledopto GL-C-017WL-D (ESP32, 3 salidas y micrófono I2S). Certeza: `leído` (`ProfileService.cpp:20-54`; entrada «Calibración DSP de Audio y Eliminación de Pedestal DC (2026-11-07)» en `doc/decisiones-arquitectura.md`). No se usa en placa real (P-1).

## Contexto y límites

| Entra / sale | Qué | Dónde |
|---|---|---|
| Entra | HTTP en el puerto 80 (`/api/v1/*` y la interfaz web) | `ApiService.cpp:204-208` (servidor síncrono `httpServer_(80)` atendido con `handleClient()` en `:246`) |
| Entra | Órdenes por Serial con forma `MÉTODO /ruta {json}` | `ApiService.cpp:248-258`, `:261-…` |
| Entra | UDP: DDP (4048), E1.31 (5568) y clúster (21324) | `Config.h:73-77`, `SyncService.cpp:55-65` |
| Entra | Micrófono I2S (`I2S_NUM_0`) | `AudioService.h:96`, `AudioService.cpp:141` |
| Sale | Tiras LED por RMT (NeoPixelBus), FastLED o GPIO digital | `drivers/*` |
| Sale | Latido y trazas por Serial (115200) | `main.cpp:96-110`, `:137` |
| Persiste | LittleFS: `/config.json`, `/state.json`, `/profiles.json`, `/startup-profile.json`, `/effects-persistence.json`, `/user-palettes.json` y los antiguos `/device-config.json` y `/gpio-config.json` | `StorageService.cpp:15-20`, `ProfileService.cpp:14-15`, `EffectPersistenceService.cpp:16`, `UserPaletteService.cpp:15` |
| Hardware | Placas: `esp32dev` (LED en GPIO 5), `esp32c3supermini` (GPIO 8) y `esp32s3` (GPIO 48), con 60 LEDs por defecto | `platformio.ini:24-69` |

## Módulos

| ID | Módulo | Ruta | Responsabilidad | Certeza | Cobertura |
|---|---|---|---|---|---|
| M-1 | Arranque y tareas | `firmware/src/main.cpp` | Crea los servicios como globales, arranca, y lanza `dux-control` (núcleo 0, cada 10 ms, prioridad 2, pila de 8192) y `dux-render` (núcleo 1, cada 16 ms, prioridad 3, pila de 4096). Si no puede crear las tareas, se queda con `loop()` | leído | entendido |
| M-2 | Estado de ejecución | `core/CoreState.*` | Estado visual (encendido, brillo, efecto, velocidad, nivel, secciones, transición, paleta, colores, audio), su validación y su JSON. Un mutex global no recursivo | leído | entendido |
| M-3 | Modelos de configuración | `core/Config.*` | `NetworkConfig`, `GpioConfig` (con `PowerConfig`), `MicrophoneConfig`, `GeneralConfig` y `SyncConfig`: valores por defecto, parche JSON, validación y JSON | leído | entendido |
| M-4 | Gestor de efectos | `effects/EffectManager.*` | Tabla fija de 22 efectos, cambio de efecto, transición fade o wipe, apagado | leído | entendido |
| M-5 | Base de efectos | `effects/EffectEngine.*` | Utilidades de color, ganancia por audio, reloj sincronizado, gamma (sin usar) y primitivas sobre el buffer del driver (sin usar) | leído | entendido |
| M-6 | Lienzo 1D | `effects/EffectCanvas1D.*` | Buffer RGB por salida: clear, set, get, add, fade, blur y volcado al driver | leído | entendido |
| M-7 | Efectos visuales (13) | `effects/visual-only/*` | Fixed, Gradient, Blink×2, Breath×2, Diagnostic, TripleChase, GradientMeteor, ScanningPulse, LavaFlow, PolarIce y RandomColorPop. Todos crean un `EffectCanvas1D` local en cada frame | leído | leído |
| M-8 | Efectos de audio (9) | `effects/audio-reactive/*` | Pintan directamente en el driver con `setPixelColor`. Las «bandas» salen de `audioLevel` y `audioPeakHold`, no de una FFT | leído | leído (AudioSpectrum entendido) |
| M-9 | Catálogo de efectos | `effects/EffectRegistry.*` | Id, clave, etiqueta, descripción, si usa velocidad y si usa audio | leído | leído |
| M-10 | Driver LED base | `drivers/LedDriver.*` | Mapea `GpioConfig` a salidas, guarda una caché de frame (`frameColors_`) y calcula el límite de potencia estático | leído | entendido |
| M-11 | Backend NeoPixelBus | `drivers/LedDriverNeoPixelBus.*` | Un bus RMT por salida (canales 0 a 3; en el C3 solo 0 y 1), siempre a 800 kbps, y W=0 en las tiras RGBW | leído | entendido |
| M-12 | Backend FastLED | `drivers/LedDriverFastLed.*` | Solo pinta la salida cuyo pin coincide con `DUX_LED_PIN`, fijado al compilar | leído | entendido |
| M-13 | Backend digital | `drivers/LedDriverDigital.*` | Encendido o apagado por `digitalWrite` en las salidas `digital` | leído | entendido |
| M-14 | API HTTP y Serial | `api/ApiService.*` (6695 líneas, con el HTML embebido) | Rutas `/api/v1/*`, la interfaz embebida o desde LittleFS, OpenAPI y la consola de órdenes | leído (en parte) | leído |
| M-15 | Perfiles | `services/ProfileService.*` | Perfiles integrados (por defecto y Gledopto) y hasta 8 de usuario; aplica la configuración al driver en caliente | leído (en parte) | leído |
| M-16 | Almacenamiento | `services/StorageService.*` | Carga y guarda en LittleFS; lee los formatos antiguos | leído (en parte) | leído |
| M-17 | Sincronización | `services/SyncService.*` | DDP, E1.31, clúster, reloj de fase y render externo | leído (en parte) | leído |
| M-18 | Audio | `services/AudioService.*` | Lectura I2S, RMS en CA del canal par, AGC y beat | deducido | sin leer |
| M-19 | Optimizador de tensión | `services/VoltageOptimizer.*` | Caída de tensión, temperatura y atenuación inteligente. **Nadie lo instancia** | leído | leído |
| M-20 | Servicios restantes | `services/{PersistenceScheduler,EffectPersistence,UserPalette,Wifi,Watchdog,RenderMetrics,LanguageManager}*`, `core/{PaletteRegistry,HardwareInfo,ReleaseInfo,ColorUtils}*` | Guardado diferido, efecto de arranque y secuencias, paletas, Wi-Fi, watchdog, métricas, i18n y metadatos | deducido | sin leer (HardwareInfo leído) |
| M-21 | Interfaz web | `data/ui/*`, HTML embebido en `ApiService.cpp` | Panel `home` y páginas de configuración | deducido | sin leer |
| M-22 | Build y perfiles | `platformio.ini`, `core/BuildProfile.h` | Entornos por placa y backend, y macros `DUX_*` | leído | entendido |

## Funcionalidades

| ID | Funcionalidad (comportamiento observable) | Dónde | Certeza | Evidencia |
|---|---|---|---|---|
| F-1 | Render a unos 62 FPS: en cada ciclo, o pinta el frame externo (si hay streaming activo) o el efecto local | `main.cpp:116-133` | leído | `vTaskDelayUntil` de 16 ms; 62 FPS medidos en `docs/IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md:49` |
| F-2 | 22 efectos seleccionables por clave o id; uno desconocido cae en `fixed` | `EffectManager.cpp:114-135`, `:322-330`; `EffectRegistry.cpp:13-58` | leído | — |
| F-3 | Al cambiar de efecto, transición fade o wipe de 0 a 1500 ms | `EffectManager.cpp:189-256` | leído | — |
| F-4 | Con `power=false`, en cada frame limpia la tira y llama a `show()` | `EffectManager.cpp:279-285` | leído | — |
| F-5 | El brillo se aplica dentro de cada efecto (`scaleColor`/`scaleColorFloat`), no en el driver | `EffectEngine.cpp:96-103`, `:250-256` | leído | El driver no tiene brillo global |
| F-6 | En los efectos de audio, el color se multiplica por `reactiveGain()`, que va de 0,20 a 2,40 veces | `EffectEngine.cpp:84-94` | leído | Los parámetros `minGain`/`maxGain` se fuerzan a ≤0,20 y ≥2,40 |
| F-7 | Límite de potencia estático: escala = `maxTotalCurrentmA / (LEDs × mA por LED)`, entre 0,02 y 1, calculada al configurar y aplicada a cada color que entra al driver | `LedDriver.cpp:132-139`, `:268-283` | leído | No depende del contenido del frame |
| F-8 | Hasta 4 salidas LED con pin, número de LEDs (1 a 1500), tipo y orden de color | `Config.h:125-133`, `Config.cpp:567-676` | leído | — |
| F-9 | Cambiar el GPIO por API reconfigura el driver en caliente (con el mutex de CoreState) y sincroniza el perfil por defecto | `ApiService.cpp:1380-1425`, `ProfileService.cpp:150-167` | leído | — |
| F-10 | `PATCH /state` valida antes de aplicar: un tipo o un rango no válido da 400 `invalid_parameter` sin cambios parciales | `CoreState.cpp:169-248`, `ApiService.cpp:1257-1291` | leído | Probado en placa según la entrada «F2 - Pruebas de paridad con `home` completadas (2026-11-07)» de `doc/decisiones-arquitectura.md` |
| F-11 | Las mutaciones correctas devuelven `ok:true` y `updated`; los errores, `{"ok":false,"error":"<código>"}` | `ApiService.cpp:108-128` | leído | — |
| F-12 | `POST /config/all` valida las cinco secciones en candidatos y antepone la sección al código de error (`gpio_…`) | `ApiService.cpp:2133-2245` | leído | — |
| F-13 | Streaming DDP o E1.31 en modo cliente: se suspende el audio local y no se ejecuta el motor de efectos | `main.cpp:88-89`, `:124-129`; `SyncService.cpp:155-225`, `:651-654` | leído | — |
| F-14 | Al arrancar se aplican el perfil de arranque y el efecto de arranque | `main.cpp:151-153` | leído | — |
| F-15 | Watchdog de 5 s con reinicio automático y las dos tareas registradas | `main.cpp:144`, `:215-216` | leído | — |
| F-16 | `GET /metrics`: FPS, tiempo por frame, heap y pila del render | `ApiService.cpp:2256-2263`, `main.cpp:122`, `:130` | leído | — |
| F-17 | Perfil integrado Gledopto: salidas en GPIO 16, 4 y 2, y micrófono en 21, 5 y 26 | `ProfileService.cpp:25-54`, `:344-354` | leído | — |

## Flujos

### Flujo 1: un frame de un efecto visual (el camino del píxel)

```mermaid
sequenceDiagram
  participant RT as renderTask (núcleo 1)
  participant EM as EffectManager
  participant FX as Efecto visual
  participant CV as EffectCanvas1D (local)
  participant LD as LedDriver base
  participant NB as NeoPixelBus
  RT->>EM: renderFrame()
  EM->>EM: state.lock() (portMAX_DELAY)
  EM->>FX: renderFrame()
  FX->>CV: allocate(ledCount) → new uint32_t[n]
  FX->>CV: clear / setPixel / addPixel / fade / blur
  FX->>CV: flushToDriver()
  loop cada píxel
    CV->>LD: setPixelColor() [virtual]
    LD->>LD: applyPowerLimit() en float → frameColors_
    LD->>NB: setPixelColor() [virtual] → applyPowerLimit() otra vez
    NB->>NB: NeoOutputBase::setPixelColor() [virtual] → bus_
  end
  FX->>NB: show()  (1.er show)
  EM->>EM: applyTransitionFrame() → lee frameColors_ (ya limitado), mezcla, setPixelColor (vuelve a limitar), show() (2.º show)
  EM->>EM: unlock()
```

1. `renderTask` toma una instantánea del estado que solo usa la ruta externa (`main.cpp:123`). `EffectManager::renderFrame` bloquea el mutex de CoreState durante **todo** el render (`EffectManager.cpp:271-319`).
2. Al cambiar de efecto: se captura el frame (`captureCurrentFrame`, que lee `frameColors_`), se llama a `onDeactivate` y `driver.clear()` (sin `show`, por la carrera DMA que explica el comentario de `:301-307`), y después a `onActivate` (`:290-315`).
3. El efecto visual crea el lienzo en la pila, con su buffer en el heap y **en cada frame** (por ejemplo `EffectGradientMeteor.cpp:43-45`), pinta, aplica fade y blur sobre ese lienzo recién limpiado, lo vuelca y llama a `led.show()` (`:85`).
4. `LedDriver::setPixelColor` aplica el límite y lo guarda **ya limitado** en `frameColors_` (`LedDriver.cpp:185`, `:200`). `LedDriverNeoPixelBus::setPixelColor` calcula el límite otra vez desde el color de entrada y lo escribe en el bus (`LedDriverNeoPixelBus.cpp:391-400`).
5. Si hay una transición activa, `applyTransitionFrame` lee el `frameColors_` limitado del efecto nuevo, lo mezcla con el frame anterior (también limitado), lo vuelve a escribir con `setPixelColor` (que limita **otra vez**) y hace un segundo `show()` (`EffectManager.cpp:207-256`).

### Flujo 2: un frame de un efecto de audio

Igual que el flujo 1, pero sin lienzo: el efecto llama a `led.setPixelColor` por píxel con `scaleColorFloat(color, k × brillo)`. Ese `scaleColorFloat` multiplica por `reactiveGain()` (un `powf` por llamada) (`EffectAudioSpectrum.cpp:87`, `EffectEngine.cpp:250-256`, `:84-94`). Termina con `led.show()` (`EffectAudioSpectrum.cpp:212`).

### Flujo 3: `PATCH /api/v1/config/gpio`

1. `controlTask` → `ApiService::handle()` → `handleHttpGpioRoute()` (`ApiService.cpp:1380`).
2. `GpioConfig::applyPatchJson`: copia en un candidato, parchea campo a campo e **ignora en silencio** los valores fuera del rango del tipo (`setInt8IfPresent` solo admite de −1 a 127 en `Config.cpp:179-190`; `setUInt16IfPresent`, de 0 a 65535 en `:192-203`) y después llama a `validate()` (`Config.cpp:678-762`).
3. Si hay error: 400 `{"ok":false,"error":"invalid_pin_output_0"}` y similares (`ApiService.cpp:1397-1399`).
4. Si cambió: guardado diferido, `syncDefaultProfileFromActiveConfig` y `applyActiveConfig()` con `lock → configure → begin → unlock` (`ProfileService.cpp:150-159`).

### Flujo 4: carga de la configuración al arrancar

`StorageService::loadConfig` lee `/config.json` y, por sección (network, gpio, microphone, general y sync), aplica el parche sobre `defaults()`. **Si la validación falla, la sección entera se queda con los valores por defecto** y se avisa por Serial con `[storage] config.json <sección> error: <código>` (`StorageService.cpp:138-213`). El archivo no se reescribe en ese momento: el contenido inválido sigue en disco hasta el siguiente guardado, que lo sustituye por los valores por defecto (deducido de `StorageService.cpp:215` y `:99`). Si el JSON no se puede leer, todo vuelve a los valores por defecto y se guarda en el acto (`:127-136`). La migración desde los archivos antiguos ignora los errores de validación (`:230`, `:235`, `:240`, `:256`).

Los perfiles de usuario pasan por `profileFromJson`. Si uno no valida, **se descarta ese perfil** (no se sustituye por los valores por defecto) y se avisa con `[profiles] skipping '<id>': gpio_<código>` (`ProfileService.cpp:73-77`, `:382-387`).

### Flujo 5: streaming externo (cliente)

`SyncService::renderExternalFrame` se ejecuta en `renderTask` **sin el mutex de CoreState**, solo con `frameMutex_` (2 ms). Limpia el driver, aplica el brillo de la instantánea con `scaleRgb`, escribe cada píxel y hace un `show()` (`SyncService.cpp:163-225`).

## Datos y estado

- **CoreState** (`CoreState.h:14-41`). Lo escriben la API (control), `AudioService` (audioLevel, beat y pico, con un `lock` de 1 ms y descarte si no consigue el mutex: `AudioService.cpp:75`, `:194`, `:297`), el clúster (`SyncService.cpp:688`) y el arranque. El render lo lee bajo el mutex. `reactiveToAudio` no se escribe desde fuera: sale de `EffectRegistry::usesAudio(effectId)` (`CoreState.cpp:384`).
- **GpioConfig**. Una instancia global (`main.cpp:34`) que comparten la API, los perfiles, el almacenamiento, el driver (copiada en `configure`) y `SyncService` (por referencia). Los valores por defecto salen de `BuildProfile::kLedPin` y `kLedCount` (`Config.cpp:510-520`).
- **LedDriver**. `outputs_[4]`, `frameColors_` (heap, uno por píxel lógico; una salida no direccionable cuenta como 1) y `powerLimitScale_` (`LedDriver.h:104-111`). NeoPixelBus guarda además `peakLedCounts_` para apagar los LEDs que sobran (`LedDriverNeoPixelBus.cpp:309-313`).
- **EffectManager**. `transitionPrevFrame` en el heap, al tamaño de los píxeles lógicos (`EffectManager.cpp:152-172`).
- **Formato de color interno:** `uint32_t 0x00RRGGBB`, sin canal W. Certeza: `leído` (todas las primitivas usan desplazamientos de 16, 8 y 0).
- **Configuración en disco:** `/config.json` con `network`, `gpio`, `microphone`, `general` y `sync` (`docs/wiki/Configuration-Schema.md`). En los perfiles, la sección general se llama `debug` (`ProfileService.cpp:83-86`).

## Contratos externos

- **Formato de error de la API:** `{"ok":false,"error":"<código>"}` en texto plano, sin escapar (`ApiService.cpp:123-128`). Este formato se mantiene; los avisos de G2 irán en un campo `warnings` aparte (decisión del usuario, 2026-11-28, P-5; todavía no existe en el código). Códigos de GPIO con índice: `invalid_pin_output_<i>`, `pin_input_only_output_<i>`, `invalid_led_count_output_<i>`, `invalid_led_type_output_<i>`, `invalid_digital_color_output_<i>`, `digital_led_count_must_be_1_output_<i>`, `invalid_color_order_output_<i>`, `duplicate_pin_outputs_<j>_<i>` y `too_many_outputs` (`Config.cpp:567-676`). En `/config/all` llevan delante `gpio_`, `network_`, `microphone_`, `general_` o `sync_` (`ApiService.cpp:2168-2209`), y en los perfiles también (`ProfileService.cpp:71-86`). El 404 no lleva `ok` (`ApiService.cpp:1248-1253`). No existe ningún canal de **avisos** (`warnings`) en las respuestas. Los consumidores conocidos son la interfaz embebida, `tools/test-api.py`, `tools/test-api.ps1` y la colección Postman.
- **Respuesta de mutación:** `{"ok":true,"updated":<bool>,"<sección>":{…}}` (`ApiService.cpp:1415-1420`).
- **Rangos de `/state`:** brillo 0–255, secciones 1–10, velocidad 1–100, nivel 1–10, transición 0–1500 ms, estilo `fade|wipe` (`CoreState.cpp:169-248`; OpenAPI en `ApiService.cpp:2266-2298`).
- **Pines:** pin LED por placa (`platformio.ini:35`, `:50`, `:65`); micrófono Gledopto en 21, 5 y 26 (`Config.cpp:38-40`); pines reservados del perfil Gledopto para el micrófono: 1, 2, 4 y 16 (`Config.cpp:295-297`).
- **Temporización de la señal:** NeoPixelBus siempre con `NeoEsp32Rmt<n>800KbpsMethod` (`LedDriverNeoPixelBus.cpp:198-231`). FastLED asigna `tm1814` al chipset `TM1812` (`LedDriverFastLed.cpp:72-73`).
- **UDP:** DDP 4048 (tipos 0x00, 0x01 y 0x0B), E1.31 5568 y clúster 21324 (`Config.h:73-77`; entrada «Compatibilidad DDP para streaming en tiempo real desde LedFx (2026-11-07)» de `doc/decisiones-arquitectura.md`).

### Documentación existente frente al código

| Documento | Dice | El código | Evidencia |
|---|---|---|---|
| `docs/wiki/API-v1.md:25-26` | «Los valores fuera de rango no se recortan… y no producen cambios parciales» | Es cierto en `/state`. En `/config/gpio` y en las demás configuraciones, un valor fuera del rango del tipo (pin 200, ledCount 70000) **se ignora en silencio** y la respuesta es `ok:true, updated:false` | `Config.cpp:179-203` |
| `docs/wiki/API-v1.md:168` y `FAQ.md:19` | «Los comandos Serial son equivalentes 1:1 a los HTTP» | `PATCH /api/v1/state` por Serial no devuelve errores de validación: llama a `applyPatchJson(payload)` sin `error` y responde `updated:false` | `ApiService.cpp:267-285` |
| `README.md:48` | «Corrección de caída de voltaje por software», «escalado automático si la escena sobrepasa el límite» | `VoltageOptimizer` no se instancia en ningún sitio. El límite de potencia es una escala fija calculada al configurar, no según la escena | `main.cpp:31-51`; `LedDriver.cpp:132-139` |
| `README.md:91` («Espectro de frecuencias») y `Architecture.md:28` («pipeline I2S y FFT») | Hay FFT | No hay FFT: `fftSize` se valida pero no se usa; las bandas salen de `audioLevel` y `audioPeakHold`. La discrepancia se mantiene a propósito: si se hace la FFT está pendiente de valorar (usuario, 2026-11-28) | `EffectAudioSpectrum.cpp:108-135`; no hay FFT en `AudioService.cpp` |
| `README.md:209` | Usa `ESPAsyncWebServer` | El servidor es el `WebServer` síncrono de Arduino, atendido en `controlTask` | `ApiService.cpp:204`, `:246`; `platformio.ini:15-18` |
| `docs/wiki/Architecture.md:3`, `API-v1.md:3`, `Configuration-Schema.md:3` | Versión v0.6.3-alpha | Firmware en 1.0.0-beta1 | `platformio.ini:37` |
| `IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md:120` | Primitivas F2 «con canvas virtual apoyado en LedDriver» | Las primitivas sobre el driver (`EffectEngine::fadeToBlackBy`, `blur1D`, `addPixelSaturated`, `fillOutput`, `getPixel`) existen pero **ningún efecto las usa**. Los visuales usan un `EffectCanvas1D` local por frame | `EffectEngine.cpp:281-364`; grep sin usos en `effects/*/` |
| `IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md:77`, `:88` | Pendiente: «show final una sola vez por frame» | Sigue pendiente: hay doble `show()` durante la transición | `EffectManager.cpp:255` |
| `CORE_FULL_BUILD_PLAN.md:279-290` | Forma de error recomendada `{ok:false, error:{code, field, message}}` | Se implementó con `error` como texto plano | `ApiService.cpp:123-128` |
| `GPIO-Profiles.md:59` | «Al aplicar un perfil, el driver se reconfigura en caliente» | Cierto, con el mutex de CoreState. Pero el render externo (streaming) escribe en el driver sin ese mutex | `ProfileService.cpp:150-159`; `SyncService.cpp:163-225` |

## Reglas implícitas

| ID | Regla | Dónde | Certeza | Evidencia |
|---|---|---|---|---|
| R-1 | Pin válido de −1 a 48 en **todas** las placas; −1 es «sin pin» | `Config.cpp:230-231`, `:634` | leído | — |
| R-2 | Los pines 34, 35, 36 y 39 se rechazan como salida en todas las placas (`isInputOnlyGpio`), y en el micrófono como reloj | `Config.cpp:270-272`, `:638`, `:432` | leído | En el S3 son GPIO de entrada y salida, y se rechazan igual |
| R-3 | Los pines repetidos solo se comprueban entre salidas LED; los del micrófono, solo entre sí; `temperatureSensorPin` no se valida | `Config.cpp:666-672`, `:282-293`, `:417` | leído | En `esp32dev`, el LED por defecto (GPIO 5) coincide con el WS del micrófono por defecto (GPIO 5) y no se detecta |
| R-4 | No se comprueban los pines de flash, USB ni arranque | `Config.cpp:567-676` | leído | — |
| R-5 | `kMaxLedOutputs = 4` en todas las placas; en el C3, las salidas 2 y 3 se aceptan pero NeoPixelBus no crea bus (`nullptr`) y no avisa | `Config.h:125`; `LedDriverNeoPixelBus.cpp:204-209`, `:315-317` | leído | — |
| R-6 | No hay presupuesto total de LEDs: 4 × 1500 es válido | `Config.cpp:228-229`, `:642` | leído | — |
| R-7 | Un valor fuera del rango del tipo C se ignora sin error (ver «Documentación frente al código») | `Config.cpp:156-216` | leído | — |
| R-8 | En un parche `outputs` con N elementos, `outputCount = min(N, 4)`; los huecos `null` conservan la salida anterior; las salidas nuevas heredan lo que hubiera en el array (de partida, pin −1, 1 LED, `ws2812b`, `GRB`) | `Config.cpp:691-707`, `Config.h:127-133` | leído | — |
| R-9 | `reactiveGain` ignora sus parámetros: mínimo = min(minGain, 0,20) y máximo = max(maxGain, 2,40), con curva `audio^0,55`. Con los parámetros por defecto (0,30 y 1,30) da 0,20 en silencio y 2,40 en el pico | `EffectEngine.cpp:84-94`, `EffectEngine.h:42` | leído | — |
| R-10 | `scaleColor` y `scaleColorFloat` limitan la ganancia a 1,0 **después** de multiplicar brillo × reactiveGain: con audio, el resultado puede superar hasta 2,4 veces el brillo elegido (con 100 % como techo) | `EffectEngine.cpp:98`, `:251` | leído | Con brillo 128 y audio en el pico, la ganancia llega a 1,0 |
| R-11 | Gamma 2,2 en una tabla (`gammaLut`, con `powf` en la primera llamada) que **nunca se usa** | `EffectEngine.cpp:26-37`, `:271-279` | leído | grep: no hay llamadas a `applyGamma` |
| R-12 | `effectIntervalMs`: de 1200 a 40 ms según la velocidad; el audio lo acelera hasta 3 veces; mínimo 20 ms | `EffectEngine.cpp:140-151` | leído | — |
| R-13 | El reloj sincronizado converge a 0,35 s por segundo | `EffectEngine.cpp:58` | leído | — |
| R-14 | Transición: máximo 1500 ms; estilo 0 = fade (lerp con `t256`) y 1 = wipe por índice global de píxel lógico | `EffectManager.cpp:53`, `:191-192`, `:220-251` | leído | — |
| R-15 | El color de una salida no direccionable con lienzo es el píxel central (`pixels_[n/2]`) | `EffectCanvas1D.cpp:144-148` | leído | — |
| R-16 | RGBW: siempre W=0 | `LedDriverNeoPixelBus.cpp:74-78` | leído | (E6, fuera de alcance) |
| R-17 | En el backend NeoPixelBus no hay salida `digital`: `createNeoOutput` devuelve `nullptr` y la salida no hace nada | `LedDriverNeoPixelBus.cpp:241-244` | leído | Los entornos `esp32dev`, `esp32s3` y `esp32c3supermini` usan NeoPixelBus |
| R-18 | Perfil de micrófono Gledopto: al parchear fuerza siempre los pines 21, 5 y 26 | `Config.cpp:488-490` | leído | — |
| R-19 | Una sección de `/config.json` que no valida se sustituye **entera** por sus valores por defecto al arrancar, con aviso solo por Serial (`[storage] config.json <sección> error: …`). Basta una salida inválida para perder las cuatro | `StorageService.cpp:138-213` | leído | Es el comportamiento que el usuario quiere mantener (P-2) |
| R-20 | Al encender, el estado por defecto es: brillo 128, efecto 0, 3 secciones, velocidad 10, nivel 5 y colores `FF4D00`/`FFD400`/`00B8D9` | `CoreState.h:15-29` | leído | — |
| R-21 | Un perfil de usuario que no valida al cargar se descarta (no se sustituye por los valores por defecto), con aviso `[profiles] skipping …` | `ProfileService.cpp:382-387` | leído | Si era el perfil de arranque, `loadDefaultProfileId` vuelve al perfil por defecto (`:411-413`) |
| R-22 | El perfil integrado Gledopto se crea en todas las placas, sin condición de compilación | `ProfileService.cpp:344-354` | leído | El usuario quiere que solo exista en ESP32 (P-2) |

## Decisiones deducidas

| ID | Qué parece decidido | Porqué probable | Certeza |
|---|---|---|---|
| D-1 | El mutex de CoreState hace también de mutex del driver LED | Es el comentario de `ProfileService.cpp:151-154`: carreras sobre NeoPixelBus que encendían píxeles al azar | deducido |
| D-2 | Lienzo local por frame en lugar de persistente | `IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md:183-185`: en TripleChase se quitó el posprocesado acumulativo para evitar «LEDs aparentemente fijos». Puede que se generalizara a los 13 efectos al crear `EffectCanvas1D` (CHANGELOG 0.6.7). El usuario no ha dicho por qué se hizo (P-3 responde lo que quiere a partir de ahora, no el origen). Sigue sin saberse si el artefacto está resuelto | supuesto |
| D-3 | El límite de potencia es una escala fija y conservadora (como si todos los LEDs estuvieran a blanco total), no una estimación por frame | `LedDriver.cpp:132-139` | deducido |
| D-4 | Una sola macro de backend por compilación; FastLED limitado a un pin fijo por las plantillas de `addLeds<…, PIN>` | `LedDriverFastLed.cpp:19-37` (el pin tiene que ser constante al compilar) | deducido |
| D-5 | El audio local se suspende en todo modo cliente con fuente activa, también en `cluster_sync` (que no trae píxeles), así que los efectos de audio de un cliente de clúster se quedan sin audio | `SyncService.cpp:155-157`, `main.cpp:88-89` | deducido |
| D-6 | `VoltageOptimizer` y sus campos de configuración se dejaron preparados para el futuro, sin conectar | No tiene usos y `readTemperature_` es un TODO (`VoltageOptimizer.cpp:201-213`) | supuesto |
| D-7 | La API devuelve la configuración de red completa, con la contraseña Wi-Fi en claro | Lo ha confirmado el usuario: es por diseño (2026-11-28, decisión sobre un hallazgo fuera de alcance) | confirmado |

## Zonas frágiles

| ID | Zona | Riesgo | Dónde |
|---|---|---|---|
| Z-1 | `EffectCanvas1D::addPixel` | **Error aparente:** convierte a `uint8_t` la suma **antes** de `min(255)`, así que 200 + 100 = 300 se queda en 44 (300 mod 256). Afecta a GradientMeteor y ScanningPulse, los que usan `addPixel`. Sin pruebas | `EffectCanvas1D.cpp:89-91` |
| Z-2 | `EffectCanvas1D::blur` | **Asimétrico:** primero mezcla con el vecino anterior y después con el siguiente, con pesos centro/lado invertidos. Con blur=128, los pesos efectivos son anterior 8128, centro 16129 y siguiente 12224 (sobre 36481). La luz se desplaza hacia **índices menores**: «hacia la derecha» solo si el índice 0 está a la derecha. Además hace un `new` por llamada. Sin pruebas | `EffectCanvas1D.cpp:110-137` |
| Z-3 | Lienzo local por frame en los 13 efectos visuales | `new`/`delete` del buffer por salida y por frame (y otro en cada `blur`): fragmentación del heap en el render. `fadeToBlackBy` y `blur` solo actúan sobre el frame actual, así que no hay estelas entre frames. **Aunque el lienzo sea persistente**, GradientMeteor (`:45`) y TripleChase (`:49`) llaman a `clear()` en cada frame y seguirían sin estela. Decisión del usuario (P-3): las estelas vuelven en GradientMeteor, ScanningPulse y TripleChase. Lo que hay hoy frente a eso: GradientMeteor pinta en cada frame toda la cola (`tailLen`, `:51-69`) y atenúa una vez por frame (unos 16 ms), no por tiempo; ScanningPulse no tiene `fadeToBlackBy` (solo `blur`, `EffectScanningPulse.cpp:69`); TripleChase compone cada píxel desde el fondo (`:54`), así que un fade sin `clear` no deja estela si el fondo sigue pintándose en todos los píxeles | `effects/visual-only/*.cpp` (por ejemplo `EffectGradientMeteor.cpp:43-45`, `EffectTripleChase.cpp:47-49`) |
| Z-4 | Camino de píxel y `show()` | Tres copias por píxel (lienzo → `frameColors_` → bus), tres llamadas virtuales por píxel (`driver.setPixelColor`, `supportsPerPixelColor` dentro de la base y `NeoOutputBase::setPixelColor`) y el límite calculado dos veces en coma flotante. `show()` en cada frame aunque nada cambie (también con `power=false`). El `frameColors_` guarda el color **ya limitado**, y quien lo relee lo limita otra vez | `EffectCanvas1D.cpp:150-152`; `LedDriver.cpp:180-201`; `LedDriverNeoPixelBus.cpp:391-400`; `EffectManager.cpp:279-283` |
| Z-5 | Transiciones | Doble `show()` por frame durante la transición (el del efecto y `EffectManager.cpp:255`). Con el límite de potencia activo, origen y destino se leen ya limitados y se vuelven a limitar: el brillo cae a escala² durante la transición y salta al acabar. `applyTransitionFrame` no comprueba `transitionPrevFrameSize`: si cambia la configuración GPIO a mitad de la transición, puede leer fuera del buffer | `EffectManager.cpp:174-256` |
| Z-6 | Gamma | `applyGamma` existe y no se llama. Activarla cambia todos los colores visibles (también los de la paleta y del streaming si se aplica en el driver) | `EffectEngine.cpp:271-279` |
| Z-7 | Ganancia de audio | R-9 y R-10: supera el brillo elegido y los parámetros no sirven para nada. Además hay doble modulación: muchos efectos de audio ya multiplican por `audio01` y `scaleColorFloat` vuelve a aplicar `reactiveGain`. Un `powf` por píxel en los efectos de audio. Decisión del usuario (P-4): el tope es el brillo elegido y la reactividad solo atenúa por debajo. Ojo: aunque `reactiveGain` quede en 1,0 como máximo, varios efectos multiplican antes por factores mayores que 1 (por ejemplo `1.0f + 0.35f * audio01` en `EffectStellarTwinkle.cpp:87`, `+ 0.35f * audio01` en `EffectBouncingPhysics.cpp:61` y `EffectTrigRibbon.cpp:63`) y seguirían superando el brillo; el tope tiene que aplicarse después de todos esos factores | `EffectEngine.cpp:84-103`, `:250-256`; por ejemplo `EffectTrigRibbon.cpp:62-63` |
| Z-8 | AudioSpectrum con 4 salidas | En el modo A, el bucle se corta en `bandIdx < 3`: la cuarta salida no se pinta nunca y se queda como la dejó `driver.clear()` al activar el efecto (apagada) | `EffectAudioSpectrum.cpp:159-179`; `EffectManager.cpp:308` |
| Z-9 | Validación de pines | R-1 a R-6. Endurecerla afecta a la configuración guardada y a los perfiles: al arrancar, una sección gpio que ya no valide vuelve **entera** a los valores por defecto con un aviso solo por Serial (R-19), y un perfil de usuario que no valide se descarta (R-21). El usuario acepta ese comportamiento (P-2), así que una tira que hoy funcione puede apagarse tras actualizar sin que la interfaz lo muestre. El perfil integrado Gledopto (pines 16, 4, 2 y micrófono 21, 5, 26) es de ESP32 clásico, se ofrece también en C3 y S3 (R-22) y no pasa por `validate()`. C3 y S3 no se prueban en placa (P-1), así que las tablas de pines de esas placas no se pueden comprobar con hardware | `Config.cpp:567-676`; `StorageService.cpp:138-213`; `ProfileService.cpp:25-54`, `:73-77`, `:344-354`, `:382-387` |
| Z-10 | Formato de errores de la API | Es texto plano sin escapar, con prefijos e índices dentro del código. Lo consumen la interfaz, `test-api.py`/`.ps1` y Postman. No hay canal de avisos (G2 lo necesita) | `ApiService.cpp:123-128`, `:2168-2209` |
| Z-11 | Concurrencia del render externo | `SyncService::renderExternalFrame` escribe en el driver sin el mutex de CoreState, mientras `applyActiveConfig` reconfigura el driver con ese mutex: hay carrera si cambia el GPIO o un perfil durante el streaming. **Riesgo aceptado** por el usuario (2026-11-28): no se corrige porque en el uso real el streaming no coincide con una reconfiguración. Queda documentado; quien cambie la reconfiguración en caliente o el render externo tiene que tenerlo en cuenta | `SyncService.cpp:163-225`; `ProfileService.cpp:150-159` |
| Z-12 | Mutex de render no recursivo, retenido durante todo el frame | Si un efecto llamara a `state().snapshot()`, `toJson()` o `applyPatchJson()` habría un **bloqueo mutuo** (con `portMAX_DELAY`). La API espera a que termine el frame. El audio descarta su actualización si no obtiene el mutex en 1 ms | `EffectManager.cpp:271`; `CoreState.cpp:267-287`; `AudioService.cpp:75` |
| Z-13 | Comprobación de `nullptr` tras `new` | Puede que con la configuración del núcleo Arduino-ESP32 `new` aborte en lugar de devolver `nullptr`; en ese caso las comprobaciones no sirven | `EffectCanvas1D.cpp:52-55`, `:115-118`; `LedDriver.cpp:126-129`; `EffectManager.cpp:164-168` (certeza `supuesto`, ver C-11) |
| Z-14 | Código aparentemente muerto | `VoltageOptimizer` (sin instanciar); las primitivas de `EffectEngine` sobre el driver (sin usos); `fftSize` y `smartDimming`/`voltageSag`/`thermal` (se validan y no tienen efecto) | `services/VoltageOptimizer.*`; `EffectEngine.cpp:281-364` |
| Z-15 | Contraseña Wi-Fi en la API | `GET /config/network` (y la orden Serial) devuelve `wifi.connection.password` en claro. **Es así por diseño** y no es un defecto (decisión del usuario, 2026-11-28; ver D-7). Sigue siendo zona frágil solo en un sentido: cualquier cambio que la oculte rompe a los clientes que la leen | `Config.cpp:870-872`; `ApiService.cpp:1296-1298`, `:287-289` |
| Z-16 | Tareas en el ESP32-C3 (un solo núcleo) | `renderTask` se fija al núcleo 1 con `xTaskCreatePinnedToCore(...,1)`. No se ha comprobado si en el C3 se crea (ignorando el núcleo) o falla y cae en `loop()` | `main.cpp:204-221` (certeza `supuesto`, ver C-12) |
| Z-17 | Entorno `esp32c3supermini_fastled` y `_digital` | `build_unflags = -D DUX_LED_BACKEND=1` y además vuelve a incluir los flags del entorno base (que traen `=1`) y `=2`: puede haber una redefinición o una macro inesperada | `platformio.ini:74-95` (certeza `supuesto`, ver C-13) |
| Z-19 | Streaming y tabla de salida (R1, E4) | El render externo usa el mismo `LedDriver::setPixelColor` que los efectos y aplica el brillo **antes** de llegar al driver (`scaleRgb`, `SyncService.cpp:204`, `:218`). Decisión del usuario (P-6): el streaming no lleva gamma, y el brillo se aplica después de la gamma, en la tabla de salida. Si la tabla de R1 se pone en el driver o en `show()` para todo, el streaming recibiría gamma y el brillo dos veces. Tiene que haber dos caminos (con tabla y sin tabla) o que el streaming entre por debajo de la tabla | `SyncService.cpp:163-225`; `LedDriver.cpp:180-201` |
| Z-20 | Mediciones de R2 en el C3 | R2 se justifica por el C3 (sin unidad de coma flotante), pero el C3 no se prueba en placa (P-1): la ganancia no se puede medir con `/metrics` en esa placa | `docs/DUXMAN LED — Propuestas de efectos y GPIO.md:29`, `:56` |
| Z-18 | Sin pruebas unitarias | `firmware/test/` solo tiene un README; no hay entorno `native`. Solo existen las pruebas de API contra la placa (`tools/test-api.py`) | `firmware/test/README.md`; `platformio.ini` |

### Contraste con las propuestas aprobadas

Propuestas de `docs/DUXMAN LED — Propuestas de efectos y GPIO.md` (leídas sobre `e41677b`; el código de `firmware/` no cambia hasta `b36faff`).

| Prop. | Lo que afirma | Veredicto | Evidencia y matiz |
|---|---|---|---|
| E1 | 13 efectos crean el lienzo en cada frame; `fadeToBlackBy`/`blur` actúan sobre un lienzo vacío y solo atenúan | **Confirmado, con matiz** | Son 13 (todos los de `visual-only`). El lienzo no está vacío: lleva el fondo y el frame actual, y se atenúa sin memoria entre frames. Para que vuelvan las estelas no basta con persistir: GradientMeteor y TripleChase hacen `clear()` en cada frame (Z-3). En TripleChase se quitó la acumulación a propósito por un artefacto (D-2, P-3) |
| E2 | `addPixel`: 200 + 100 da 44 | **Confirmado** | `EffectCanvas1D.cpp:89-91` (Z-1). Afecta a GradientMeteor (`:67`) y ScanningPulse (`:65`) |
| E3 | `blur` desplaza la luz hacia la derecha | **Confirmado el desplazamiento; el sentido depende del montaje** | Asimétrico hacia índices menores (Z-2) |
| E4 | `applyGamma` existe y no se llama | **Confirmado** | `EffectEngine.cpp:271`; sin llamadas |
| E5 | `reactiveGain` no respeta sus parámetros y supera el brillo | **Confirmado, con matiz** | R-9 y R-10. Con un brillo bajo **no** llega al 100 %: llega a 2,4 veces el brillo (con brillo 50: 47 %). Llega al 100 % con brillo ≥ 107 |
| E7 | Transiciones: el frame se guarda ya limitado y hay dos `show()` | **Confirmado** | Z-5. La bajada de brillo solo ocurre con `powerLimitEnabled` y escala < 1 (deducido) |
| E8 | AudioSpectrum: la cuarta salida queda apagada | **Confirmado** | Z-8 |
| R1 | 3 copias, 3 llamadas virtuales y 2 límites en coma flotante por píxel | **Confirmado** | Z-4. Los dos límites se calculan cada uno desde el color original (mismo resultado, coste doble); el límite **compuesto** solo aparece al releer `frameColors_` (transiciones) |
| R2 | `sinf`/`powf` por píxel en Lava Flow, Polar Ice, Trig Ribbon… | **Confirmado** | `EffectLavaFlow.cpp:48-49`, `EffectPolarIce.cpp:48-49`, `EffectTrigRibbon.cpp:50-51`, `EffectStellarTwinkle.cpp:76`, `EffectRandomColorPop.cpp:79`. Sin medir en el C3 |
| R3 | `scaleColorFloat(background)` dentro del bucle «incluye un powf» | **Confirmado solo en los efectos de audio** | En los visuales, `reactiveToAudio=false` y `reactiveGain` devuelve 1,0 sin `powf` (`EffectEngine.cpp:85-87`). Ejemplos dentro del bucle: `EffectTripleChase.cpp:54` (visual, sin powf) y `EffectTrigRibbon.cpp:62`, `EffectStellarTwinkle.cpp:81`, `EffectAudioNeonEq.cpp:118` (de audio, con powf) |
| R4 | `show()` aunque el frame no cambie | **Confirmado** | Por ejemplo `EffectFixed.cpp:49`, `EffectManager.cpp:282`. No existe un modo «pausa» (es F5 del roadmap) |
| R5 | Memoria reservada en el render y `nullptr` tras `new` inútil | **Primera parte confirmada; segunda, supuesta** | Z-3 y Z-13 |
| G1 | Se acepta de −1 a 48 en todas las placas y el S3 rechaza pines válidos | **Confirmado** | R-1 y R-2. Matiz: en los módulos S3 con PSRAM octal, los GPIO 35–37 están ocupados, así que «permitir 34–39 en S3» depende del módulo (P-8) |
| G2 | Avisar de los pines de arranque | **Sin aviso hoy (confirmado)** | No hay canal de avisos (Z-10). Matiz: con la lista propuesta, la configuración **por defecto** del C3 (GPIO 8) y el perfil Gledopto (GPIO 2) avisarían. El ESP32 tiene además GPIO 5 como pin de arranque, que no está en la lista y es el pin por defecto de `esp32dev` (P-9) |
| G3 | Solo se detectan pines repetidos entre salidas LED | **Confirmado** | R-3 |
| G4 | El C3 acepta las salidas 3 y 4 sin encenderlas; no hay presupuesto de LEDs | **Confirmado** | R-5 y R-6 |
| G6 | No hay opciones por salida | **Confirmado** | `LedOutput` solo tiene id, pin, ledCount, ledType y colorOrder (`Config.h:127-133`) |

## Preguntas abiertas

| ID | Pregunta | Por qué importa | Bloquea | Respuesta |
|---|---|---|---|---|
| P-1 | ¿La finalidad es la de «Finalidad» (controlador autónomo para tus montajes y los de otros usuarios, con LedFx y clúster)? ¿En qué placas lo usas de verdad: C3 SuperMini, ESP32 DevKit, Gledopto GL-C-017WL-D, S3 (¿con PSRAM octal?)? | Fija qué placas tienen que seguir funcionando igual y cuáles dan las tablas de pines de G1 a G4 | Finalidad, G1, G4, M-22 | 2026-11-28: finalidad confirmada (controlador autónomo con efectos, audio, LedFx y clúster). La única placa real de uso y prueba es la ESP32 DevKit; C3, S3 y Gledopto no se prueban en placa |
| P-2 | Cuando la validación nueva (G1 a G4) rechace una configuración **ya guardada** o un perfil de usuario, ¿qué debe pasar al arrancar? Hoy la sección gpio vuelve en silencio a los valores por defecto (R-19) y el perfil no carga. Opciones: (a) igual que hoy; (b) cargarla y marcarla con aviso; (c) migrarla quitando las salidas inválidas. ¿Y el perfil integrado Gledopto (solo ESP32 clásico): se oculta en C3 y S3, o se deja con aviso? | Un endurecimiento puede apagar tiras que hoy funcionan tras actualizar el firmware | Z-9, G1–G4 | 2026-11-28: si una configuración o un perfil no valida al arrancar, vuelve a los valores por defecto con aviso por Serial. El perfil Gledopto solo en ESP32; en C3 y S3, perfil neutro por defecto. Nota: para `/config.json` es lo que ya hace hoy (R-19); un perfil de usuario hoy se descarta en lugar de volver a los valores por defecto (R-21) |
| P-3 | Estelas y E1: en el roadmap, TripleChase dejó la acumulación entre frames por «LEDs aparentemente fijos» y GradientMeteor limpia el lienzo en cada frame. ¿Qué efectos deben tener estela con E1: solo GradientMeteor, también TripleChase y ScanningPulse? ¿Se resolvió aquel artefacto o sigue siendo un riesgo? | Con solo hacer el lienzo persistente las estelas no vuelven, y el artefacto puede reaparecer | E1, Z-3, D-2 | 2026-11-28: las estelas se recuperan en GradientMeteor, ScanningPulse y TripleChase. GradientMeteor se queda solo con la cabeza y la estela sale de la atenuación por tiempo (25 ms por paso). No se dijo si el artefacto antiguo de TripleChase está resuelto (D-2 sigue `supuesto`) |
| P-4 | Ganancia de audio (E5): hoy va de 0,20 veces el brillo en silencio a 2,4 en el pico. ¿Lo que quieres es que el pico sea exactamente el brillo elegido y el silencio un mínimo (¿0,30, que es el parámetro declarado?)? ¿Se mantiene la doble modulación (el efecto con `audio01` y además `reactiveGain`)? | Cambia lo que se ve en todos los efectos de audio | E5, Z-7 | 2026-11-28: el tope de la ganancia es el brillo elegido; la reactividad solo atenúa por debajo. No se fijó el mínimo en silencio ni qué hacer con la doble modulación |
| P-5 | Formato de errores para G1 a G4: hoy es `{"ok":false,"error":"invalid_pin_output_0"}`, con prefijos `gpio_` en `/config/all` y en los perfiles, y sin avisos. ¿Se mantiene el texto plano y se añade un `warnings` aparte (compatible), o se pasa a `{code, field, message}` como en `CORE_FULL_BUILD_PLAN.md` §5 (rompe la interfaz, `test-api.py` y Postman)? | El formato es un contrato con clientes externos | Z-10, G1–G3 | 2026-11-28: el formato de error sigue siendo `{ok:false, error:"<código>"}`, con un campo `warnings` aparte |
| P-6 | ¿El límite de potencia debe seguir siendo una escala fija del peor caso, o pasar a una estimación por frame con R1? ¿La gamma (E4) se aplica también al streaming DDP/E1.31, que LedFx suele mandar ya corregido? | Fija dónde va la tabla de R1 y si el streaming cambia de aspecto | R1, E4, F-13 | 2026-11-28: el streaming no lleva gamma. El brillo se aplica después de la gamma, en la tabla de salida. La parte del límite de potencia queda sin responder y pasa a P-10 |
| P-10 | (Siguiente ronda) El límite de potencia (hoy una escala fija del peor caso, D-3): ¿se mantiene igual dentro de la tabla de R1 o pasa a una estimación por frame? ¿El streaming recibe el límite (hoy sí) aunque no reciba la gamma? | Fija qué entra en la tabla de salida y qué camino sigue el streaming (Z-19) | R1, Z-19 | |
| P-11 | (Siguiente ronda) E5: ¿cuál es el mínimo en silencio (hoy 0,20 del brillo; el parámetro declarado es 0,30)? ¿Se quitan los factores `audio01` mayores que 1 de cada efecto o basta con el tope final? | Define la curva completa de E5 | E5, Z-7 | |
| P-7 | (Siguiente ronda) `VoltageOptimizer`, `fftSize` y los campos `voltageSag`/`thermal`/`smartDimming` se aceptan y no hacen nada. ¿Se quedan así? (No es parte de las propuestas.) | Decide si G3 debe tratar `temperatureSensorPin` como un pin en uso | G3, Z-14 | |
| P-8 | (Siguiente ronda) En el S3, ¿permitir 34–39 siempre o según el módulo (PSRAM octal ocupa 35–37)? | G1 | G1 | |
| P-9 | (Siguiente ronda) Pines de arranque: ¿se añade el GPIO 5 del ESP32? ¿Se acepta que la configuración por defecto del C3 (GPIO 8) y el perfil Gledopto (GPIO 2) muestren aviso? | G2 | G2 | |

## Pruebas de caracterización

| ID | Comportamiento que fija | Zona | Cómo | Estado |
|---|---|---|---|---|
| C-1 | `addPixel`: entradas (200, 100) → 44 por canal hoy; tabla de sumas en los límites (0, 127, 128, 255) | Z-1 | Unitaria en un entorno `native` de PlatformIO con un stub mínimo de `Arduino.h` (`min`) y `LedDriver` | propuesta |
| C-2 | `blur(8, 32, 128, 255)` sobre un píxel aislado en el centro, en el borde 0 y en el borde n−1: salida exacta por índice | Z-2 | Unitaria `native` | propuesta |
| C-3 | `fadeToBlackBy` y `clear` del lienzo: valores exactos | Z-3 | Unitaria `native` | propuesta |
| C-4 | `reactiveGain` y `scaleColor`/`scaleColorFloat` con brillo {30, 50, 128, 255} × audio {0, 64, 128, 255} × reactivo {sí, no}: tabla de salida | Z-7 | Unitaria `native` con un `CoreState` de prueba (sin mutex) | propuesta |
| C-5 | Camino de píxel con un driver de prueba: número de `setPixelColor`, `show()` por frame, contenido de `frameColors_` con escala de potencia 1,0 y 0,5, en un frame normal y en uno de transición (fade y wipe) | Z-4, Z-5 | Unitaria `native` con un `LedDriver` de prueba que cuente las llamadas | propuesta |
| C-6 | AudioSpectrum con 1, 2, 3 y 4 salidas: qué salidas se escriben | Z-8 | Unitaria `native`, o en placa con 4 tiras | propuesta |
| C-7 | Matriz de validación de pines por placa: códigos HTTP y `error` de `PATCH /config/gpio` con los pines −1, 0, 2, 5, 6–11, 12–21, 26–32, 33–39, 45–48 y 49, en cada placa; además, con salidas 3 y 4 en el C3 y con 4 × 1500 LEDs | Z-9, Z-10 | API contra la `esp32dev` (ampliar `tools/test-api.py`) y guardar las respuestas como referencia. Para C3 y S3, que no se prueban en placa (P-1), una unitaria `native` de `GpioConfig::validate()` compilada con la macro de cada placa | propuesta |
| C-8 | Arranque con un `/config.json` y un `/profiles.json` en los límites (pines 34–39, pin del micrófono repetido con el LED): qué se carga y qué sale por Serial | Z-9 | Placa: subir el LittleFS preparado y capturar `log/device-monitor-*.log` | propuesta |
| C-9 | Todos los códigos de error actuales de `/config/gpio`, `/config/all`, `/profiles/save` y `/state`, con su forma exacta (instantánea JSON) | Z-10 | API (`tools/test-api.py`) | propuesta |
| C-10 | `/metrics` (frameTimeAvgUs) por efecto en la `esp32dev`, con 60 y 300 LEDs. En el C3 no se puede (Z-20) | Z-4, Z-20, R2 | Placa `esp32dev`, siguiendo `docs/baseline/HOW-TO-BASELINE.md` | propuesta |
| C-11 | Qué hace `new` sin memoria en este núcleo (aborta o devuelve `nullptr`) | Z-13 | Revisar `sdkconfig` o los flags de compilación (`CONFIG_COMPILER_CXX_EXCEPTIONS`), o una prueba en placa | propuesta |
| C-12 | En el C3, si arranca con tareas (`[rtos] tasks started`) o con `loop()` (`[rtos] task creation failed`) | Z-16 | Placa: mirar el log de arranque | descartada: el C3 no se prueba en placa (P-1) |
| C-13 | Qué valor de `DUX_LED_BACKEND` queda en `esp32c3supermini_fastled` y `_digital` | Z-17 | Compilar y revisar los avisos o `/api/v1/release` | propuesta |
| C-14 | Brillo del frame durante una transición con el límite activo: muestra de `frameColors_` al principio, a mitad y al final | Z-5 | Unitaria (C-5) o placa con `scheduleShowLog` | propuesta |
| C-15 | Arranque con un `/profiles.json` que tiene un perfil inválido, que además es el de arranque: hoy se descarta con `[profiles] skipping …` y se usa el perfil por defecto | Z-9, R-21 | Placa `esp32dev` con LittleFS preparado y el log de arranque | propuesta |
| C-16 | Frame DDP conocido (rampa de 0 a 255 por canal) con brillo 128 y 255: valores exactos en `frameColors_` y en el bus, para fijar que hoy el streaming no lleva gamma y se escala una sola vez | Z-19 | Unitaria `native` de `renderExternalFrame` con un driver de prueba, o placa con LedFx y `scheduleShowLog` | propuesta |

## Cómo trabajar con este código

- **Compilar** (`leído` en `README.md:117-128` y `platformio.ini`): `pio run -e esp32dev`, `pio run -e esp32c3supermini`, `pio run -e esp32s3`; con otro backend: `pio run -e esp32c3supermini_fastled`, `pio run -e esp32c3supermini_digital`. Según la «Incidencia de entorno» de la auditoría F0 (ahora en `docs/baseline/MEDIDAS-CORE-FULL-F0.md`), `pio` puede no estar en el PATH (ejecutable en `C:\Users\<usuario>\.platformio\penv\Scripts\pio.exe`). Subir firmware (`-t upload`, `-t uploadfs`) **siempre pregunta**. Puerto fijo `COM4` en `platformio.ini:19-20`.
- **Probar:** no hay pruebas unitarias. Pruebas de API contra la placa: `python.exe tools/test-api.py --url http://<ip> [--non-interactive]` (`README.md:157-163`). El monitor serie se guarda en `log/` (`monitor/filter_log2file.py`).
- **Convenciones:** código en inglés y comentarios en español; colores `0x00RRGGBB`; cada efecto es una clase `EffectEngine` con `supports(id)` y `renderFrame()` que termina en `show()`; configuración con el patrón candidato → parche → `validate()` → asignar; códigos de error estables en `snake_case`.
- **No tocar sin caracterizar antes:** Z-1 y Z-2 (C-1, C-2), el camino de píxel y las transiciones (C-5, C-14), la validación de GPIO y la carga al arrancar (C-7, C-8), y el formato de errores (C-9). Para R2, mide antes (C-10).
- **Concurrencia:** todo lo que toque el driver desde `controlTask` tiene que tomar el mutex de CoreState (D-1). Ningún efecto puede llamar a métodos de CoreState que bloqueen (Z-12).
- **Grafo:** `graphify-out/` está generado desde `b36faff4`, el commit analizado. Confirma que `VoltageOptimizer` solo se conecta consigo mismo y con su README, y que no hay ciclos de dependencias. Para este análisis no aportó dependencias que no saliesen del código.

## Sesiones

| Fecha | Analizado | Queda pendiente |
|---|---|---|
| 2026-11-28 (2) | Incorporar respuestas P-1 a P-6. Finalidad confirmada; releída la carga de `/config.json` y de los perfiles (`StorageService.cpp:102-264`, `ProfileService.cpp:364-413`): ya avisa por Serial (Z-9 corregida) y un perfil inválido se descarta (R-21); el perfil Gledopto se crea en todas las placas (R-22). Añadidas Z-19 (streaming frente a la tabla de salida) y Z-20 (R2 no se puede medir en el C3), P-10 y P-11, y C-15 y C-16; C-12 descartada | P-7 a P-11 (no bloquean el faseo). Profundizar: M-18 AudioService (para el mínimo de E5) y la interfaz que consume `error`/`warnings` (M-14, M-21) |
| 2026-11-28 | Exploración: mapa entero; en detalle el motor de efectos (M-4, M-5, M-6), los drivers (M-10 a M-13), Config (M-3), CoreState (M-2), las rutas de estado, GPIO y `/config/all` de la API, la carga de configuración y perfiles, el render externo, la documentación existente y el grafo; contraste con las 17 propuestas aprobadas | Respuestas P-1 a P-5. Profundizar: M-18 AudioService (para E5 y R2), M-14 (resto de rutas y la interfaz que consume los errores), M-15 y M-16 (carga y guardado completos), M-20 (servicios) y M-7/M-8 efecto a efecto. Pasar las caracterizaciones a F0 del documento de tareas |

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-29 | Las cinco citas a la antigua memoria del proyecto y a la auditoría F0 apuntan ahora a sus destinos (`doc/decisiones-arquitectura.md` y `docs/baseline/MEDIDAS-CORE-FULL-F0.md`), por el nombre de la entrada o de la sección en lugar del número de línea. No había citas al documento de traspaso del monorepo | T-03 borra esos tres documentos |
| 2026-11-28 | Decisiones del usuario sobre hallazgos fuera de alcance: Z-15 (contraseña en la API) es por diseño, nueva D-7; Z-11 (render externo sin mutex) queda como riesgo aceptado; la discrepancia de la FFT se mantiene mientras se valora | Encargo *incorporar respuestas* del Orquestador |
| 2026-11-28 | Respuestas P-1 a P-6 incorporadas; corregida Z-9 («en silencio» → aviso por Serial); nuevas R-21, R-22, Z-19, Z-20, P-10, P-11, C-15 y C-16; C-7 y C-10 limitadas a la `esp32dev`; C-12 descartada | Encargo *incorporar respuestas* del Orquestador |
| 2026-11-28 | Documento creado | Encargo del Orquestador antes de implementar E1–E5, E7, E8, R1–R5, G1–G4 y G6 |
