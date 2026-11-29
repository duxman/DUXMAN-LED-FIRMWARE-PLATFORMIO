# Graph Report - DUXMAN-LED-FIRMWARE-PLATFORMIO  (2026-11-29)

## Corpus Check
- 181 files · ~210,444 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 8, .log 2, .ini 1)

## Summary
- 2384 nodes · 4467 edges · 157 communities (132 shown, 25 thin omitted)
- Extraction: 82% EXTRACTED · 18% INFERRED · 0% AMBIGUOUS · INFERRED: 798 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b36faff4`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- LedDriver
- ApiService
- ProfileService
- LedDriverNeoPixelBus.cpp
- Config.cpp
- EffectPersistenceService
- AudioService
- LedDriverColorOrder
- Implementacion de mejoras de efectos (inspirado en WLED)
- EffectEngine.h
- with
- UserPaletteService
- SyncService
- update_headers.py
- main.cpp
- WifiService.cpp
- impl_
- LanguageManager
- CoreState.cpp
- Paso a paso completo
- PowerConfig - Advanced Voltage Optimizer Configuration
- EffectAudioRainbowWave
- StorageService
- F0 - Auditoria funcional y baseline
- Stats
- ColorPaletteDescriptor
- VoltageOptimizer
- I18nEngine
- EffectRegistry.cpp
- VoltageOptimizer - Software Voltage Management System
- steps
- WatchdogService
- RenderMetricsService
- EffectAudioSectionStrobe
- steps
- Memoria del Proyecto - Firmware
- Arduino y PlatformIO
- Checklist de diagnostico serial (ESP32-C3)
- HardwareInfo.cpp
- programador-arduino.agent.md
- API-v1.md
- Plan de perfiles `core` y `full`
- API REST v1
- Compatibilidad de sincronizacion (LedFx, WLED, E1.31, MQTT)
- EffectAudioSpectrumChase
- PersistenceSchedulerService
- Baseline de metricas de render — DUXMAN-LED-NEXT
- EffectEngine
- SyncService.cpp
- .tick
- ApiService.cpp
- Changelog
- 4. Capacidades que debe cubrir la API
- Release Checklist (2 minutos)
- Arquitectura del firmware
- EffectStellarTwinkle.cpp
- EffectRandomColorPop.cpp
- String
- Instrucciones de Graphify para memoria arquitectónica y agentes
- Context Transfer From Monorepo
- Configuration Schema
- ApiTester
- programador-java.agent.md
- Registro y logging
- AudioService.cpp
- ApiService::ApiService
- StorageService::StorageService
- flash.ps1
- Tools
- wiki-sync.ps1
- Perfiles GPIO
- Paletas de color
- 💡 DUXMAN LED — Firmware Modular de Iluminación para ESP32
- EffectCanvas1D.h
- Fichas
- Pruebas unitarias
- Patrones de diseño
- Spring Boot 4
- pull_request_template.md
- test-api.py
- filter_log2file.py
- 5. Contrato API y calidad
- F0 - Baseline y auditoria funcional
- F1 - Contrato API completo
- F2 - Pruebas de paridad con `home`
- EffectAudioNeonEq
- SynchronizedClockState
- Java en este repositorio
- Pruebas externas y de carga
- VoltageOptimizer.h
- EffectManager
- 1. Objetivos
- 2. Situacion actual
- 6. Arquitectura de builds
- F3 - Separacion de filesystem
- F4 - Exclusiones de codigo HTML
- F5 - Matriz de compilacion por placa y variante
- F6 - Pruebas en hardware
- F7 - Automatizacion y CI
- F8 - Documentacion y release
- DUXMAN-LED-FIRMWARE-PLATFORMIO
- Roadmap y evolucion
- OutputPowerMetrics
- Fase de pruebas
- Spring Data
- Pruebas API con Postman
- ApiService::buildOpenApiJson
- SyncService::ensureFrameBuffers
- Decisiones de arquitectura
- test/README.md
- controlTask
- String
- Java básico, siempre presente
- Arquitectura: Efectos, driver LED y validación GPIO (tres entregas)
- Acta del comité de decisión: efectos-y-gpio
- [0.6.7-beta] - 2026-11-07
- Documento de diseño: DUXMAN LED (firmware)
- AudioService::AudioService
- EffectCanvas1D.cpp
- Análisis: Mejoras del motor de efectos, del driver LED y de la configuración GPIO
- [0.6.5-beta] - 2026-07-28
- [0.6.8-beta] - 2026-11-07
- Documento funcional: DUXMAN LED
- Diseño: firmware DUXMAN LED
- test-api.ps1
- Voz del comité: Negocio
- ApiService::buildFullConfigJson
- Voz negativista
- NeoOutputRgbw
- Comité de decisión · Voz optimista de futuro
- NeoOutputBase
- .renderFrame
- .applyTransitionFrame
- Tareas: Efectos, driver LED y validación GPIO (tres entregas)
- Comité de decisión · Voz tecnólogo
- Hitos recientes
- NeoOutputRgb
- Voz operador
- Voz del comité: conservador
- LedDriverNeoPixelBus
- Versión de Java
- NeoOutputRgbw
- Estado del proyecto
- Propuesta de unificación de `docs/`
- ColorUtils.h
- EffectBlinkFixed
- DUXMAN LED — Propuestas de efectos y GPIO
- SyncService::config

## God Nodes (most connected - your core abstractions)
1. `ApiService` - 157 edges
2. `SyncService` - 131 edges
3. `LedDriver` - 76 edges
4. `Fichas` - 74 edges
5. `EffectEngine` - 69 edges
6. `impl_` - 65 edges
7. `ProfileService` - 59 edges
8. `ApiService::setupHttpRoutes()` - 59 edges
9. `AudioService` - 54 edges
10. `VoltageOptimizer` - 51 edges

## Surprising Connections (you probably didn't know these)
- `Restricciones` --references--> `ApiService`  [INFERRED]
  doc/analisis/2026-11-28-efectos-y-gpio.md → firmware/src/api/ApiService.h
- `Fuera de alcance` --references--> `VoltageOptimizer`  [INFERRED]
  doc/analisis/2026-11-28-efectos-y-gpio.md → firmware/src/services/VoltageOptimizer.h
- `Alternativas` --references--> `LedDriver`  [INFERRED]
  doc/arquitectura/2026-11-28-efectos-y-gpio.md → firmware/src/drivers/LedDriver.h
- `4. Lo que veo` --references--> `SyncService`  [INFERRED]
  doc/comite/2026-11-28-efectos-y-gpio/voz-conservador.md → firmware/src/services/SyncService.h
- `5. Lo que propongo` --references--> `StorageService`  [INFERRED]
  doc/comite/efectos-y-gpio/voz-operador.md → firmware/src/services/StorageService.h

## Import Cycles
- None detected.

## Communities (157 total, 25 thin omitted)

### Community 0 - "LedDriver"
Cohesion: 0.09
Nodes (15): Impacto en lo existente, Pruebas de caracterización, isRgbwOutput(), LedDriver, frameColors_, LedDriver::~LedDriver(), level_, logicalPixelCount_ (+7 more)

### Community 1 - "ApiService"
Cohesion: 0.05
Nodes (5): ApiService, commandBuffer_, httpServer_, ApiService::begin(), ApiService::setupHttpRoutes()

### Community 2 - "ProfileService"
Cohesion: 0.07
Nodes (26): Interfaces y contratos, 2026-11-28 · DA-6 · Validación de pines: tabla por placa, reglas por sección y validador común (C-5), AppProfile, builtIn, debug, description, gpio, id (+18 more)

### Community 3 - "LedDriverNeoPixelBus.cpp"
Cohesion: 0.23
Nodes (9): asNeoOutput(), createNeoOutput(), createNeoOutputRgbByChannel(), createNeoOutputRgbByMethod(), createNeoOutputRgbwByChannel(), createNeoOutputRgbwByMethod(), destroyNeoOutput(), isAddressableOutputType() (+1 more)

### Community 4 - "Config.cpp"
Cohesion: 0.09
Nodes (47): Supuestos, Flujo 3: `PATCH /api/v1/config/gpio`, Reglas implícitas, applyGledoptoMicDefaults(), areDistinctPins(), GeneralConfig::applyPatchJson(), GeneralConfig::defaults(), GeneralConfig::toJson() (+39 more)

### Community 5 - "EffectPersistenceService"
Cohesion: 0.08
Nodes (26): EffectPersistenceService, activeSequenceIndex_, activeSequenceStartedAtMs_, EffectPersistenceService::EffectPersistenceService(), entries_, entryCount_, hasStartupEffect_, kMaxEntries (+18 more)

### Community 6 - "AudioService"
Cohesion: 0.05
Nodes (28): AudioService, ambientBaseline_, audioBuffer_, audioLevel_, beatCooldownMs_, i2sPort_, kAgcBaselineFactor, kAgcMinHeadroom (+20 more)

### Community 7 - "LedDriverColorOrder"
Cohesion: 0.05
Nodes (39): LedDriverColorOrder, B, BGR, BRG, G, GBR, GRB, GRBW (+31 more)

### Community 8 - "Implementacion de mejoras de efectos (inspirado en WLED)"
Cohesion: 0.04
Nodes (44): Alcance MVP, Alcance MVP, Alcance MVP, Backlog priorizado, Bitacora de cambios, Control de riesgos, Convenciones de estado, Criterio de cierre (+36 more)

### Community 9 - "EffectEngine.h"
Cohesion: 0.08
Nodes (10): Metricas preliminares F2 (Gradient Meteor), EffectBouncingPhysics, EffectTrigRibbon, EffectBreathFixed, EffectBreathGradient, EffectGradientMeteor, EffectLavaFlow, EffectPolarIce (+2 more)

### Community 10 - "with"
Cohesion: 0.05
Nodes (43): name, runs-on, steps, strategy, jobs, build, release, environment (+35 more)

### Community 11 - "UserPaletteService"
Cohesion: 0.11
Nodes (12): UserPalette, color1, color2, color3, description, id, label, style (+4 more)

### Community 12 - "SyncService"
Cohesion: 0.04
Nodes (39): SyncService, activeDdpPort_, clusterLastSentAtMs_, clusterLastSequenceRx_, clusterListening_, clusterSequenceTx_, clusterUdp_, ddpUdp_ (+31 more)

### Community 13 - "update_headers.py"
Cohesion: 0.14
Nodes (8): build_c_header(), build_py_header(), get_file_git_info(), load_version(), main(), _strip_existing_c_header(), _strip_existing_py_header(), update_file_header()

### Community 15 - "WifiService.cpp"
Cohesion: 0.11
Nodes (13): hasCustomDns(), normalizedWifiMode(), parseIpOrDefault(), printIpDetails(), registerDiscoveryServices(), WifiService, apEnabled_, dnsApplied_ (+5 more)

### Community 16 - "impl_"
Cohesion: 0.05
Nodes (36): EffectAudioPulse, beatFlashMs_, EffectManager::EffectManager(), impl_, audioNeonEqEffect, audioPulseEffect, audioRainbowWaveEffect, audioSectionStrobeEffect (+28 more)

### Community 17 - "LanguageManager"
Cohesion: 0.12
Nodes (14): Language, ENGLISH, FRENCH, GERMAN, ITALIAN, SPANISH, UNKNOWN, LanguageManager (+6 more)

### Community 18 - "CoreState.cpp"
Cohesion: 0.14
Nodes (16): CoreState::applyPatchJson(), CoreState::defaults(), CoreState::lock(), CoreState::setMutex(), CoreState::snapshot(), CoreState::toJson(), hasValidStatePatch(), isIntegerInRange() (+8 more)

### Community 19 - "Paso a paso completo"
Cohesion: 0.07
Nodes (26): 3.1 Aplicar la escena, 3.2 Resetear contadores de metricas, 3.3 Esperar 10 segundos y hacer la primera lectura, 3.4 Esperar 30 segundos mas y hacer la segunda lectura, 3.5 Rellenar la tabla de la escena smooth en la plantilla, 4.1 Aplicar la escena, 4.2 Resetear, esperar y capturar, 5.1 Aplicar la escena (+18 more)

### Community 20 - "PowerConfig - Advanced Voltage Optimizer Configuration"
Cohesion: 0.08
Nodes (23): API Endpoints, Backward Compatibility, Colors Look Wrong After Dimming, Configuration Examples, Configuration Not Persisting, Configuration Parameters, Example 1: Simple Setup (5V, ~100 LEDs), Example 2: Long Cable Run (300 LEDs, 3m cable) (+15 more)

### Community 22 - "EffectAudioRainbowWave"
Cohesion: 0.18
Nodes (10): EffectAudioRainbowWave, beatMs_, kBeatFlashMs, kColorOrange, kColorRed, kColorWhite, kColorYellow, kWaveSmoothK (+2 more)

### Community 23 - "StorageService"
Cohesion: 0.15
Nodes (5): T-26 · Separar el parseo de la validación en GpioConfig, T-34 · Aplicar el validador en config/all, perfiles e importación, PersistenceSchedulerService::PersistenceSchedulerService(), buildGeneralPayloadFromLegacyDebug(), StorageService

### Community 24 - "F0 - Auditoria funcional y baseline"
Cohesion: 0.09
Nodes (22): 10. Criterio de cierre F0, 1. Resultado ejecutivo, 2. Acciones observadas en `home`, 3. Matriz de paridad `home -> API`, 4. Estado configurable del motor, 5. Rutas API funcionales observadas, 6. Hallazgos para fases posteriores, 7. Baseline de filesystem actual (+14 more)

### Community 25 - "Stats"
Cohesion: 0.09
Nodes (21): Stats, activeProtocol, clockOffsetMs, degraded, frameBytes, framesApplied, inputFpsTenths, lastFrameAtMs (+13 more)

### Community 26 - "ColorPaletteDescriptor"
Cohesion: 0.16
Nodes (19): all(), applyToColors(), ColorPaletteDescriptor, color1, color2, color3, description, id (+11 more)

### Community 27 - "VoltageOptimizer"
Cohesion: 0.09
Nodes (16): VoltageOptimizer, colorHistory_, config_, energySmoothingFilter_, history_, historyWriteIdx_, isInitialized_, kHistoryBufferSize (+8 more)

### Community 29 - "EffectRegistry.cpp"
Cohesion: 0.19
Nodes (17): all(), buildHtmlOptions(), count(), EffectDescriptor, description, id, key, label (+9 more)

### Community 30 - "VoltageOptimizer - Software Voltage Management System"
Cohesion: 0.10
Nodes (20): API Endpoints (Future), Architecture, Basic Initialization, Calibration Guide, Configuration, Core Components, Future Enhancements, LEDs Dimming Unexpectedly (+12 more)

### Community 31 - "steps"
Cohesion: 0.09
Nodes (22): GIT_AUTHOR_EMAIL, GIT_AUTHOR_NAME, GIT_COMMITTER_EMAIL, GIT_COMMITTER_NAME, jobs, sync-wiki, name, on (+14 more)

### Community 32 - "WatchdogService"
Cohesion: 0.11
Nodes (11): 8. Lo que no sé, Stats, controlTaskResets, lastResetTimeMs, renderTaskResets, resetCount, WatchdogService, autoResetOnTimeout_ (+3 more)

### Community 33 - "RenderMetricsService"
Cohesion: 0.07
Nodes (18): [0.6.6-beta] - 2026-07-29, Added, Changed, Docs, RenderMetricsService::frameBegin(), RenderMetricsService::frameEnd(), RenderMetricsService::reset(), RenderMetricsService::toJson() (+10 more)

### Community 34 - "EffectAudioSectionStrobe"
Cohesion: 0.15
Nodes (11): EffectAudioSectionStrobe, activeSectionIndex_, beatMs_, kColorSectionA, kColorSectionB, kColorSectionC, kColorSectionD, kFlashDurationMs (+3 more)

### Community 35 - "steps"
Cohesion: 0.13
Nodes (14): name, runs-on, steps, jobs, changelog-required, name, on, pull_request (+6 more)

### Community 36 - "Memoria del Proyecto - Firmware"
Cohesion: 0.22
Nodes (8): Decisiones clave, Flujo recomendado de trabajo, Memoria del Proyecto - Firmware, Objetivo, Pilares de arquitectura, Prioridades inmediatas, Riesgos conocidos, Stack tecnico

### Community 37 - "Arduino y PlatformIO"
Cohesion: 0.12
Nodes (15): Arduino y PlatformIO, Cambios de riesgo en firmware, Contexto de lenguaje, Fuentes de referencia, Librerías y dependencias, Memoria de decisiones, Objetivo, Pinout y documentación (+7 more)

### Community 38 - "Checklist de diagnostico serial (ESP32-C3)"
Cohesion: 0.15
Nodes (12): 10) Descarte rapido de hardware, 1) Cable USB con datos, 2) Puerto correcto, 3) Puerto libre, 4) Subida forzando puerto, 5) Monitor a 115200, 6) Reinicio con monitor abierto, 7) Boot manual si falla upload (+4 more)

### Community 40 - "programador-arduino.agent.md"
Cohesion: 0.50
Nodes (3): Cómo trabajas, Fuentes, en este orden, Reglas: dónde viven

### Community 42 - "Plan de perfiles `core` y `full`"
Cohesion: 0.17
Nodes (12): 10. Validacion de memoria, 11. Riesgos y mitigaciones, 12. Definition of Done, 13. Registro de decisiones, 14. Documentos relacionados, 3. Regla funcional principal, 7. Interfaz local minima de `core`, 8. Fases de desarrollo (+4 more)

### Community 43 - "API REST v1"
Cohesion: 0.17
Nodes (12): API REST v1, Coleccion Postman, Configuracion, Efectos y secuencias, Ejemplos para cliente externo, Estado y sistema, Metadatos del sistema, Notas de implementacion (+4 more)

### Community 44 - "Compatibilidad de sincronizacion (LedFx, WLED, E1.31, MQTT)"
Cohesion: 0.15
Nodes (13): Alcance y limites actuales, Cluster DUXMAN (emisor), Cluster DUXMAN (receptor), Compatibilidad de sincronizacion (LedFx, WLED, E1.31, MQTT), Diagnostico recomendado, Ejemplos de configuracion por API, LedFx + DDP, LedFx + E1.31 (+5 more)

### Community 45 - "EffectAudioSpectrumChase"
Cohesion: 0.20
Nodes (8): EffectAudioSpectrumChase, beatMs_, chasePosition_, kBeatFlashMs, kColorBass, kColorMid, kColorTreble, kTailWidth

### Community 46 - "PersistenceSchedulerService"
Cohesion: 0.27
Nodes (6): PendingFlags, kPendingConfig, kPendingState, PersistenceSchedulerService, pendingFlags_, UserPaletteService::UserPaletteService()

### Community 47 - "Baseline de metricas de render — DUXMAN-LED-NEXT"
Cohesion: 0.20
Nodes (9): Baseline de metricas de render — DUXMAN-LED-NEXT, Criterio de cierre F0, Escena 1 — smooth, Escena 2 — show, Escena 3 — aggressive, Historial de capturas, Informacion del build, Resultado de GET /api/v1/hardware (+1 more)

### Community 48 - "EffectEngine"
Cohesion: 0.09
Nodes (19): Reglas de negocio, Requisitos funcionales, 3. Lo que funciona y conviene conservar, Contraste con las propuestas aprobadas, Zonas frágiles, T-08 · Extraer las operaciones de píxel a la librería, T-10 · Hacer simétrico el blur del lienzo, T-16 · Guardar el frame sin límite de potencia (+11 more)

### Community 49 - "SyncService.cpp"
Cohesion: 0.11
Nodes (16): clampUniverseCount(), SyncService::ensureClusterListener(), SyncService::ensureDdpListener(), SyncService::ensureE131Listener(), SyncService::isEnabled(), SyncService::notePollSaturation(), SyncService::resetE131Assembly(), SyncService::resetStagingFrame() (+8 more)

### Community 50 - ".tick"
Cohesion: 0.16
Nodes (8): AS-IS y TO-BE, Errores, concurrencia y seguridad, Riesgos, 2026-11-28 · DA-5 · Cierre de las tres carreras del streaming (RI-22), 2026-11-28 · Escritura del streaming sin el mutex de la reconfiguración (riesgo aceptado), Módulos, T-20 · Publicar el render externo como booleano atómico, loop()

### Community 51 - "ApiService.cpp"
Cohesion: 0.12
Nodes (37): buildGeneralPayloadFromRoot(), buildMicrophoneJson(), ApiService::handle(), ApiService::handleHttpConfigAllRoute(), ApiService::handleHttpDebugLogRoute(), ApiService::handleHttpDebugRoute(), ApiService::handleHttpDiagRoute(), ApiService::handleHttpEffectsRoute() (+29 more)

### Community 52 - "Changelog"
Cohesion: 0.12
Nodes (16): [0.6.3-alpha] - 2026-07-23, [0.6.4-alpha] - 2026-07-27, [0.6.4-beta] - 2026-07-27, [1.0.0-beta1] - 2026-11-08, Added, Added, Added, Changed (+8 more)

### Community 53 - "4. Capacidades que debe cubrir la API"
Cohesion: 0.22
Nodes (9): 4.1 Control de estado y efectos, 4.2 Catalogo de efectos, 4.3 Persistencia de efectos, 4.4 Paletas, 4.5 Configuracion del dispositivo, 4.6 Perfiles, 4.7 Diagnostico y sistema, 4.8 Sincronizacion (+1 more)

### Community 54 - "Release Checklist (2 minutos)"
Cohesion: 0.25
Nodes (8): 1) Preparar version, 2) Actualizar changelog, 3) Commit y push, 4) Crear tag de release, 5) Verificar GitHub Actions, 6) Verificar assets de release, 7) Post-release rapido, Release Checklist (2 minutos)

### Community 55 - "Arquitectura del firmware"
Cohesion: 0.20
Nodes (10): Arquitectura del firmware, Diseno general, Modelos de configuracion, Motor LED, Persistencia, Referencias, Servicios activos en arranque, Sincronizacion (stack S1-S6) (+2 more)

### Community 56 - "EffectStellarTwinkle.cpp"
Cohesion: 0.31
Nodes (3): EffectStellarTwinkle, seed_, hash32()

### Community 57 - "EffectRandomColorPop.cpp"
Cohesion: 0.31
Nodes (3): EffectRandomColorPop, seed_, hash32()

### Community 58 - "String"
Cohesion: 0.22
Nodes (9): SyncService::buildConnectionJson(), SyncService::buildStateJson(), SyncService::isConnected(), SyncService::normalizedRole(), SyncService::shouldListenForDdp(), SyncService::shouldListenForE131(), SyncService::shouldPublishCluster(), SyncService::shouldReceiveCluster() (+1 more)

### Community 59 - "Instrucciones de Graphify para memoria arquitectónica y agentes"
Cohesion: 0.22
Nodes (8): 1. Propósito del grafo de conocimiento, 2. Regla operativa obligatoria, 3. Patrón de automatización del grafo, 4. Inyección de memoria en prompts de agentes, 5. Búsqueda semántica y consulta de dependencias, 6. Patrón recomendado para multi-agente, 7. Regla final del repositorio, Instrucciones de Graphify para memoria arquitectónica y agentes

### Community 60 - "Context Transfer From Monorepo"
Cohesion: 0.25
Nodes (7): Context Transfer From Monorepo, Convenciones de mantenimiento en firmware, Decisiones tomadas, Lecciones importantes, Método de separación validado, Prioridades de continuidad, Repositorios resultantes

### Community 61 - "Configuration Schema"
Cohesion: 0.25
Nodes (8): Configuration Schema, Endpoints relacionados, general, gpio, microphone, network, Root JSON, sync

### Community 63 - "programador-java.agent.md"
Cohesion: 0.50
Nodes (3): Cómo trabajas, Fuentes, en este orden, Reglas: dónde viven

### Community 65 - "Registro y logging"
Cohesion: 0.25
Nodes (7): API estándar, Configuración en Spring Boot (`application.yml` o `logback-spring.xml`), Log especial de auditoría de rendimiento y tiempos (cuando se solicite), Registro y logging, Reglas de seguridad y buenas prácticas, Trazabilidad obligatoria en fichero, Uso estricto de niveles de log

### Community 66 - "AudioService.cpp"
Cohesion: 0.20
Nodes (4): AudioService::begin(), AudioService::end(), AudioService::initializeI2S(), AudioService::shutdownI2S()

### Community 69 - "flash.ps1"
Cohesion: 0.43
Nodes (5): Get-AutoPort(), Get-PlatformIoWorkingDirectory(), Get-RepoRoot(), Get-SerialPorts(), Test-IsRecognizedUsbSerialPort()

### Community 70 - "Tools"
Cohesion: 0.22
Nodes (8): esptool, flash.ps1, LittleFS / plantillas UI, Registro del Monitor Serie en log/, test-api.py & test-api.ps1 (Suite de Pruebas de Integración), Tools, wiki-check-drift.ps1, wiki-sync.ps1

### Community 71 - "wiki-sync.ps1"
Cohesion: 0.43
Nodes (4): ConvertTo-WindowsArgument(), Invoke-Git(), Resolve-DefaultBranch(), Resolve-WikiUrl()

### Community 72 - "Perfiles GPIO"
Cohesion: 0.33
Nodes (6): API de perfiles, Ejemplo de perfil completo, Notas, Perfiles GPIO, Que es un perfil, Tipos

### Community 73 - "Paletas de color"
Cohesion: 0.33
Nodes (5): API de paletas, Ejemplo de paleta de usuario, Paletas de color, Paletas de usuario, Paletas predefinidas

### Community 75 - "💡 DUXMAN LED — Firmware Modular de Iluminación para ESP32"
Cohesion: 0.08
Nodes (25): 1. Compilación y Subida con PlatformIO, 2. Subida del Sistema de Archivos (LittleFS), 🌐 2. Web UI Autónoma Embebida en LittleFS, 3. Conexión de Hardware Segura, 🎵 3. Iluminación Audio-Reactiva con Micrófono I2S, 4. Primer Acceso a la Web UI, 🎛️ 4. Streaming en Red con LedFx (DDP y E1.31 / sACN), 🛡️ 5. Gestión de Potencia Inteligente (Power Management) (+17 more)

### Community 76 - "EffectCanvas1D.h"
Cohesion: 0.13
Nodes (6): EffectBlinkGradient, lastToggleAtMs_, visible_, EffectDiagnostic, EffectFixed, EffectGradient

### Community 77 - "Fichas"
Cohesion: 0.03
Nodes (63): Fichas, T-01 · Fusionar los documentos históricos en la memoria de decisiones, T-02 · Mover las medidas de la auditoría F0 a baseline, T-03 · Borrar los tres documentos ya migrados, T-04 · Corregir la documentación obsoleta de docs/, T-05 · Actualizar RELEASE_CHECKLIST al estándar de versión, T-06 · Capturar el baseline en ESP32 DevKit, T-07 · Crear el entorno native con la librería dux_logic (+55 more)

### Community 78 - "Pruebas unitarias"
Cohesion: 0.33
Nodes (6): Cómo se escribe, Mockito, No generar, Pruebas unitarias, Spring Boot, Versión

### Community 79 - "Patrones de diseño"
Cohesion: 0.29
Nodes (6): Comportamiento, Creación, Cómo elegir, En Spring, Estructura, Patrones de diseño

### Community 80 - "Spring Boot 4"
Cohesion: 0.25
Nodes (7): API REST y errores, Cómo se compone, Preferencia por Spring Boot, Qué no se genera, Referencias oficiales y documentación viva, Resiliencia, Spring Boot 4

### Community 81 - "pull_request_template.md"
Cohesion: 0.33
Nodes (5): Checklist Wiki, Notas adicionales, Resumen, Tipo de cambio, Validacion realizada

### Community 84 - "5. Contrato API y calidad"
Cohesion: 0.40
Nodes (5): 5. Contrato API y calidad, Codigos HTTP minimos, Punto a verificar, Requisitos del contrato, Respuesta recomendada

### Community 85 - "F0 - Baseline y auditoria funcional"
Cohesion: 0.40
Nodes (5): Criterio de cierre, F0 - Baseline y auditoria funcional, Objetivo, Registro, Tareas

### Community 86 - "F1 - Contrato API completo"
Cohesion: 0.40
Nodes (5): Criterio de cierre, F1 - Contrato API completo, Objetivo, Registro de reanudacion F1, Tareas

### Community 87 - "F2 - Pruebas de paridad con `home`"
Cohesion: 0.33
Nodes (6): Criterio de cierre, Estado, F2 - Pruebas de paridad con `home`, Herramienta de prueba, Objetivo, Tareas

### Community 88 - "EffectAudioNeonEq"
Cohesion: 0.24
Nodes (6): EffectAudioNeonEq, beatFlashAtMs_, highEnv_, lowEnv_, midEnv_, smoothEnv()

### Community 89 - "SynchronizedClockState"
Cohesion: 0.40
Nodes (5): SynchronizedClockState, currentOffsetSec, enabled, lastUpdateMs, targetOffsetSec

### Community 90 - "Java en este repositorio"
Cohesion: 0.40
Nodes (5): Conocimiento ya extraído, Cómo procesar un PDF nuevo, Java en este repositorio, Premisas propias de Java, Prácticas declaradas (registro)

### Community 91 - "Pruebas externas y de carga"
Cohesion: 0.50
Nodes (4): JMeter, No generar, Pruebas externas y de carga, Selenium

### Community 92 - "VoltageOptimizer.h"
Cohesion: 0.22
Nodes (6): PowerHistoryPoint, brightnessPercent, effectId, temperatureC, timestamp, totalCurrentmA

### Community 93 - "EffectManager"
Cohesion: 0.14
Nodes (9): Glosario, Contexto y alcance, Decisiones, 2026-11-28 · DA-3 · `frameColors_` guarda el color sin límite desde la entrega 1, 2026-11-28 · DA-4 · Un solo `show()` por ciclo de render, con `showCount` por salida, 12. Cómo ampliarlo, LedDriverDigital, initialized_ (+1 more)

### Community 94 - "1. Objetivos"
Cohesion: 0.50
Nodes (4): 1. Objetivos, Fuera de alcance inicial, Objetivo principal, Objetivos concretos

### Community 95 - "2. Situacion actual"
Cohesion: 0.50
Nodes (4): 2. Situacion actual, Configuracion de red existente, Interfaz actual, Seleccion de placa

### Community 96 - "6. Arquitectura de builds"
Cohesion: 0.50
Nodes (4): 6. Arquitectura de builds, Filesystem, Macros de compilacion, Perfiles previstos

### Community 97 - "F3 - Separacion de filesystem"
Cohesion: 0.50
Nodes (4): Criterio de cierre, F3 - Separacion de filesystem, Objetivo, Tareas

### Community 98 - "F4 - Exclusiones de codigo HTML"
Cohesion: 0.50
Nodes (4): Criterio de cierre, F4 - Exclusiones de codigo HTML, Objetivo, Tareas

### Community 99 - "F5 - Matriz de compilacion por placa y variante"
Cohesion: 0.50
Nodes (4): Criterio de cierre, F5 - Matriz de compilacion por placa y variante, Objetivo, Tareas

### Community 100 - "F6 - Pruebas en hardware"
Cohesion: 0.50
Nodes (4): Criterio de cierre, F6 - Pruebas en hardware, Objetivo, Tareas

### Community 101 - "F7 - Automatizacion y CI"
Cohesion: 0.50
Nodes (4): Criterio de cierre, F7 - Automatizacion y CI, Objetivo, Tareas

### Community 102 - "F8 - Documentacion y release"
Cohesion: 0.50
Nodes (4): Criterio de cierre, F8 - Documentacion y release, Objetivo, Tareas

### Community 103 - "DUXMAN-LED-FIRMWARE-PLATFORMIO"
Cohesion: 0.50
Nodes (4): Contenido, DUXMAN-LED-FIRMWARE-PLATFORMIO, Inicio rapido, Repositorios

### Community 104 - "Roadmap y evolucion"
Cohesion: 0.50
Nodes (4): Completado en v0.6.3-alpha, Decisiones tecnicas consolidadas, Fases siguientes, Roadmap y evolucion

### Community 105 - "OutputPowerMetrics"
Cohesion: 0.25
Nodes (7): OutputPowerMetrics, correctionFactor, estimatedCurrentmA, isThrottled, predictedPeakmA, throttleLevel, voltageDrop

### Community 107 - "Fase de pruebas"
Cohesion: 0.50
Nodes (4): Cómo queda documentada, Fase de pruebas, Qué entra en el incremento, Qué se propone siempre

### Community 108 - "Spring Data"
Cohesion: 0.40
Nodes (4): Consultas, N+1 y bloqueos, Cómo se escribe, Qué no se genera, Spring Data

### Community 109 - "Pruebas API con Postman"
Cohesion: 0.67
Nodes (3): Importar, Orden recomendado, Pruebas API con Postman

### Community 110 - "ApiService::buildOpenApiJson"
Cohesion: 0.48
Nodes (6): addJsonResponse(), appendOpenApiConfigPaths(), appendOpenApiDeviceSchemas(), appendOpenApiServicePaths(), appendOpenApiStateSchemas(), ApiService::buildOpenApiJson()

### Community 112 - "SyncService::ensureFrameBuffers"
Cohesion: 0.33
Nodes (3): SyncService::begin(), SyncService::ensureFrameBuffers(), SyncService::stopE131Listener()

### Community 113 - "Decisiones de arquitectura"
Cohesion: 0.11
Nodes (17): 2026-11-28 · Acta de cuestionamiento de la arquitectura de efectos y GPIO (DA-1 a DA-12), 2026-11-28 · DA-10 · Memoria de render sin reservas en el frame y vuelta atrás al configurar, 2026-11-28 · DA-11 · Diagnóstico: volcado por Serie, bandera de escena y golden en placa, 2026-11-28 · DA-12 · Entorno `native` de pruebas sin herencia de la placa, 2026-11-28 · DA-1 · Arquitectura de efectos y GPIO: cambios dentro de los componentes existentes (ALT-2), 2026-11-28 · DA-2 · Lógica sin hardware en la librería local `firmware/lib/dux_logic/`, 2026-11-28 · DA-7 · Presupuesto de LEDs: tope fijo T por placa, medido con el caso más caro, 2026-11-28 · DA-9 · Entrega 3: etapa de salida en `LedDriver` sobre un buffer lógico persistente (+9 more)

### Community 117 - "controlTask"
Cohesion: 0.18
Nodes (10): Contratos externos, Cómo trabajar con este código, Documentación existente frente al código, Diagnostico provisional de pila OpenAPI (2026-11-07), controlTask(), ⚡ 1. Arquitectura FreeRTOS Dual-Core a ~62.5 FPS, Características de la Web, Contenido Reflejado en la Propuesta (+2 more)

### Community 118 - "String"
Cohesion: 0.20
Nodes (29): buildBootedAtLabel(), contentTypeForPath(), ApiService::buildApiConfigAllHtml(), ApiService::buildApiConfigDebugHtml(), ApiService::buildApiConfigGpioHtml(), ApiService::buildApiConfigMicrophoneHtml(), ApiService::buildApiConfigNetworkHtml(), ApiService::buildApiConfigSyncHtml() (+21 more)

### Community 119 - "Java básico, siempre presente"
Cohesion: 0.29
Nodes (7): Control de flujo, Documentación, Errores, Hilos, Java básico, siempre presente, No generar, aunque el curso lo enseñe, Objetos

### Community 121 - "Arquitectura: Efectos, driver LED y validación GPIO (tres entregas)"
Cohesion: 0.13
Nodes (16): Alternativas, Arquitectura: Efectos, driver LED y validación GPIO (tres entregas), Atributos de calidad, Cambios, Componentes, Datos, Lo que no se decide aquí, Plataformas y versiones (+8 more)

### Community 122 - "Acta del comité de decisión: efectos-y-gpio"
Cohesion: 0.12
Nodes (15): 10. Cambios para el análisis, 11. Decisión, 1. Tema y fuentes, 2. Posturas, 3. Condiciones y vetos, 4. Acuerdos, 5. Contradicciones fácticas, 6. Choques (+7 more)

### Community 123 - "[0.6.7-beta] - 2026-11-07"
Cohesion: 0.25
Nodes (7): [0.6.7-beta] - 2026-11-07, Added, Changed, Docs, Fixed, Validation, Calibración DSP de Audio y Eliminación de Pedestal DC (2026-11-07)

### Community 124 - "Documento de diseño: DUXMAN LED (firmware)"
Cohesion: 0.12
Nodes (14): 10. Qué mirar cuando falla, 13. Glosario, 14. Trazabilidad, 15. Cambios, 1. Resumen en una página, 2. Mapa de componentes, 3. Cómo funciona por dentro, 4. Los datos (+6 more)

### Community 126 - "EffectCanvas1D.cpp"
Cohesion: 0.31
Nodes (4): blendChannel(), blendColor(), EffectCanvas1D, pixels_

### Community 127 - "Análisis: Mejoras del motor de efectos, del driver LED y de la configuración GPIO"
Cohesion: 0.13
Nodes (14): Actores, Análisis: Mejoras del motor de efectos, del driver LED y de la configuración GPIO, Cambios, Casos de uso, Entradas y datos, Fuera de alcance, Objetivo, Preguntas abiertas (+6 more)

### Community 128 - "[0.6.5-beta] - 2026-07-28"
Cohesion: 0.50
Nodes (4): [0.6.5-beta] - 2026-07-28, Changed, Docs, Fixed

### Community 129 - "[0.6.8-beta] - 2026-11-07"
Cohesion: 0.50
Nodes (4): [0.6.8-beta] - 2026-11-07, Added, Fixed, Validation

### Community 130 - "Documento funcional: DUXMAN LED"
Cohesion: 0.13
Nodes (14): 10. Limitaciones conocidas, 11. Glosario, 12. Trazabilidad, 13. Cambios, 1. Para qué sirve, 2. Qué hace y qué no hace, 3. Quién lo usa, 4. Qué se puede hacer (+6 more)

### Community 132 - "Diseño: firmware DUXMAN LED"
Cohesion: 0.14
Nodes (13): Cambios, Contexto y límites, Datos y estado, Decisiones deducidas, Diseño: firmware DUXMAN LED, Finalidad, Flujo 2: un frame de un efecto de audio, Flujo 4: carga de la configuración al arrancar (+5 more)

### Community 133 - "test-api.ps1"
Cohesion: 0.83
Nodes (3): Invoke-ApiTest(), Wait-UserAction(), Write-TestLog()

### Community 134 - "Voz del comité: Negocio"
Cohesion: 0.18
Nodes (10): 1. Postura en una frase, 2. Supuestos del análisis que cuestiono, 3. Lo que funciona y conviene conservar, 4. Lo que veo, 5. Lo que propongo, 6. Riesgos sin solución, 7. Lo que cambiaría mi voto, 8. Lo que no sé (+2 more)

### Community 136 - "Voz negativista"
Cohesion: 0.18
Nodes (10): 1. Postura en una frase, 2. Supuestos del análisis que cuestiono, 3. Lo que funciona y conviene conservar, 4. Lo que veo, 5. Lo que propongo, 6. Riesgos sin solución, 7. Lo que cambiaría mi voto, 8. Lo que no sé (+2 more)

### Community 138 - "Comité de decisión · Voz optimista de futuro"
Cohesion: 0.18
Nodes (10): 1. Postura en una frase, 2. Supuestos del análisis que cuestiono, 3. Lo que funciona y conviene conservar, 4. Lo que veo, 5. Lo que propongo, 6. Riesgos sin solución, 7. Lo que cambiaría mi voto, 8. Lo que no sé (+2 more)

### Community 140 - ".renderFrame"
Cohesion: 0.24
Nodes (7): 5. Lo que propongo, EffectAudioSpectrum, beatMs_, levelHigh_, levelLow_, levelMid_, smoothBand()

### Community 142 - "Tareas: Efectos, driver LED y validación GPIO (tres entregas)"
Cohesion: 0.18
Nodes (10): Alcance, Bitácora, Cambios, Decisiones técnicas, Fases, Preguntas abiertas, Requisitos, Resumen (+2 more)

### Community 143 - "Comité de decisión · Voz tecnólogo"
Cohesion: 0.20
Nodes (9): 1. Postura en una frase, 2. Supuestos del análisis que cuestiono, 3. Lo que funciona y conviene conservar, 4. Lo que veo, 5. Lo que propongo, 6. Riesgos sin solución, 7. Lo que cambiaría mi voto, 9. Veredicto (+1 more)

### Community 144 - "Hitos recientes"
Cohesion: 0.29
Nodes (7): Compatibilidad DDP para streaming en tiempo real desde LedFx (2026-11-07), F1 - Contrato API completo (2026-09-18), F2 - Pruebas de paridad con `home` completadas (2026-11-07), Hitos recientes, Preparacion de Release v0.6.7-beta y F3 pospuesto (2026-11-07), Regla declarada: Versionado y fecha obligatorios por commit (2026-11-07), Release v1.0.0-beta1: Aislamiento de Audio en Sincronización Cliente, Endpoint de Marcas Serial y Suite de Pruebas Automatizada (2026-11-08)

### Community 145 - "NeoOutputRgb"
Cohesion: 0.25
Nodes (4): NeoOutputRgb, bus_, busCount_, ledCount_

### Community 146 - "Voz operador"
Cohesion: 0.20
Nodes (9): 1. Postura en una frase, 2. Supuestos del análisis que cuestiono, 3. Lo que funciona y conviene conservar, 4. Lo que veo, 5. Lo que propongo, 6. Riesgos sin solución, 7. Lo que cambiaría mi voto, 9. Veredicto (+1 more)

### Community 147 - "Voz del comité: conservador"
Cohesion: 0.22
Nodes (8): 1. Postura en una frase, 2. Supuestos del análisis que cuestiono, 4. Lo que veo, 6. Riesgos sin solución, 7. Lo que cambiaría mi voto, 8. Lo que no sé, 9. Veredicto, Voz del comité: conservador

### Community 148 - "LedDriverNeoPixelBus"
Cohesion: 0.25
Nodes (6): 8. Lo que no sé, T-29 · Mover los picos por salida a la base del driver, LedDriverNeoPixelBus, initialized_, outputs_, peakLedCounts_

### Community 149 - "Versión de Java"
Cohesion: 0.50
Nodes (4): Qué no se escribe, Qué se escribe, Versiones de librerías, Versión de Java

### Community 150 - "NeoOutputRgbw"
Cohesion: 0.29
Nodes (4): NeoOutputRgbw, bus_, busCount_, ledCount_

### Community 151 - "Estado del proyecto"
Cohesion: 0.33
Nodes (5): Diseño de código existente, Dónde estamos, Estado del proyecto, Tareas: Efectos, driver LED y validación GPIO (tres entregas), Última prueba funcional

### Community 152 - "Propuesta de unificación de `docs/`"
Cohesion: 0.33
Nodes (5): Discrepancias entre la documentación y el código, Enlaces rotos, Inventario y propuesta, Pendientes fuera del análisis (candidatos a tareas futuras), Propuesta de unificación de `docs/`

### Community 153 - "ColorUtils.h"
Cohesion: 0.40
Nodes (3): formatHexColor(), parseColorValue(), parseHexColor()

### Community 154 - "EffectBlinkFixed"
Cohesion: 0.40
Nodes (3): EffectBlinkFixed, lastToggleAtMs_, visible_

### Community 155 - "DUXMAN LED — Propuestas de efectos y GPIO"
Cohesion: 0.40
Nodes (4): Dependencias, DUXMAN LED — Propuestas de efectos y GPIO, Efectos: rendimiento, GPIO y salidas

## Knowledge Gaps
- **340 isolated node(s):** `frameColors_`, `level_`, `logicalPixelCount_`, `logNextShow_`, `outputLevels_` (+335 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1182 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ApiService` connect `ApiService` to `LedDriver`, `ProfileService`, `EffectPersistenceService`, `ApiService::buildFullConfigJson`, `UserPaletteService`, `.renderFrame`, `SyncService`, `main.cpp`, `WifiService.cpp`, `StorageService`, `WatchdogService`, `Memoria del Proyecto - Firmware`, `PersistenceSchedulerService`, `.tick`, `ApiService.cpp`, `Arquitectura del firmware`, `Fichas`, `EffectManager`, `ApiService::buildOpenApiJson`, `String`, `Documento de diseño: DUXMAN LED (firmware)`, `Análisis: Mejoras del motor de efectos, del driver LED y de la configuración GPIO`?**
  _High betweenness centrality (0.129) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `ApiService` (e.g. with `AS-IS y TO-BE` and `Restricciones`) actually correct?**
  _`ApiService` has 13 INFERRED edges - model-reasoned connections that need verification._
- **What connects `frameColors_`, `level_`, `logicalPixelCount_` to the rest of the system?**
  _340 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `LedDriver` be split into smaller, more focused modules?**
  _Cohesion score 0.08571428571428572 - nodes in this community are weakly interconnected._
- **Why does `Servicios activos en arranque` connect `Arquitectura del firmware` to `WatchdogService`, `ApiService`, `ProfileService`, `EffectPersistenceService`, `AudioService`, `UserPaletteService`, `SyncService`, `PersistenceSchedulerService`, `WifiService.cpp`, `StorageService`, `EffectManager`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `SyncService` (e.g. with `Fixed` and `Historical Releases (Imported)`) actually correct?**
  _`SyncService` has 15 INFERRED edges - model-reasoned connections that need verification._
- **Should `ApiService` be split into smaller, more focused modules?**
  _Cohesion score 0.05134575569358178 - nodes in this community are weakly interconnected._