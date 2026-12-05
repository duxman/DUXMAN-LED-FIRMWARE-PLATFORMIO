# Tareas: Efectos, driver LED y validación GPIO (tres entregas)

- **Análisis de origen:** `doc/analisis/2026-11-28-efectos-y-gpio.md` (aprobado, opción C del comité). Arquitectura: `doc/arquitectura/2026-11-28-efectos-y-gpio.md` (DA-1 a DA-12, aprobada). Diseño del código existente: `doc/diseno/firmware-duxman-led.md`.
- **Estado del documento:** cuestionado
- **Creado:** 2026-11-28
- **Cuestionamiento:** acta de las dos rondas en «Cambios» de este documento; la entrada de la memoria de decisiones (`doc/decisiones-arquitectura.md`) la escribe el Orquestador al aprobarse.

## Resumen

Se construyen 17 de las 20 propuestas del documento de origen (E1–E5, E7, E8, R1–R5, G1–G4, G6) en tres entregas con UAT, versión SemVer y CHANGELOG propios, más una fase F0 de preparación (documentación unificada, baseline en ESP32 DevKit, entorno `native` y extracción de la lógica de píxel). La entrega 1 corrige lo visible (suma saturada, blur simétrico, ganancia reactiva, transiciones, cuarta salida de Audio Spectrum), añade el diagnóstico (`showCount`, volcado por Serie) y cierra dos de las tres carreras del streaming (buffers y modo `sync`); la del driver no se corrige, se documenta (decisión del usuario, 2026-11-29), y el frame de otro tamaño se descarta. La 2 valida pines, choques, salidas y presupuesto en ESP32 y hace visible lo que el arranque restauró. La 3 cambia el render interno (buffer lógico persistente, estelas, gamma, tabla de salida con el brillo, R3, R2 con puerta, R4). G6 va en una fase propia y cortable.

## Alcance

**Incluye:** los 38 RF (36 + RF-37 y RF-38 de la ampliación del 2026-11-29) y los RNF del análisis, repartidos como dice su columna «Entrega»: F1 (RF-3, 4, 6, 7, 8, 9, 28, 30 y el cierre de dos carreras de RF-1), F2 (RF-15 a 21, 27, 31 a 34), F3 (RF-1, 2, 5, 10 a 14, 29, 35 a 38) y F4 (G6: RF-22 a 26). F0 es habilitadora.

**No incluye:** FFT, bandas por filtros y cualquier cambio del procesado de audio (opción A del usuario, 2026-11-29); G5, G7, E6; G1 a G4 en ESP32-C3 y S3 (quedan como hoy); pruebas en placa de C3, S3 y del perfil Gledopto; compilar los entornos de RNF-6 mientras sigan comentados en `platformio.ini`; segmentos virtuales, nuevos efectos, OTA, gamma configurable, lectura del sensor de temperatura, recuperación de `gpio` sin reflashear; un `ledCount` fuera del rango del tipo (PQ-2: queda como hoy).

**Fuera de este documento** (pendientes de la propuesta de unificación `doc/propuesta-unificacion-docs.md`, candidatos a tareas futuras; no se fasean): F3 core/full (separación del sistema de archivos, pospuesta por el usuario); RAM mínima del baseline y tamaño de compilación de esp32s3 (se conservan como registro en T-02); efectos F3–F5 del roadmap (grouping/spacing, overlays, simulación de audio, presets, reverse/mirror del roadmap, freeze frame, metadatos por efecto); fases siguientes de la wiki (OTA con rollback, segmentos virtuales, editor de presets, sensores); causa y margen reales de la pila en OpenAPI (`dux-control`); reducir `docs/wiki/Roadmap.md` a un enlace y verificar que Postman cubre `/metrics` (propuestos y no encargados); archivar `docs/DUXMAN LED — Propuestas de efectos y GPIO.md` en `doc/analisis/` cuando el análisis cierre.

## Requisitos

| ID | Requisito | Origen en el análisis |
|---|---|---|
| RF-1 | E1+R1: un buffer lógico persistente por salida con color por píxel, creado al configurar; el canvas es una vista; el streaming no escribe en memoria liberada (30 s de DDP con una reconfiguración por segundo: sin reinicio y `heapMinFreeBytes` baja ≤ 2048 B). El cierre de las carreras (DA-5) va en la entrega 1; el resto, en la 3. **Decisión del usuario, 2026-11-29:** la carrera del driver (DA-5 (a)) no se corrige: se documenta como limitación conocida (T-19, T-22, T-65); el descarte del frame de otro tamaño (DA-5 (d)) se hace sin ese mutex (T-19). Por tanto el criterio de 30 s de DDP con reconfiguración (UAT-1) no está garantizado: se mide y se anota en T-65, no bloquea (PQ-4; el Analista ya ajustó RF-1 y UAT-1). | §Requisitos funcionales RF-1 |
| RF-2 | E1: estela persistente en Gradient Meteor, Scanning Pulse y Triple Chase: canal = `max(fondo, estela)`, atenuación por tiempo (`fade = 24 − 6·levelNorm` por 25 ms), vuelta al fondo en ≤ 60 pasos; barrido V 0..255 × fade 18..24. | RF-2 |
| RF-3 | E2: `addPixel` satura cada canal en 255; byte alto a 0. | RF-3 |
| RF-4 | E3: `blur` con núcleo de 3 puntos simétrico; byte alto a 0. | RF-4 |
| RF-5 | E4: gamma 2,2 (tabla existente) en toda salida con color por píxel, salvo el streaming. | RF-5 |
| RF-6 | E5: `reactiveGain(min,max)` dentro de [min,max] del llamador; ganancia total nunca por encima del brillo elegido (tope B/255 en la entrega 1, 1 en la 3). | RF-6 |
| RF-7 | E7: la transición guarda el frame saliente sin límite de potencia ni gamma y mezcla sobre frames sin limitar; el límite se aplica una vez. | RF-7 |
| RF-8 | E7: como mucho un `show()` por salida y ciclo, también en transición. | RF-8 |
| RF-9 | E8: Audio Spectrum con 4 salidas dibuja también la cuarta. | RF-9 |
| RF-10 | R1: tabla por canal al enviar (gamma, brillo global, brillo propio, límite) en el orden de RN-3; el brillo global deja de aplicarse en los efectos y en `scaleRgb`. | RF-10 |
| RF-11 | R2: tablas en lugar de `sinf`/`cosf`/`powf` en Lava Flow, Polar Ice y Trig Ribbon, solo si se cumple la puerta de medida; diferencia ≤ 2 sobre 255. | RF-11 |
| RF-12 | R3: sacar de los bucles lo que no cambia entre píxeles; volcados idénticos con `audioLevel` 0 y 200. | RF-12 |
| RF-13 | R4: no llamar a `show()` si el frame no cambió; refresco de 1000 ms; detector de 32 bits por salida. | RF-13 |
| RF-14 | R5: memoria de render reservada al configurar, 0 reservas en `renderFrame`; fallo de reserva rechaza con `insufficient_memory` y conserva lo anterior; capacidad `max(ledCount, pico)`. | RF-14 |
| RF-15 | G1 (ESP32): validación de pines con la tabla de RN-9; un valor fuera del rango del tipo se rechaza. | RF-15 |
| RF-16 | G1 (ESP32): pines de solo entrada 34 a 39 rechazados como salida. | RF-16 |
| RF-17 | G2 (ESP32): pin de arranque (0, 2, 12, 15) aceptado con aviso `boot_pin_output_<i>` en `warnings`. | RF-17 |
| RF-18 | G3 (ESP32): choque entre salida LED, pines I2S del micrófono y sensor de temperatura rechazado sobre la configuración completa, `pin_conflict_<a>_<b>`. | RF-18 |
| RF-19 | G4 (ESP32): más de 4 salidas se rechaza con `too_many_outputs`. | RF-19 |
| RF-20 | G4 (ESP32): presupuesto de LEDs, `led_budget_exceeded`, y criterios de heap tras la configuración máxima. | RF-20 |
| RF-21 | G1–G4: errores nuevos con el formato vigente, avisos en `warnings` aparte, códigos en el OpenAPI. | RF-21 |
| RF-22 | G6: opción por salida «invertir sentido». | RF-22 |
| RF-23 | G6: opción por salida «desplazamiento de inicio». | RF-23 |
| RF-24 | G6: opción por salida «brillo propio». | RF-24 |
| RF-25 | G6: opción por salida «espejo». | RF-25 |
| RF-26 | G6: las cuatro opciones por API y perfiles, persistidas, con valores neutros si faltan. | RF-26 |
| RF-27 | Micrófono: pines validados solo con micrófono activo; perfil Gledopto solo en ESP32; perfil por defecto neutro en C3 y S3. | RF-27 |
| RF-28 | Diagnóstico: `showCount` por salida en `/metrics` y volcado por Serie de los píxeles tal como salen al bus. | RF-28 |
| RF-29 | Streaming: brillo global, límite, G6 y R4; sin gamma; redondeo al más cercano. | RF-29 |
| RF-30 | Entorno `native` con Unity para la lógica que no depende del hardware. | RF-30 |
| RF-31 | Arranque con datos inválidos (ESP32): degrada por salida, conserva el resto de `gpio` y las demás secciones; perfil inválido descartado; Gledopto solo en ESP32. | RF-31 |
| RF-32 | `bootWarnings` en `GET /api/v1/state`: hasta 8 códigos, sin persistir. | RF-32 |
| RF-33 | `configRejectedCount` en `/metrics`; el reset no lo pone a cero. | RF-33 |
| RF-34 | `heapLargestBlockBytes` en `/metrics`. | RF-34 |
| RF-35 | Bandera de depuración por Serie solo con `DUX_DEBUG`: reloj congelado, semilla y `audioLevel` fijos. | RF-35 |
| RF-36 | Golden de los 13 efectos de `visual-only` a brillo 30, 120 y 255, comparado byte a byte. | RF-36 |
| RF-37 | Documentación de audio (ampliación 2026-11-29, opción A): `README.md`, `docs/wiki/Architecture.md`, `docs/wiki/Configuration-Schema.md` y las páginas de ayuda de la interfaz dejan de prometer FFT y espectro de frecuencias y describen el audio como nivel (RMS), beat y peak hold. No se añade FFT. | RF-37 (ampliación 2026-11-29), RN-17 |
| RF-38 | `fftSize` reservado (ampliación 2026-11-29): `microphone.fftSize` se conserva sin efecto; `PATCH /microphone` con 512 responde 200 y con un valor fuera de {256, 512, 1024, 2048} responde `invalid_microphone_fft_size`, como hoy; la documentación y la interfaz dicen que no tiene efecto. | RF-38 (ampliación 2026-11-29), RN-17 |
| RNF-1 | Rendimiento en ESP32 DevKit con las escenas del baseline: `fps` ≥ 40, `frameTimeAvgUs` ≤ 8000, `frameTimeMaxUs` ≤ 15000. | §Requisitos no funcionales RNF-1 |
| RNF-2 | R2 (si se hace): mediana de `frameTimeAvgUs` posterior menor que la anterior en más que la dispersión; se anota, no bloquea. | RNF-2 |
| RNF-3 | `heapFreeBytes` ≥ 30000 B y `heapLargestBlockBytes` ≥ mayor buffer + 8192 B con la configuración máxima. | RNF-3 |
| RNF-4 | `renderStackWords` ≥ 128. | RNF-4 |
| RNF-5 | Con un efecto 10 min, `heapMinFreeBytes` baja ≤ 2048 B respecto a los 60 s. | RNF-5 |
| RNF-6 | Al cerrar cada entrega, `pio run -e esp32dev` termina con 0 errores. Mientras `esp32c3supermini`, `esp32s3`, `esp32c3supermini_fastled` y `esp32c3supermini_digital` sigan comentados en `platformio.ini`, no se exige su compilación; el que esté activo al cerrar una entrega o al publicar una versión posterior vuelve a exigirse, también con 0 errores. Solo `esp32dev` se prueba en placa. | RNF-6 |
| RNF-8 | 50 ciclos de `PATCH /gpio` (1500 → 10 → 1500) en 60 min: `heapMinFreeBytes` baja ≤ 2048 B; se anota en la entrega 2 y bloquea desde la 3. | RNF-8 |

## Decisiones técnicas

| ID | Decisión | Alternativa descartada y por qué |
|---|---|---|
| DT-1 | Fases = entregas del comité: F1, F2 y F3 son las tres entregas (entregables, con UAT, versión y CHANGELOG propios). F0 prepara. F4 es G6 en fase propia para cortarla sin tocar F3; si se corta, sus cinco tareas pasan a `descartada` y el documento se cierra en F3. La versión de la entrega 3 se fija al cerrar F3; si se hace G6, F4 libera una versión más. | G6 dentro de F3: 28 tareas en una fase entregable y UAT única; cortar sería descartar cinco tareas dentro de ella. Riesgo reconocido (Cuestionador #7): F2 y F3 tienen 22 y 23 tareas con un solo cierre; si el usuario prefiere puntos de control a mitad de entrega, se refasea partiendo cada una en una fase no entregable y otra entregable (dos cierres más). **Riesgo aceptado por escrito por el usuario el 2026-11-29.** |
| DT-2 | F0 solo con lo habilitador: unificación de `docs/`, baseline en `esp32dev` antes de tocar código (RS-8), entorno `native` y extracción de las operaciones de píxel actuales con su caracterización (diseño Z-1, Z-2, Z-3, Z-7). | Caracterizar dentro de cada entrega (como sugiere la tabla «Impacto» de la arquitectura): mezcla refactor y corrección en una tarea, contra el test de atomicidad. |
| DT-3 | Tareas de driver, efectos, API y arranque: «Pruebas: manual: <casos PF-n>» (decisión del usuario del 2026-12-01): verificación en ESP32 DevKit con el paso escrito en «Verificación», porque su lógica no es ejecutable en native (RI-21), más la compilación de DT-15 y los casos UAT de la verificación de fase. Según «Pruebas de cada tarea» de `tareas.instructions.md`, el Probador funcional escribe el guion de esos casos, el usuario lo ejecuta y el Probador lo valora: la tarea no está `hecha` sin ese informe en «apto». Los casos citados salen de `doc/pruebas/2026-11-29-efectos-y-gpio/plan.md`. **Informe de una tarea** (cuestionado el 2026-12-01; lo acepta el usuario al aprobar el cambio): el script se lanza con `--caso` por cada PF citado y sin `--nivel fase` (que aplaza los casos «en entrega»); la tarea está en «apto» si todos sus casos citados salen «pasa» y la «Valoración del probador» lo declara, aunque el veredicto global del arnés sea «incompleto» por los no seleccionados. La regresión queda para el cierre de fase. **Condición de inicio:** una tarea a la que le falta un caso, o con un caso cuyo esperado no puede cumplirse con su ficha, no empieza hasta que el Probador lo escribe o corrige en el plan y el script, y la ficha cita su ID. Faltan: T-29, T-30, T-47, T-48, T-51, T-56 y T-57 (PF-89 recorre los tres efectos), el diff de T-26, el choque entre secciones de T-41, los volcados a `audioLevel` 0 y 200 de T-60 y Trig Ribbon en T-63. Por corregir: PF-38 y PF-62 (esperan rechazar valores que RF-38 y PQ-2 dejan ignorados como hoy), PF-51 a PF-55 y PF-57 (no envían `profileId` y el perfil Gledopto de fábrica sobrescribe los pines, `Config.cpp:488-490`) y PF-46, PF-53, PF-54, PF-58 (sin ficha que lo cite; cierre de F2) y PF-63 en lo que decida PA-6. T-12, ya `hecha`, conserva como comprobación la del usuario del 2026-11-29, sin informe del Probador (excepción pendiente de que el usuario la acepte). «tdd» solo donde hay lógica pura en `dux_logic` (también la decisión de envío de R4, la regla de degradación del arranque y el registro de avisos: T-25, T-39, T-50). `no aplica` se reserva a documentación, configuración, medición y revisión de código. | «Pruebas: placa: <procedimiento>» (PA-3, vigente del 2026-11-29 al 2026-12-01): evitaba una sesión del Probador por tarea, pero `arduino.instructions.md` y `tools/check_tareas.py` ya no la recogen (acta de cierre de F0, #1) y el usuario decidió cambiar las fichas en vez de restaurarla. «no aplica» en esas tareas: dejaría su comportamiento sin valorar. |
| DT-14 | RF-37 y RF-38 (ampliación sin FFT) en una tarea propia de F3, T-73, anterior a T-67: solo cambia textos de documentación, ayuda de la interfaz y la descripción de `fftSize` en el OpenAPI; el código de validación no cambia. | Meterlas en T-67: seis criterios y mezcla de la liberación con cambios de la interfaz y del OpenAPI (test de atomicidad). Sumarlas a T-04: T-04 es de F0 y estos requisitos son de la entrega 3 (UAT-38 y UAT-39 se miden con el firmware de esa entrega). |
| DT-13 | Los scripts que hablan con la placa (`tools/test-api.py`, `tools/api_referencia.py`, `tools/ddp_emisor.py`, `tools/golden_efectos.py`) los lanza el usuario en su terminal o los autoriza él en `.agentes/autorizados.json`; su salida queda en `log/` y el programador la lee. Donde una ficha diga que se ejecutan contra la placa o que «habla con la placa (lo pregunta el arnés)», rige esta decisión (Cuestionador #10: un script que hace HTTP o UDP no rodea la prohibición de red). | Que el agente los lance con «lo pregunta el arnés»: contradice la regla de T-06. |
| DT-4 | Entrega 1 en el orden de la arquitectura: C-1 y `native` antes de corregir (T-09 a T-11); volcado (T-14) antes de RF-7 y RF-8; DA-5 en dos tareas (T-19 y T-20), una por carrera cerrada, independientes del resto; T-18 (carrera del driver) descartada por decisión del usuario del 2026-11-29: solo se documenta (aviso en T-19, limitación en T-22); el descarte del frame de otro tamaño pasa a T-19. | Una sola tarea para DA-5: dos cierres con dos verificaciones distintas. Tomar el mutex de CoreState en el streaming (T-18): descartado por el usuario. |
| DT-5 | DA-4 en una sola tarea (T-15): quitar el `show()` de los 22 efectos y ponerlo en el gestor es un cambio mecánico único. | Dos tareas (13 visuales, 9 de audio): estado intermedio con dos `show()` por ciclo (RF-8 incumplido). |
| DT-6 | Entrega 3 en escalones que nunca duplican brillo ni gamma: tabla de salida con gamma y brillo 255 neutro (T-51), transición dentro de `show()` (T-52), brillo global en la tabla (T-53) y streaming sin gamma (T-54). La mezcla de transición no escribe en el buffer lógico, para no destruir las estelas (DA-9). | Mover gamma, brillo, transición y streaming en una tarea: más de 30 archivos y ninguna verificación intermedia. |
| DT-7 | RF-35 (bandera) es la primera tarea de funcionalidad de F3 y no se corta: RF-12 y RF-36 la necesitan (RI-20). Solo G6 es cortable. | Bandera al final y cortable (optimista:P-5): retira los criterios byte a byte de RF-12 y RF-36. |
| DT-8 | Cada entrega termina con dos tareas: medir (RNF-1, 3, 4, 5, 6 y, en F2 y F3, RNF-8, contra el baseline de T-06; RS-9) y preparar la liberación (versión con `tools/version.py`, CHANGELOG, wiki, README). La documentación del proyecto va ahí; cada tarea documenta su código en su cabecera. | Documentar la wiki en cada tarea: fragmenta una documentación que se publica. |
| DT-9 | R2 es condicional: T-61 mide la puerta; si no se cumple, el Orquestador pide refasear y T-62 y T-63 pasan a `descartada`. RF-11 y RNF-2 siguen cubiertos por T-61. | Fasear R2 como obligatoria: contradice la puerta de RF-11. |
| DT-10 | Ver DA-2 y DA-12: librería local `firmware/lib/dux_logic/` y entorno `native` que no hereda la placa. | Ver ALT-4 y DA-12 del documento de arquitectura. |
| DT-11 | Ver DA-3, DA-4 y DA-11: `frameColors_` sin límite, `show()` único con `showOutput(i)` y `showCount`, volcado por Serie. | Ver el documento de arquitectura. |
| DT-12 | Ver DA-5 (b) y (c) (carreras del streaming, entrega 1 por PQ-1; (a) no se hace, decisión del usuario del 2026-11-29: el mutex de CoreState en el streaming no se añade y la carrera se documenta; (d) se mantiene sin ese mutex, en T-19), DA-6, DA-7, DA-8 y DA-10 (validación, presupuesto, arranque y memoria) y DA-9 (etapa de salida). | Ver el documento de arquitectura. |
| DT-15 | Compilación exigida (RNF-6; ver DA-12): donde el documento pide compilar para la placa se ejecuta `pio run -e esp32dev` y, además, `pio run -e <entorno>` de cada entorno de RNF-6 que esté sin comentar en `platformio.ini` en ese momento, también al publicar una versión posterior. Los comentados no se compilan ni se descomentan para probar; lo propio de C3 y S3 se comprueba por revisión de código o en `native` (RI-25, aceptado por el usuario el 2026-11-29). Si al cerrar una entrega hay un entorno de C3 o S3 activo y compila, de esa placa el CHANGELOG solo dice que no está probada en placa. Al reactivar un entorno se cumple además DA-12 (comparar su configuración resuelta con la del último commit en que estuvo activo y `py -3 tools/version.py --check`; hoy `BuildProfile.h` no coincide con el resto de sitios, así que `--check` se exige desde el primer `--write` de T-22). | Seguir exigiendo los cinco entornos: cuatro están comentados por decisión del usuario del 2026-11-29. |
| DT-16 | PQ-6 (usuario, 2026-11-29): la matriz de la CI pasa a `[esp32dev]` en una tarea propia, T-74, en F0 y dependencia de T-07 (que vuelve a modificar `platformio.ini`) y de T-22 (primera etiqueta de entrega); entra en el mismo commit que el `platformio.ini` con los entornos comentados, o antes: ningún commit lleva ese `platformio.ini` sin T-74. La matriz recoge solo los de `esp32c3supermini`, `esp32dev` y `esp32s3` que estén activos (no entran `native`, depuración ni variantes de backend); al reactivar `esp32c3supermini` o `esp32s3` se repone en ella. | Dentro de T-22: llega tarde para los `push` a `main` y los pull request, y mezcla CI con liberación. Calcular la matriz desde `platformio.ini`: descartada en la arquitectura (párrafo «CI»). |

## Preguntas abiertas

| ID | Pregunta | Bloquea |
|---|---|---|
| PA-1 | **Cerrada (usuario, 2026-11-29): ya hizo el cambio en `.agentes/`.** Planteamiento original: `.agentes/politica.json` da al Probador `test/**` y no `firmware/test/**` (el guardián compara la ruta desde la raíz del repositorio, así que `firmware/test/x` no casa con `test/**`), y el programador de firmware no tiene `firmware/test/**` en `no_escribe`. Sin cambio, el Probador no puede escribir las pruebas de las tareas tdd y el programador sí podría tocarlas. ¿Se añade `firmware/test/**` a `escribe` de `probador-funcional` y a `no_escribe` de `programador-arduino`? (`.agentes/` es zona protegida: lo hace el usuario.) | — |
| PA-3 | **Cerrada (usuario, 2026-11-29): opción A.** Se declara la práctica «Pruebas: placa: <procedimiento>» (verificación en ESP32 DevKit con el paso escrito en la ficha) para las tareas de firmware que solo se verifican en placa; DT-3 la cita. Hecho por el usuario (2026-11-29): práctica escrita con fecha en `arduino.instructions.md` y `tools/check_tareas.py` acepta `placa:`. **Sustituida (usuario, 2026-12-01):** ninguno de los dos archivos la recoge ya; el usuario decidió cambiar las fichas a «Pruebas: manual:» en vez de restaurar el soporte «placa:» (DT-3). | — |
| PA-4 | **Cerrada (usuario, 2026-11-29): sustituir.** `pin_conflict_output_<a>_output_<b>` sustituye a `duplicate_pin_outputs_<j>_<i>` (`Config.cpp:666-671`); es de uso propio, sin compatibilidad. Va a T-27 y al CHANGELOG (T-44). | — |
| PA-5 | **Cerrada (usuario, 2026-11-29): ya creó `.agentes/version.json`.** Planteamiento original: `tools/version.py` lo necesita; `.agentes/` es zona protegida. T-05 conserva su propuesta de sitios por si hace falta contrastarla. | — |
| PA-2 | **Cerrada (usuario, 2026-11-29): manda RF-1.** Un frame de tamaño distinto a la configuración vigente se descarta (no se rellena ni se recorta). Está en DA-5 (d) del documento de arquitectura (2026-11-29). **Vigente sin el mutex (usuario y Orquestador, 2026-11-29): la carrera del driver (DA-5 (a)) no se corrige, pero el descarte del frame de otro tamaño (DA-5 (d)) se mantiene sin tomar el mutex de CoreState; lo implementa T-19 y lo revisa T-65.** | — |
| PA-6 | Abierta (acta del Cuestionador, 2026-12-01; plan de pruebas P-5). En ESP32, un `pin`, un pin del micrófono o un `ledCount` de tipo no numérico (texto, decimal, booleano, lista u objeto) hoy se ignora en silencio (`Config.cpp:179-203`). Lo mismo pasa con un pin del micrófono o del sensor de temperatura fuera de −1..127 (−2, 200, 256; `Config.cpp:179-190`, `:477-481` y `:728`). ¿Siguen así (se corrige el esperado de PF-46, PF-53, PF-54, PF-58 y PF-63) o se rechazan (cambio de conducta que entra en los «Hecho cuando» y en el CHANGELOG)? RF-15 solo fija el rechazo de un pin de salida fuera del rango del tipo. | T-27, T-37, T-38 |

## Fases

| Fase | Objetivo | Entregable comprobable | Verificación de fase | Entregable | Estado |
|---|---|---|---|---|---|
| F0 | Preparar: unificar `docs/`, medir el baseline en ESP32 DevKit, crear el entorno `native`, extraer la lógica de píxel con su caracterización y dejar la matriz de la CI en `esp32dev` | `docs/` unificado, baseline de 5 escenas, `pio test -e native` en verde con la caracterización, matriz de la CI en `[esp32dev]` | Casos PF por preparar por el Probador: compilación de `esp32dev` y de los entornos de RNF-6 activos (DT-15), `pio test -e native`, enlaces de `docs/` resueltos, matriz de la CI en `[esp32dev]`, sin `native` (T-74, DT-16) | no | cerrada |
| F1 | Entrega 1 · Correcciones visibles, diagnóstico y dos carreras del streaming (la del driver se documenta) | Suma saturada, blur simétrico, ganancia con tope, transición sin doble límite, un `show()` por ciclo, cuarta salida, `showCount`, volcado por Serie, buffers del streaming protegidos y modo `sync` sin lectura cruzada | UAT-3, 4, 6, 7, 8, 9, 28 y 30 (parte 1); métricas de las cinco escenas contra T-06, cada uno de los 22 efectos con volcado no vacío y `tools/test-api.py`; RNF-1, 3 (heap libre), 4, 5 y 6 medidos en T-21 | sí | pendiente |
| F2 | Entrega 2 · Validación del ESP32 | Tabla de pines, avisos, choques, límite de salidas y presupuesto, micrófono, arranque que degrada, `bootWarnings`, `configRejectedCount`, `heapLargestBlockBytes` | UAT-15 a 21, 27, 30 (parte 2), 31, 32, 33, 34 y 37 (solo se mide y anota); regresión de F1 y de la API contra la referencia de T-23 | sí | pendiente |
| F3 | Entrega 3 · Render interno | Buffer lógico persistente, estelas, gamma, tabla de salida con brillo, streaming por la tabla, R3, R2 con puerta, R4, bandera de depuración y golden | UAT-1, 2, 5, 10 a 14, 29, 30 (parte 3), 35, 36, 37 (ya bloquea), 38 y 39; regresión; RNF-1 a 6 y 8 medidos en T-66 | sí | pendiente |
| F4 | G6 · Opciones por salida (cortable) | Invertir, desplazar, brillo propio y espejo por salida, por API y perfiles | UAT-22 a 26 y regresión de F3 (RNF-1) | sí | pendiente |

## Tablero

| ID | Fase | Tarea | Rol | Nivel | Depende de | Estado |
|---|---|---|---|---|---|---|
| T-01 | F0 | Fusionar los documentos históricos en la memoria de decisiones | programador-arduino | trivial | — | hecha |
| T-02 | F0 | Mover las medidas de la auditoría F0 a baseline | programador-arduino | trivial | — | hecha |
| T-03 | F0 | Borrar los tres documentos ya migrados | programador-arduino | normal | T-01, T-02 | hecha |
| T-04 | F0 | Corregir la documentación obsoleta de docs/ | programador-arduino | trivial | — | hecha |
| T-05 | F0 | Actualizar RELEASE_CHECKLIST al estándar de versión | programador-arduino | trivial | T-74 | hecha |
| T-06 | F0 | Capturar el baseline en ESP32 DevKit | programador-arduino | normal | — | hecha |
| T-07 | F0 | Crear el entorno native con la librería dux_logic | programador-arduino | relevante | T-06, T-74 | hecha |
| T-08 | F0 | Extraer las operaciones de píxel a la librería | programador-arduino | normal | T-07 | hecha |
| T-74 | F0 | Dejar la matriz de la CI en esp32dev | programador-arduino | relevante | — | hecha |
| T-09 | F1 | Sumar con saturación en addPixel | programador-arduino | normal | T-08 | hecha |
| T-10 | F1 | Hacer simétrico el blur del lienzo | programador-arduino | normal | T-09 | hecha |
| T-11 | F1 | Limitar la ganancia reactiva al brillo elegido | programador-arduino | normal | T-10 | hecha |
| T-12 | F1 | Contar los show() por salida en el driver | programador-arduino | normal | T-06 | hecha |
| T-13 | F1 | Exponer showCount en las métricas | programador-arduino | normal | T-12 | hecha |
| T-14 | F1 | Volcar los píxeles de una salida por Serie | programador-arduino | normal | T-12, T-13 | hecha |
| T-15 | F1 | Llamar a show() una sola vez por ciclo | programador-arduino | normal | T-12, T-13, T-14 | hecha |
| T-16 | F1 | Guardar el frame sin límite de potencia | programador-arduino | relevante | T-14, T-15 | hecha |
| T-17 | F1 | Dibujar la cuarta salida de Audio Spectrum | programador-arduino | normal | T-14, T-15 | hecha |
| T-18 | F1 | Cerrar la carrera del driver en el streaming | programador-arduino | relevante | T-06 | descartada: el usuario decidió el 2026-11-29 no corregir esa carrera y solo documentarla |
| T-19 | F1 | Proteger los buffers del streaming al redimensionarlos | programador-arduino | relevante | T-06 | hecha |
| T-20 | F1 | Publicar el render externo como booleano atómico | programador-arduino | relevante | T-19 | hecha |
| T-21 | F1 | Medir el rendimiento de la entrega 1 | programador-arduino | normal | T-11, T-13, T-16, T-17, T-20 | hecha |
| T-22 | F1 | Preparar la liberación de la entrega 1 | programador-arduino | normal | T-21, T-74 | hecha |
| T-75 | F1 | Quitar la barra del nombre del zip en la CI | programador-arduino | normal | T-74 | por verificar |
| T-23 | F2 | Guardar como referencia las respuestas actuales de la API | programador-arduino | normal | — | bloqueada: desarrollo firmware: escala semanal |
| T-24 | F2 | Crear las reglas de pin de la placa en la librería | programador-arduino | relevante | T-07 | bloqueada: desarrollo firmware: escala semanal |
| T-25 | F2 | Crear las reglas de validación entre secciones | programador-arduino | normal | T-24 | bloqueada: desarrollo firmware: escala semanal |
| T-26 | F2 | Separar el parseo de la validación en GpioConfig | programador-arduino | normal | T-23 | bloqueada: desarrollo firmware: escala semanal |
| T-27 | F2 | Validar los pines de salida con la tabla de la placa | programador-arduino | relevante | T-24, T-25, T-26 | bloqueada: desarrollo firmware: escala semanal |
| T-28 | F2 | Rechazar más de cuatro salidas en ESP32 | programador-arduino | relevante | T-27 | bloqueada: desarrollo firmware: escala semanal |
| T-29 | F2 | Mover los picos por salida a la base del driver | programador-arduino | normal | — | bloqueada: desarrollo firmware: escala semanal |
| T-30 | F2 | Devolver el resultado de configure con vuelta atrás | programador-arduino | relevante | T-29 | bloqueada: desarrollo firmware: escala semanal |
| T-31 | F2 | Añadir heapLargestBlockBytes a las métricas | programador-arduino | normal | — | bloqueada: desarrollo firmware: escala semanal |
| T-32 | F2 | Crear el validador de hardware común | programador-arduino | relevante | T-25, T-26, T-29 | descartada: unida a T-33 (sin verificación propia) |
| T-33 | F2 | Aplicar el validador en las rutas PATCH de hardware | programador-arduino | relevante | T-25, T-26, T-27, T-29, T-30 | bloqueada: desarrollo firmware: escala semanal |
| T-34 | F2 | Aplicar el validador en config/all, perfiles e importación | programador-arduino | relevante | T-28, T-33 | bloqueada: desarrollo firmware: escala semanal |
| T-35 | F2 | Contar las configuraciones rechazadas | programador-arduino | normal | T-34 | bloqueada: desarrollo firmware: escala semanal |
| T-36 | F2 | Medir el tope de LEDs del DevKit | programador-arduino | normal | T-29, T-30, T-31 | bloqueada: desarrollo firmware: escala semanal |
| T-37 | F2 | Rechazar la configuración que supera el presupuesto | programador-arduino | relevante | T-34, T-36 | bloqueada: desarrollo firmware: escala semanal |
| T-38 | F2 | Ajustar el micrófono a las reglas de ESP32 | programador-arduino | relevante | T-24 | bloqueada: desarrollo firmware: escala semanal |
| T-39 | F2 | Publicar los avisos de arranque en bootWarnings | programador-arduino | normal | T-07 | bloqueada: desarrollo firmware: escala semanal |
| T-40 | F2 | Desactivar al arrancar la salida inválida | programador-arduino | relevante | T-25, T-27, T-28, T-39 | bloqueada: desarrollo firmware: escala semanal |
| T-41 | F2 | Resolver al arrancar los conflictos de hardware | programador-arduino | relevante | T-33, T-37, T-40 | bloqueada: desarrollo firmware: escala semanal |
| T-42 | F2 | Adaptar los perfiles de arranque a ESP32 | programador-arduino | relevante | T-27, T-38, T-39 | bloqueada: desarrollo firmware: escala semanal |
| T-43 | F2 | Medir el rendimiento de la entrega 2 | programador-arduino | normal | T-35, T-37, T-38, T-41, T-42 | bloqueada: desarrollo firmware: escala semanal |
| T-44 | F2 | Preparar la liberación de la entrega 2 | programador-arduino | normal | T-43 | bloqueada: desarrollo firmware: escala semanal |
| T-45 | F3 | Caracterizar el streaming actual con un frame de rampa | programador-arduino | normal | T-14 | bloqueada: desarrollo firmware: escala semanal |
| T-46 | F3 | Crear la bandera de escena determinista | programador-arduino | normal | T-14 | bloqueada: desarrollo firmware: escala semanal |
| T-47 | F3 | Hacer persistente el buffer lógico del driver | programador-arduino | relevante | T-45 | bloqueada: desarrollo firmware: escala semanal |
| T-48 | F3 | Convertir el lienzo en vista del buffer lógico | programador-arduino | normal | T-46, T-47 | bloqueada: desarrollo firmware: escala semanal |
| T-49 | F3 | Quitar las reservas del render | programador-arduino | normal | T-48 | bloqueada: desarrollo firmware: escala semanal |
| T-50 | F3 | Crear la tabla de salida en la librería | programador-arduino | normal | T-07 | bloqueada: desarrollo firmware: escala semanal |
| T-51 | F3 | Aplicar la tabla de salida con gamma al enviar | programador-arduino | relevante | T-47, T-50 | bloqueada: desarrollo firmware: escala semanal |
| T-52 | F3 | Mezclar la transición dentro de show() | programador-arduino | relevante | T-49, T-51 | bloqueada: desarrollo firmware: escala semanal |
| T-53 | F3 | Aplicar el brillo global solo en la tabla | programador-arduino | normal | T-52 | bloqueada: desarrollo firmware: escala semanal |
| T-54 | F3 | Enviar el streaming por la tabla sin gamma | programador-arduino | relevante | T-53 | bloqueada: desarrollo firmware: escala semanal |
| T-55 | F3 | Crear el paso de estela por tiempo en la librería | programador-arduino | normal | T-08 | bloqueada: desarrollo firmware: escala semanal |
| T-56 | F3 | Dar estela persistente a Gradient Meteor | programador-arduino | normal | T-48, T-52, T-55 | bloqueada: desarrollo firmware: escala semanal |
| T-57 | F3 | Dar estela persistente a Scanning Pulse | programador-arduino | normal | T-56 | bloqueada: desarrollo firmware: escala semanal |
| T-58 | F3 | Dar estela persistente a Triple Chase | programador-arduino | normal | T-57 | bloqueada: desarrollo firmware: escala semanal |
| T-59 | F3 | Capturar el golden de los 13 efectos | programador-arduino | normal | T-46, T-49, T-54, T-58 | bloqueada: desarrollo firmware: escala semanal |
| T-60 | F3 | Sacar de los bucles los cálculos fijos del frame | programador-arduino | normal | T-59 | bloqueada: desarrollo firmware: escala semanal |
| T-61 | F3 | Medir la puerta de R2 | programador-arduino | normal | T-60 | bloqueada: desarrollo firmware: escala semanal |
| T-62 | F3 | Crear las tablas de R2 en la librería | programador-arduino | normal | T-61 | bloqueada: desarrollo firmware: escala semanal |
| T-63 | F3 | Sustituir las llamadas trigonométricas por tablas | programador-arduino | normal | T-62 | bloqueada: desarrollo firmware: escala semanal |
| T-64 | F3 | Omitir show() cuando el frame no cambia | programador-arduino | relevante | T-51, T-61 | bloqueada: desarrollo firmware: escala semanal |
| T-65 | F3 | Revisar el streaming contra el criterio de RF-1 | programador-arduino | normal | T-54 | bloqueada: desarrollo firmware: escala semanal |
| T-66 | F3 | Medir el rendimiento de la entrega 3 | programador-arduino | normal | T-60, T-63, T-64, T-65 | bloqueada: desarrollo firmware: escala semanal |
| T-67 | F3 | Preparar la liberación de la entrega 3 | programador-arduino | normal | T-66, T-73 | bloqueada: desarrollo firmware: escala semanal |
| T-73 | F3 | Retirar de la documentación la promesa de FFT | programador-arduino | normal | — | bloqueada: desarrollo firmware: escala semanal |
| T-68 | F4 | Crear la correspondencia de G6 en la librería | programador-arduino | normal | T-50 | bloqueada: desarrollo firmware: escala semanal |
| T-69 | F4 | Admitir las opciones por salida en la configuración | programador-arduino | normal | — | bloqueada: desarrollo firmware: escala semanal |
| T-70 | F4 | Aplicar la geometría de G6 al enviar | programador-arduino | relevante | T-68, T-69 | bloqueada: desarrollo firmware: escala semanal |
| T-71 | F4 | Aplicar el brillo propio de cada salida | programador-arduino | normal | T-69, T-70 | bloqueada: desarrollo firmware: escala semanal |
| T-72 | F4 | Preparar la liberación de G6 | programador-arduino | normal | T-71 | bloqueada: desarrollo firmware: escala semanal |

## Fichas

### T-01 · Fusionar los documentos históricos en la memoria de decisiones

- **Requisitos:** habilitadora
- **Objetivo:** `doc/decisiones-arquitectura.md` contiene el contenido vivo de `docs/MEMORIA_PROYECTO.md` y las decisiones de `docs/CONTEXT_TRANSFER_FROM_MONOREPO.md`, para poder borrarlos (T-03).
- **Archivos:** modificar `doc/decisiones-arquitectura.md` · no tocar los originales (se borran en T-03), `doc/analisis/**`, `doc/arquitectura/**`, `doc/diseno/**`
- **Hecho cuando:**
  - [x] Cada sección de `docs/MEMORIA_PROYECTO.md` (Objetivo, Stack, Pilares, Decisiones clave, Flujo, Riesgos, Prioridades y los ocho hitos de F1 a v1.0.0-beta1) figura en la memoria con su texto sin reescribir, bajo un encabezado de histórico con su fecha; las entradas existentes no cambian.
  - [x] Las decisiones de `CONTEXT_TRANSFER_FROM_MONOREPO.md` (firmware como repositorio principal, repositorios resultantes, método de separación y convenciones) figuran como una entrada propia, con su origen.
  - [x] Los pendientes de MEMORIA (F3 core/full pospuesta y la pila de OpenAPI) quedan escritos como decisiones o riesgos de la memoria; `doc/ESTADO.md` no se toca (lo genera el Orquestador).
  - [x] La línea «Pendiente (tarea aparte): fusionar aquí `docs/MEMORIA_PROYECTO.md`» desaparece.
- **Pruebas:** no aplica: documentación
- **Verificación:** manual · `Grep` de cada encabezado de MEMORIA en `doc/decisiones-arquitectura.md` (todos presentes) y revisión de que el texto coincide con el original.
- **Riesgo y autorización:** ninguno (solo añade texto; el borrado de los originales es T-03).
- **Notas:** `docs/CONTEXT_TRANSFER_FROM_MONOREPO.md` es de 43 líneas; `MEMORIA_PROYECTO.md` tiene los hitos desde la línea 49. Entrada con fecha de hoy (2026-11-28) y, para el histórico, la fecha original de cada hito.
- **Ejecución:** 2026-11-29 · programador-arduino. Modificado solo doc/decisiones-arquitectura.md: tres entradas añadidas al final (2026-11-28 · Histórico de docs/MEMORIA_PROYECTO.md, con su texto literal y cada encabezado un nivel más bajo; 2026-11-28 · Separación del monorepo, desde CONTEXT_TRANSFER_FROM_MONOREPO.md completo con su origen; 2026-11-28 · Pendientes heredados: F3 core/full pospuesta como decisión y margen de pila de controlTask con OpenAPI como riesgo abierto). Entradas existentes sin cambios; originales, doc/ESTADO.md, doc/analisis, doc/arquitectura y doc/diseno sin tocar. Verificación manual: Grep de los 16 encabezados de MEMORIA (8 secciones + Hitos recientes + 7 hitos F1..v1.0.0-beta1) en la memoria: 16/16; texto copiado del original sin reescribir. Desviación: la línea «Pendiente (tarea aparte): fusionar aquí docs/MEMORIA_PROYECTO.md» ya no existía (se perdió al sobrescribirse el archivo, ver la nota de reposición del 2026-11-29); el criterio 4 se cumple sin editar. Añadida una nota en la entrada de la separación: las convenciones que nombran docs/MEMORIA_PROYECTO.md y este documento quedan superadas por esta memoria.

### T-02 · Mover las medidas de la auditoría F0 a baseline

- **Requisitos:** habilitadora
- **Objetivo:** las medidas y pendientes vivos de `docs/CORE_FULL_F0_AUDIT.md` existen en `docs/baseline/`, para poder borrar el original (T-03).
- **Archivos:** crear `docs/baseline/MEDIDAS-CORE-FULL-F0.md` · no tocar `docs/CORE_FULL_F0_AUDIT.md`, `docs/CORE_FULL_BUILD_PLAN.md`
- **Hecho cuando:**
  - [x] El nuevo archivo recoge sin reescribir las medidas: baseline de filesystem (§7), baseline reproducible de firmware (§8) y la incidencia de entorno de `pio` fuera del PATH (§9).
  - [x] Recoge los pendientes vivos: RAM mínima del baseline y tamaño de compilación de `esp32s3`.
  - [x] «Ejecución» lista qué secciones del original no se migran (auditoría funcional `home` → API, matriz de paridad, hallazgos) y por qué, para que el usuario lo vea antes de T-03.
- **Pruebas:** no aplica: documentación
- **Verificación:** manual · `Grep` de las cifras de §7 y §8 del original en el archivo nuevo (todas presentes).
- **Riesgo y autorización:** ninguno.
- **Notas:** el original tiene secciones 1 a 10 (`## 7. Baseline de filesystem actual`, `## 8. Baseline reproducible de firmware`, `## 9. Incidencia de entorno`). El resto es histórico de una auditoría ya cerrada.
- **Ejecución:** 2026-11-29 · programador-arduino. Creado docs/baseline/MEDIDAS-CORE-FULL-F0.md con el texto literal de §7 (baseline de filesystem), §8 (baseline de firmware, artefactos y su lista de pendientes) y §9 (incidencia de pio fuera del PATH) del original, y una sección «Pendientes vivos»: baseline reproducible de RAM y salida size de esp32s3. Original y CORE_FULL_BUILD_PLAN.md sin tocar. Verificación manual: Grep de las 17 cifras de §7 y §8 en el archivo nuevo: todas presentes. No se migran, por ser histórico de una auditoría ya cerrada (F0 de core/full, 2026-09-16) cuyo contenido está superado o vive en otro sitio: §Estado y §1 Resultado ejecutivo (resumen de la auditoría); §2 Acciones de home y su payload, §3 Matriz de paridad home→API, §4 Estado configurable del motor y §5 Rutas API (inventario de un momento; la fuente vigente es el código, docs/wiki/API-v1.md y /api/v1/openapi.json); §6 Hallazgos H1-H4 (acciones para F1 de core/full; su seguimiento es de CORE_FULL_BUILD_PLAN.md); §10 Criterio de cierre F0 (solo su único punto abierto, la RAM, se migra como pendiente vivo); última frase de §9 (conclusión de la auditoría, no medida). Si el usuario quiere conservar alguna de estas secciones, debe decirlo antes de T-03.

### T-03 · Borrar los tres documentos ya migrados

- **Requisitos:** habilitadora
- **Objetivo:** `docs/` ya no contiene `MEMORIA_PROYECTO.md`, `CONTEXT_TRANSFER_FROM_MONOREPO.md` ni `CORE_FULL_F0_AUDIT.md`, y ningún enlace vivo apunta a ellos.
- **Archivos:** modificar `README.md` (línea 215), `docs/CORE_FULL_BUILD_PLAN.md` (línea 413) · borrar `docs/MEMORIA_PROYECTO.md`, `docs/CONTEXT_TRANSFER_FROM_MONOREPO.md`, `docs/CORE_FULL_F0_AUDIT.md` · no tocar `docs/wiki/**`, `doc/diseno/**`
- **Hecho cuando:**
  - [x] Los tres archivos no existen.
  - [x] El README enlaza `doc/decisiones-arquitectura.md` donde enlazaba la memoria técnica.
  - [x] El enlace de `CORE_FULL_BUILD_PLAN.md:413` apunta a `docs/baseline/MEDIDAS-CORE-FULL-F0.md`.
  - [x] Ningún archivo de `docs/`, `README.md` ni `CHANGELOG.md` contiene ya esos tres nombres.
- **Pruebas:** no aplica: documentación y borrado
- **Verificación:** manual · `Grep` de `MEMORIA_PROYECTO|CONTEXT_TRANSFER|CORE_FULL_F0_AUDIT` en `docs/`, `README.md` y `CHANGELOG.md`: sin resultados.
- **Riesgo y autorización:** borrado de esos tres archivos, autorizado por el usuario el 2026-11-28 (encargo) después de migrar el contenido vivo; solo esos tres. La orden de borrado la pregunta el arnés.
- **Notas:** `doc/diseno/firmware-duxman-led.md` cita los tres nombres (líneas 10, 14, 69, 150, 294): esa carpeta es del Ingeniero inverso y no se edita aquí; se avisa en «Ejecución» para que el Orquestador se lo encargue.
- **Ejecución:** 2026-11-30 · programador-arduino. Comprobado antes de borrar: los tres archivos estaban versionados y sin cambios pendientes (git status vacío), recuperables con git. Borrados con git rm docs/MEMORIA_PROYECTO.md, docs/CONTEXT_TRANSFER_FROM_MONOREPO.md y docs/CORE_FULL_F0_AUDIT.md (borrado preparado en el índice, sin commit). README.md:215 enlaza ahora doc/decisiones-arquitectura.md; el enlace del registro de F0 en CORE_FULL_BUILD_PLAN.md (línea 418, no 413) apunta a baseline/MEDIDAS-CORE-FULL-F0.md. Desviación: docs/baseline/MEDIDAS-CORE-FULL-F0.md (no listado en Archivos) citaba el nombre del original en su línea 3; se cambió por «el documento de auditoría F0 de docs/ (borrado en T-03 y recuperable desde el historial de git)» para cumplir el criterio 4. Verificación manual: Grep de MEMORIA_PROYECTO|CONTEXT_TRANSFER|CORE_FULL_F0_AUDIT en docs/, README.md y CHANGELOG.md: sin resultados; Glob de los tres archivos: no existen. Para el Orquestador: siguen citando esos nombres doc/decisiones-arquitectura.md (histórico, correcto), doc/funcional/funcional-duxman-led.md, doc/tecnica/diseno-duxman-led.md, doc/propuesta-unificacion-docs.md, pruebas/funcionales/efectos-y-gpio/run.py y graphify-out/ (generado); fuera del alcance de T-03.

### T-04 · Corregir la documentación obsoleta de docs/

- **Requisitos:** habilitadora
- **Objetivo:** los enlaces rotos, las versiones obsoletas y las tres discrepancias conocidas entre documentación y código quedan corregidos o marcados.
- **Archivos:** modificar `CHANGELOG.md` (líneas 145-149) · `firmware/config/release-info.json` (líneas 61 y 64) · `docs/wiki/Configuration-Schema.md`, `docs/wiki/Home.md`, `docs/wiki/Architecture.md`, `docs/wiki/API-v1.md` (versión de la cabecera), `docs/wiki/FAQ.md` (línea 19) · `docs/baseline/HOW-TO-BASELINE.md` (línea 226) · `docs/CORE_FULL_BUILD_PLAN.md` (líneas 279-290) · no tocar nada más de `docs/wiki/` (no renombrar ni borrar: se publica)
- **Hecho cuando:**
  - [x] `CHANGELOG.md` no enlaza `docs/wiki/Release-History.md` ni `docs/old/…` (no existen o están ignorados).
  - [x] `release-info.json` no apunta a `docs/palettes.md` ni a `wiki/Development/Sync-Test-Plan.md` (apunta a `docs/wiki/Palettes.md` o se quita la línea).
  - [x] Las cuatro páginas de la wiki con «Version» dicen la versión vigente de `platformio.ini` (1.0.0-beta1) en lugar de v0.6.3-alpha; el historial «Completado en v0.6.3-alpha» de `Roadmap.md` no cambia.
  - [x] El ejemplo de `HOW-TO-BASELINE.md:226` usa el patrón `BASELINE_v<versión>_<fecha>.md` en lugar de `v0.4.0_2026-07-29`.
  - [x] Las tres discrepancias llevan una nota «Discrepancia conocida» en su sitio: `API-v1.md` (los valores fuera de rango no producen cambios parciales: `/config/gpio` los ignora), `API-v1.md:168` y `FAQ.md:19` (Serial no devuelve los errores de validación) y `CORE_FULL_BUILD_PLAN.md` §4.x (formato `error:{code,field,message}` no implementado).
- **Pruebas:** no aplica: documentación
- **Verificación:** manual · `Grep` de `0\.6\.3-alpha|Release-History|docs/old|palettes\.md|Sync-Test-Plan` en `docs/`, `CHANGELOG.md`, `README.md` y `firmware/config/`: solo queda el historial de Roadmap y de los CHANGELOG antiguos; `git status` muestra que ningún archivo de `docs/wiki/` se renombra ni se borra.
- **Riesgo y autorización:** ninguno de comportamiento (`release-info.json` no lo lee el firmware: sin referencias en `firmware/src`).
- **Notas:** origen: «Enlaces rotos» y «Discrepancias» de `doc/propuesta-unificacion-docs.md`. Las notas de discrepancia describen el estado de hoy; las entregas 2 y 3 las revisan en sus tareas de liberación (T-44, T-67).
- **Ejecución:** 2026-11-30 · programador-arduino. Archivos: CHANGELOG.md (se quitan las rutas docs/old/* y el enlace a docs/wiki/Release-History.md del bloque Historical Releases; se conserva el indice), firmware/config/release-info.json (docs/palettes.md -> docs/wiki/Palettes.md; se quita la linea de wiki/Development/Sync-Test-Plan.md, que no existe), docs/wiki/API-v1.md, Architecture.md, Configuration-Schema.md y Home.md (v0.6.3-alpha -> v1.0.0-beta1), docs/baseline/HOW-TO-BASELINE.md (patron BASELINE_v<version>_<fecha>.md), notas 'Discrepancia conocida' en API-v1.md (Respuestas y errores: /config/gpio ignora fuera de rango; Notas de implementacion: Serial sin errores de validacion), FAQ.md (Serial) y CORE_FULL_BUILD_PLAN.md §5 'Respuesta recomendada' (formato error:{code,field,message} no implementado). Verificacion: Grep del patron de la ficha en docs/, CHANGELOG.md, README.md y firmware/config/ deja solo Roadmap.md:3 (historial) y CHANGELOG.md:91, 136, 144 y 149 (entradas historicas, sin enlaces); git status: solo M en docs/wiki, ningun renombrado ni borrado. Desviacion: la discrepancia del formato de error esta en §5 del plan, no en §4.x como dice la ficha; las lineas citadas se localizaron por contenido.

### T-05 · Actualizar RELEASE_CHECKLIST al estándar de versión

- **Requisitos:** habilitadora
- **Objetivo:** `docs/RELEASE_CHECKLIST.md` sigue el estándar de `tools/version.py` y concuerda con los sitios que declara `.agentes/version.json`, también en el commit de liberación.
- **Archivos:** modificar `docs/RELEASE_CHECKLIST.md` · no tocar `.agentes/**` (zona protegida), `platformio.ini`, `firmware/config/release-info.json`, `firmware/src/core/BuildProfile.h`, `README.md` ni `CHANGELOG.md`
- **Hecho cuando:**
  - [x] El paso «Preparar versión» usa `python.exe tools/version.py` en este orden: simular, `--write` (con `--nivel`, o con `--set` si hay desfase previo entre sitios), entrada del CHANGELOG y `--check`; ningún sitio declarado se edita a mano.
  - [x] Ese paso nombra como sitios los que declara `.agentes/version.json` (`platformio.ini`, `firmware/config/release-info.json` y `firmware/src/core/BuildProfile.h`) y dice que la versión de `README.md` no está declarada y se revisa a mano.
  - [x] El `git add` del paso de commit incluye esos tres archivos y `CHANGELOG.md`, y dice que `README.md` se añade solo si cambia.
  - [x] Se conserva el paso del CHANGELOG (`## [X.Y.Z] - AAAA-MM-DD`) y se aclara que `git push`, la etiqueta y el workflow los hace el usuario (el agente no hace `git push`).
  - [x] Los pasos de GitHub Actions y de assets esperan solo el job `build` de `esp32dev` y un zip en la release, y dicen que se repone cada entorno al reactivarlo (PQ-6, T-74); el job `build` se comprueba en verde tras el `push` a `main` antes de crear la etiqueta.
- **Pruebas:** no aplica: documentación
- **Verificación:** manual · `Grep` en `docs/RELEASE_CHECKLIST.md` de cada `archivo` de `.agentes/version.json` y de `CHANGELOG.md`: las cuatro rutas aparecen completas en la línea de `git add` y las tres declaradas en «Preparar versión»; lectura del checklist sin edición manual de esos sitios y con los jobs de la matriz del workflow.
- **Riesgo y autorización:** ninguno: no se ejecuta `version.py --write` ni `git`. `.agentes/version.json` ya existe y solo lo edita el usuario.
- **Notas:** si `.agentes/version.json` declara otros sitios al ejecutar la tarea, manda el archivo. `version.py` actualiza también las líneas comentadas de `platformio.ini` (C3 y S3). Hoy `BuildProfile.h` difiere del resto: `--nivel` se niega hasta el primer `--set` (DT-15). `--check` falla si el CHANGELOG no tiene la entrada de la versión, y `version.py` no la escribe. La insignia de `README.md` (línea 3) escribe cada guion de la versión doblado (`1.0.0--beta1`). Ver «Versión y fecha del producto» en `proceso-comun.instructions.md`.
- **Ejecución:** 2026-11-30 · programador-arduino. Archivo: docs/RELEASE_CHECKLIST.md reescrito. Paso 1 lista los tres sitios de .agentes/version.json (sin cambios respecto a la ficha) y el orden simular -> --write (--nivel, o --set X.Y.Z si hay desfase) -> entrada CHANGELOG -> --check, sin edicion manual; README.md no declarado, revision a mano con la nota de la insignia. Paso 3: git add con las cuatro rutas completas (README.md solo si cambia), git push lo hace el usuario y el job build del push a main se comprueba en verde antes de la etiqueta. Paso 4: etiqueta y su push, del usuario. Pasos 5 y 6: solo build esp32dev y un zip, con reposicion de C3/S3 al reactivar su env (PQ-6, T-74), coherente con la matriz del workflow (linea 29). Opciones de version.py contrastadas con sus add_argument. Verificacion: Grep de las cuatro rutas -> las tres declaradas en lineas 12-14 y las cuatro en la linea 41 (git add). No se ejecuto version.py ni git. Ejemplo de cabecera del CHANGELOG cambiado de 0.6.5-beta a 1.0.0-beta.2 (ilustrativo).

### T-06 · Capturar el baseline en ESP32 DevKit

- **Requisitos:** RNF-1, RNF-4
- **Objetivo:** existe un baseline reproducible de `/api/v1/metrics` en ESP32 DevKit con el código de hoy (`b36faff`), antes de tocar código.
- **Archivos:** crear `docs/baseline/BASELINE_v1.0.0-beta1_<fecha>.md` (copia de la plantilla) · modificar `docs/baseline/test-scenes.json` (añadir polar_ice y trig_ribbon) · no tocar `firmware/**`
- **Hecho cuando:**
  - [x] Las tres escenas de `test-scenes.json` (lava_flow, triple_chase, audio_neon_eq) y las dos nuevas (polar_ice, trig_ribbon) están medidas con las lecturas a los 10 s y 40 s tras `POST /metrics/reset`, con `fps`, `frameTimeAvgUs/MinUs/MaxUs`, `heapFreeBytes`, `heapMinFreeBytes` y `renderStackWords`.
  - [x] Lava Flow, Polar Ice y Trig Ribbon tienen tres mediciones a los 40 s, para la dispersión que usa la puerta de RF-11.
  - [x] Se anotan `GET /api/v1/hardware`, la placa y el commit de partida, y cada valor se compara con los límites de RNF-1 y RNF-4.
- **Pruebas:** no aplica: medición sin comportamiento que probar
- **Verificación:** placa · el usuario compila y sube con `pio run -e esp32dev -t upload`, aplica cada escena y pega las lecturas siguiendo `docs/baseline/HOW-TO-BASELINE.md`; el programador rellena el archivo y comprueba que no falta ninguna escena ni lectura.
- **Riesgo y autorización:** subir firmware (siempre lo pregunta el arnés). Las órdenes HTTP (`curl`, `Invoke-RestMethod`) están bloqueadas para los agentes: las lanza el usuario y pega la salida.
- **Notas:** RS-8 del análisis: el baseline publicado no indica la placa. Las dos escenas nuevas usan el mismo patrón que las existentes (brillo, `sectionCount`, `effectSpeed`, `effectLevel`, colores); el programador las propone y el usuario las valida al medirlas.
- **Ejecución:** 2026-11-29 · Medidas del usuario en ESP32 DevKit (ESP32-D0WD-V3, 240 MHz, 4 MB), salida 0 GPIO 16 con 256 WS2812B GRB, limite de potencia desactivado, fuente externa, commit b36faff; datos brutos en logs/baseline.json. Creado docs/baseline/BASELINE_v1.0.0-beta1_2026-11-29.md (11 pasadas, t10 y t40, sin MAC) y anadidas polar_ice y trig_ribbon a docs/baseline/test-scenes.json con los payloads aprobados. Dispersion t40 de frameTimeAvgUs: lava_flow mediana 26255 (46), polar_ice 29413 (58), trig_ribbon 31914 (152). Incumplen RNF-1 lava_flow, polar_ice, trig_ribbon y audio_neon_eq (fps 31-38, avg 26-32 ms, max 35-100 ms); RNF-4 se cumple en todas (2892-2924). triple_chase (128 fps) no comparable: renderTask (firmware/src/main.cpp:116) usa vTaskDelayUntil sin descartar el atraso; hallazgo nuevo sin corregir. Hipotesis sin comprobar: 26 ms frente a 7,7 ms de envio por el show() repetido (T-15); pico de la pasada 1 por el cambio de escena. No consta microfono en audio_neon_eq. Sin reinicios (uptimeMs creciente). Desviacion: referencia solo valida para 256 LEDs (decision del usuario 2026-11-29). No se toco firmware/**.

### T-07 · Crear el entorno native con la librería dux_logic

- **Requisitos:** RF-30, RNF-6
- **Objetivo:** `pio test -e native` corre una prueba de humo contra la librería local `firmware/lib/dux_logic/` sin cambiar la configuración de ninguna placa.
- **Archivos:** modificar `platformio.ini` · crear `firmware/lib/dux_logic/library.json`, `firmware/lib/dux_logic/src/dux_logic.h` · no cambiar ninguna opción efectiva de los `[env:*]` de placa ni descomentar los comentados · no tocar `firmware/src/**`, `firmware/test/**` (zona del Probador)
- **Hecho cuando:**
  - [x] `[platformio]` define `lib_dir = firmware/lib`.
  - [x] `[env:native]` usa `platform = native`, `test_framework = unity`, el mismo `-std` que la placa (leído de `pio run -e esp32dev -v`) y no hereda `framework`, plataforma de placa ni `lib_deps`.
  - [x] `pio test -e native` corre y pasa la prueba de humo del Probador.
  - [x] La configuración resuelta de los entornos de placa activos en `platformio.ini` al hacer la tarea (hoy solo `esp32dev`; los comentados no entran) es idéntica antes y después (`pio project config --json-output`): diff vacío adjunto en «Ejecución».
  - [x] `pio run -e esp32dev` termina con 0 errores (DT-15).
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15); `pio project config --json-output` antes y después con diff vacío en las opciones efectivas de `env:esp32dev` (fuera de ellas solo se admiten las diferencias de `lib_dir`, `env:native` y, si se mueve `[env]`, `esp32_common` y la clave `extends`).
- **Riesgo y autorización:** alta del entorno `native` y de Unity en `platformio.ini` (RS-7 del análisis): la autoriza el usuario al aprobar esta tarea. `pio project config` no está en el perfil: lo pregunta el arnés.
- **Notas:** DA-2 y DA-12. Cómo evitar la herencia de `[env]` lo decide el programador con las tres condiciones de los criterios (sobrescribir en el propio entorno o, si no basta, mover `[env]` a `[esp32_common]` con `extends` sin cambiar ninguna opción efectiva; en ese caso, el `extends = env` de los entornos comentados se cambia igual dentro del comentario, para que reactivarlos siga siendo quitar el `;`). `g++` ya está en el PATH (`F:\dev\mingw64\bin`, verificado el 2026-11-29); la prueba de humo está escrita en `firmware/test/test_native_smoke/` y falta registrar su rojo antes de implementar. La prueba de humo solo comprueba que el entorno compila y enlaza la librería; no fija ninguna API. La librería solo incluye `<stdint.h>`, `<stddef.h>`, `<string.h>` y `<math.h>`. PA-1 cerrada: el Probador ya puede escribir en `firmware/test/`.
- **Ejecución:** 2026-11-30 · platformio.ini: [platformio] lib_dir = firmware/lib; [env:native] con platform = native, framework y lib_deps vacios (anulan lo heredado de [env]; [env] no se movio, extends de esp32dev y de los comentados sin cambios), test_framework = unity, build_flags -std=gnu++11 (pio run -e esp32dev -v: 109 compilaciones C++ con -std=gnu++11, C con gnu99). Creados firmware/lib/dux_logic/library.json y src/dux_logic.h (solo stddef.h y stdint.h, sin API). pio test -e native: 3 test cases, 3 succeeded (instalo native@1.2.1 y Unity@2.6.1). pio project config --json-output antes y despues: env:esp32dev identico (diff vacio); solo se anaden platformio.lib_dir y env:native. pio run -e esp32dev: SUCCESS, 0 errores (con -v falla SCons al imprimir la orden de firmware.bin, TypeError _Null + str, fallo de la herramienta; sin -v compila). Verde registrado con tools/tdd.py (15 pruebas, huella intacta), con el pio de ~/.platformio/penv delante en el PATH: el pio del PATH (Python312/Scripts) esta roto (No module named platformio). No se toco firmware/src ni firmware/test.

### T-08 · Extraer las operaciones de píxel a la librería

- **Requisitos:** RF-30
- **Objetivo:** `addPixel`, `blur`, la atenuación, la curva de ganancia reactiva y la escala viven en `dux_logic` (C-1) con el comportamiento de hoy, fijado por pruebas de caracterización.
- **Archivos:** crear `firmware/lib/dux_logic/src/PixelOps.h`, `firmware/lib/dux_logic/src/PixelOps.cpp` · modificar `firmware/src/effects/EffectCanvas1D.cpp`, `firmware/src/effects/EffectEngine.cpp`, `firmware/src/effects/EffectEngine.h` · no tocar los efectos, `firmware/test/**`
- **Hecho cuando:**
  - [x] `PixelOps` contiene las operaciones con el comportamiento actual, sin corregir nada: 200 + 100 da 44; el blur arrastra la luz con pesos asimétricos; `reactiveGain` conserva `min(minGain,0.20)` y `max(maxGain,2.40)`.
  - [x] Las pruebas de caracterización del Probador (diseño C-1 a C-4: tabla de sumas en 0, 127, 128 y 255; `blur` de un píxel aislado en el centro y en los bordes; `fadeToBlackBy` y `clear`; ganancia con brillo {30, 50, 128, 255} × audio {0, 64, 128, 255} × reactivo {sí, no}) pasan en `native`.
  - [x] `EffectCanvas1D` y `EffectEngine` llaman a la librería; sin otro cambio de comportamiento.
  - [x] `pio run -e esp32dev` termina con 0 errores (DT-15).
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** ninguno (refactor sin cambio de comportamiento; las órdenes son del perfil).
- **Notas:** DA-2: «primero se extrae el comportamiento actual sin cambiarlo (caracterización) y después se corrige». Zonas frágiles del diseño: Z-1, Z-2, Z-3, Z-7. Los nombres internos de funciones y la partición en cabeceras son del programador. `EffectCanvas1D::blur` conserva por ahora su `new` temporal si lo tiene (RF-14 lo quita en T-49).
- **Ejecución:** 2026-12-01 · programador-arduino. Creados firmware/lib/dux_logic/src/PixelOps.h y PixelOps.cpp (namespace duxlogic: addPixel, clear, fadeToBlackBy, blur, reactiveGain, scaleColor, scaleColorFloat), copia literal del comportamiento actual: addPixel desborda modulo 256 (200+100=44), blur con los dos blendColor cruzados y su new temporal, clear sin enmascarar el byte alto, reactiveGain con min(minGain,0.20)/max(maxGain,2.40) con semantica de std::min/std::max. EffectCanvas1D.cpp delega clear, addPixel, fadeToBlackBy y blur (se mueven a la libreria sus blendChannel/blendColor anonimos); EffectEngine.cpp delega reactiveGain, scaleColor y scaleColorFloat. Sin tocar blur1D, addColor, addPixelSaturated ni fadeToBlackBy del motor (van por el driver), ni EffectEngine.h (no hizo falta), ni los efectos ni firmware/test. pio test -e native: 42 casos, 42 pasan (39 de test_pixel_ops). Verde registrado con tools/tdd.py (huella intacta), con C:/Users/duxma/.platformio/penv/Scripts/pio.exe. pio run -e esp32dev: SUCCESS, 0 errores y 0 avisos de la libreria (RAM 18,3 %, flash 43,8 %). Cabeceras estampadas con check_cabecera.py --estampar: 4 archivos, 0 errores.

### T-74 · Dejar la matriz de la CI en esp32dev

- **Requisitos:** RNF-6
- **Objetivo:** el workflow de compilación y release compila y publica solo los entornos de placa activos (hoy `esp32dev`), en lugar de pedir entornos comentados en `platformio.ini`.
- **Archivos:** modificar `.github/workflows/firmware-build-release.yml` (solo `jobs.build.strategy.matrix`, hoy líneas 22-28) · no tocar `platformio.ini`, el resto del workflow
- **Hecho cuando:**
  - [x] `matrix.environment` del job `build` contiene solo `esp32dev`.
  - [x] Un comentario junto a la matriz dice que `esp32c3supermini` y `esp32s3` se reponen cuando se reactiven en `platformio.ini`.
  - [x] Cada entorno de la matriz tiene su `[env:<entorno>]` sin comentar en `platformio.ini`.
  - [x] No cambia nada más del archivo: disparadores, permisos, pasos de `build` y job `release`.
- **Pruebas:** no aplica: configuración de la CI, sin comportamiento del firmware
- **Verificación:** manual · `Grep` de `^\[env:` en `platformio.ini` (hoy solo `[env:esp32dev]`) frente a la matriz; `git diff -- .github/workflows/firmware-build-release.yml` muestra solo líneas de la matriz y su comentario, con el sangrado YAML de la lista intacto.
- **Riesgo y autorización:** pérdida de funcionalidad aceptada por el usuario (PQ-6, 2026-11-29): los releases dejan de publicar los binarios de C3 y S3. El commit y el `git push` los hace el usuario.
- **Notas:** el job `release` depende de `build` (`needs: build`): con `esp32c3supermini` y `esp32s3` en la matriz y comentados en `platformio.ini`, ninguna etiqueta publica el release, y fallan también los `push` a `main` y los pull request (razonado en la arquitectura, párrafo «CI», no ejecutado). Entra en el mismo commit que el `platformio.ini` comentado o antes (DT-16). La ejecución real en GitHub Actions solo se ve tras el `push` del usuario; si falla, es un defecto.
- **Ejecución:** 2026-11-29 · matriz del job build reducida a esp32dev con comentario de reposicion de esp32c3supermini y esp32s3 (PQ-6). Verificacion manual: Grep ^[env: en platformio.ini da solo [env:esp32dev] (linea 45), igual que la matriz; git diff del workflow muestra solo la matriz y su comentario, sangrado YAML intacto. Pendiente fuera de la tarea: ver el job build en verde en GitHub Actions tras el push del usuario.

### T-09 · Sumar con saturación en addPixel

- **Requisitos:** RF-3, RF-30
- **Objetivo:** `addPixel` suma cada canal con saturación en 255 y deja el byte alto a 0.
- **Archivos:** modificar `firmware/lib/dux_logic/src/PixelOps.cpp` · no tocar `firmware/test/**`, los efectos
- **Hecho cuando:**
  - [x] 200 + 100 da 255; 100 + 100 da 200; 0 + 255 da 255 (RN-1, cálculo en 16 bits o más).
  - [x] Tras la operación el byte alto (0xFF000000) vale 0.
  - [x] La prueba de caracterización de T-08 que fijaba 44 queda sustituida por la nueva expectativa del Probador y `pio test -e native` pasa.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa; compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** cambia lo que se ve en Gradient Meteor y Scanning Pulse (UAT-3); anotar en CHANGELOG (T-22).
- **Notas:** corrige diseño Z-1. Gradient Meteor y Scanning Pulse son los dos efectos que usan `addPixel`.
- **Ejecución:** 2026-12-01 · programador-arduino. PixelOps.cpp: addPixel suma cada canal en 16 bits y recorta a 255 (helper addChannelSaturated, sin acarreo entre canales) y compone solo RGB, byte alto a 0; corrige Z-1. Fuera de la ficha, autorizado por el usuario (continuar): PixelOps.h, solo comentarios de addPixel y de la cabecera (ya no dice que desborda modulo 256). pio test -e native: verde registrado con tools/tdd.py (mismas pruebas del rojo, huella intacta) con C:/Users/duxma/.platformio/penv/Scripts/pio.exe. pio run -e esp32dev: SUCCESS, 0 errores (RAM 18,3 %, flash 43,8 %). Cabeceras estampadas con check_cabecera.py --estampar: 2 archivos, 0 errores. No se tocaron firmware/test ni los efectos. Pendiente fuera de la tarea: CHANGELOG (T-22) y UAT-3 en placa (Gradient Meteor y Scanning Pulse).

### T-10 · Hacer simétrico el blur del lienzo

- **Requisitos:** RF-4, RF-30
- **Objetivo:** `blur` mezcla cada píxel con sus dos vecinos con el mismo peso, sin arrastrar la luz hacia un lado.
- **Archivos:** modificar `firmware/lib/dux_logic/src/PixelOps.cpp` · no tocar `firmware/test/**`, los efectos
- **Hecho cuando:**
  - [x] Dado un píxel aislado de valor V sobre negro, con 5 o más píxeles, fuera de un extremo y `blurAmount` B, los dos vecinos reciben el mismo valor (RN-2: peso lateral ⌊B/2⌋, central 255 − B, divisor 255).
  - [x] En los extremos el vecino que falta es el propio píxel y B = 0 no cambia nada.
  - [x] El byte alto de cada píxel resultante vale 0 y la operación se hace en sitio, sin reservar memoria.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (blur 8, 32, 128 y 255 sobre un píxel aislado en el centro y en los bordes); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** cambia el aspecto de Scanning Pulse y de los demás usuarios de `blur` (UAT-4); anotar en CHANGELOG (T-22).
- **Notas:** corrige diseño Z-2; equivale a `EffectEngine::blur1D`. El `new` temporal de `EffectCanvas1D::blur` desaparece si la clase ya llama a la versión en sitio; si no, lo quita T-49.
- **Ejecución:** 2026-12-01 · programador-arduino. PixelOps.cpp: blur con nucleo simetrico de 3 puntos (RN-2: lateral B/2 truncado, central 255-B, una sola division por 255 en 32 bits), equivalente a EffectEngine::blur1D; en sitio y sin reservar memoria (guarda el anterior original en una variable; el siguiente aun no se ha escrito), extremos con el propio pixel, byte alto a 0; corrige Z-2. Se sustituyen los helpers anonimos blendChannel/blendColor (solo los usaba el blur; sin ellos no hay funcion sin uso) por blurChannel/blurPixel. EffectCanvas1D::blur ya delega en duxlogic::blur, asi que su new temporal desaparece aqui (T-49 no tiene que quitarlo en el lienzo). Fuera de la ficha, autorizado por el usuario (continuar): PixelOps.h, solo comentarios de blur y de la cabecera. pio test -e native: verde registrado con tools/tdd.py (mismas pruebas del rojo, huella intacta), 51 casos, 51 pasan, con C:/Users/duxma/.platformio/penv/Scripts/pio.exe. pio run -e esp32dev: SUCCESS, 0 errores ni avisos (RAM 18,3 %, flash 43,8 %). Cabeceras estampadas con check_cabecera.py --estampar: 2 archivos, 0 errores. No se tocaron firmware/test ni los efectos. Pendiente fuera de la tarea: CHANGELOG (T-22) y UAT-4 en placa (Scanning Pulse y demas usuarios de blur).

### T-11 · Limitar la ganancia reactiva al brillo elegido

- **Requisitos:** RF-6, RF-30
- **Objetivo:** `reactiveGain` respeta los `min` y `max` del llamador y la ganancia total aplicada al color nunca supera el brillo elegido.
- **Archivos:** modificar `firmware/lib/dux_logic/src/PixelOps.h`, `firmware/lib/dux_logic/src/PixelOps.cpp`, `firmware/src/effects/EffectEngine.cpp`, `firmware/src/effects/EffectEngine.h` · no tocar `firmware/test/**`, los efectos
- **Hecho cuando:**
  - [x] Los límites por defecto 0,30 y 1,30 se definen una sola vez, como constantes de `PixelOps.h` que usan `PixelOps.cpp` y los valores por defecto de `reactiveGain` en `EffectEngine.h`: un `Grep` de `0\.30f|1\.30f` en esos tres archivos y en `EffectEngine.cpp` solo encuentra las dos definiciones.
  - [x] `reactiveGain(0.3, 1.3)` devuelve 0,3 con audio 0 y 1,3 con audio 255 (antes del tope); los valores por defecto de la firma (0,30; 1,30) se conservan y el mínimo en silencio es el `min` del llamador.
  - [x] Con `reactiveToAudio` activo, cualquier `audioLevel` 0..255 y brillo B en {30, 50, 255}, la ganancia total en `scaleColor` y `scaleColorFloat` es ≤ B/255, también con los factores > 1 de los efectos (×1,35 de Stellar Twinkle, hasta ×1,35 de Trig Ribbon y Bouncing Physics): prueba con Stellar Twinkle a B = 50.
  - [x] Con `reactiveToAudio` apagado el resultado no cambia.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa; compilación · `pio run -e esp32dev` (DT-15); placa (UAT-6, en la verificación de fase) · brillo 30, música fuerte, Stellar Twinkle y Audio Spectrum: nunca por encima del brillo elegido.
- **Riesgo y autorización:** cambia lo que se ve en los efectos de audio; anotar en CHANGELOG (T-22).
- **Notas:** RN-4; PA-16 (se mantiene la doble modulación con solo el tope final) y PA-17 (la música puede realzar un píxel por encima de su valor sin audio, sin pasar del brillo elegido). Desde T-53 el tope pasa de B/255 a 1 porque el brillo lo aplica la tabla. Corrige diseño Z-7. La firma de `scaleColor`/`scaleColorFloat` la decide el programador. Objeción #5 del acta de cierre de F0 (2026-12-01): hoy cada límite está escrito en `EffectEngine.h:42` y en `PixelOps.cpp:44-45`, y al respetar T-11 los límites del llamador podrían divergir; `EffectEngine.h` incluye entonces `PixelOps.h`, y los nombres de las constantes los decide el programador.
- **Ejecución:** 2026-12-02 · programador-arduino. Archivos: firmware/lib/dux_logic/src/PixelOps.h, PixelOps.cpp (1.1.0), firmware/src/effects/EffectEngine.h, EffectEngine.cpp (1.1.0). Constantes duxlogic::kReactiveGainDefaultMin/Max (0.30f/1.30f) definidas solo en PixelOps.h; EffectEngine.h incluye PixelOps.h y las usa como valores por defecto de reactiveGain (Grep de 0.30f|1.30f en los cuatro archivos: solo las dos definiciones). reactiveGain usa los limites del llamador (corrige Z-7). Tope RN-4 al final con audio reactivo: min(B/255, max(0, ganancia pedida * reactiva)); sin audio reactivo, clamp01 como antes. Firma: se sustituye duxlogic::scaleColorFloat de 4 parametros por la de 5 con brightness (borrado autorizado por el usuario, «te autorizo todo», 2026-11-30); unico llamador EffectEngine::scaleColorFloat, que pasa state_.brightness; la firma publica de EffectEngine no cambia y los efectos no se tocan. Verificacion: tools/tdd.py verde con pio test -e native (VERDE registrado, doc/pruebas/unitarias/2026-11-28-efectos-y-gpio/T-11.json); pio run -e esp32dev SUCCESS (RAM 18.3 %, flash 43.8 %); check_cabecera --git --estampar 0 errores. Pendiente: UAT-6 en placa en la verificacion de fase; nota de CHANGELOG en T-22.

### T-12 · Contar los show() por salida en el driver

- **Requisitos:** RF-28, RF-8
- **Objetivo:** `LedDriver::show()` recorre las salidas activas, envía cada una con `showOutput(i)` y cuenta los envíos reales por salida.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp`, `firmware/src/drivers/LedDriverNeoPixelBus.h`, `firmware/src/drivers/LedDriverNeoPixelBus.cpp`, `firmware/src/drivers/LedDriverFastLed.h`, `firmware/src/drivers/LedDriverFastLed.cpp`, `firmware/src/drivers/LedDriverDigital.h`, `firmware/src/drivers/LedDriverDigital.cpp` · no tocar los efectos, `firmware/test/**`
- **Hecho cuando:**
  - [x] `LedDriver::show()` deja de ser virtual y llama a la virtual `bool showOutput(i)` de cada salida activa.
  - [x] `showCount[i]` sube solo si `showOutput` devolvió `true`; un bus no creado o una salida que FastLED no controla devuelven `false`.
  - [x] El contador se puede leer y poner a cero desde fuera del driver (lo usan T-13 y el reset de métricas).
  - [x] `pio run -e esp32dev` termina con 0 errores (DT-15) y en placa un efecto Fijo sigue encendiendo la tira como antes.
- **Pruebas:** manual: sin caso PF propio (comprobada por el usuario el 2026-11-29, ver «Ejecución») · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); placa · subir `esp32dev`, aplicar el efecto Fijo y ver la tira encendida igual que en el baseline; revisión de código (con FastLED comentado, DT-15) · firma `showOutput` con `override` en `LedDriverFastLed.h` y `.cpp`, sin `show()` redeclarado, y lectura de su bloque `#if` de FastLED, con el resultado en «Ejecución».
- **Riesgo y autorización:** cambia la jerarquía virtual del driver (DA-4); sube firmware (lo pregunta el arnés).
- **Notas:** DA-4 y DT-11. Ocho archivos de producción porque el cambio de la jerarquía virtual debe compilar en los tres backends a la vez; partirlo dejaría trozos que no compilan. Con su entorno comentado, lo que queda bajo `#if DUX_LED_BACKEND == DUX_LED_BACKEND_FASTLED` no lo compila `esp32dev` (DT-15, RI-25 aceptado); el cambio de ese backend se escribe igual. En esta tarea cada efecto sigue llamando a `show()`: la jerarquía no cambia cuándo se llama, solo cómo se cuenta.
- **Ejecución:** 2026-11-29 · Código en el commit b906df7 (reingenieria): LedDriver.h/.cpp (show() no virtual, showOutput(i) virtual pura, showCount(i) y resetShowCounts()), LedDriverNeoPixelBus, LedDriverFastLed y LedDriverDigital (.h/.cpp) con showOutput override. Compilación: pio run -e esp32dev (PlatformIO 6.2.0 de penv) SUCCESS, 0 errores, RAM 18,3 %, Flash 43,7 %. Revisión de código FastLED (DT-15): showOutput con override en LedDriverFastLed.h:20 y definido en .cpp:118, sin show() redeclarado; su bloque #if FastLED devuelve false si no inicializado, sin píxeles o si la salida no es la del pin DUX_LED_PIN, y llama a FastLED.show() una vez por show() solo para la salida activa. NeoPixelBus devuelve false si el bus no se creó; Digital, si la salida no es digital. Placa: el usuario confirmó el 2026-11-29 («comprobado funciona») que el efecto Fijo enciende la tira en el ESP32 DevKit; verificación hecha por el usuario, no por el agente. Sin desviaciones respecto a la ficha.

### T-13 · Exponer showCount en las métricas

- **Requisitos:** RF-28
- **Objetivo:** `GET /api/v1/metrics` incluye `showCount` por salida y `POST /api/v1/metrics/reset` lo pone a cero.
- **Archivos:** modificar `firmware/src/services/RenderMetricsService.h`, `firmware/src/services/RenderMetricsService.cpp`, `firmware/src/api/ApiService.cpp`, `firmware/src/api/ApiService.h`, `firmware/src/main.cpp` · no tocar el driver
- **Hecho cuando:**
  - [x] `/metrics` devuelve `showCount` como array de enteros sin signo, uno por salida, leído con el mutex de CoreState tomado.
  - [x] `POST /metrics/reset` lo pone a cero como al resto de métricas de render.
  - [x] El esquema OpenAPI de `/metrics` incluye el campo y el comando por Serie devuelve lo mismo.
- **Pruebas:** manual: PF-06, PF-40 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · leer `/metrics` dos veces con 10 s de diferencia con un efecto en marcha: la diferencia es el número de `show()` del intervalo (más de 0); tras el reset vale 0; `python.exe tools/test-api.py --url http://<ip> --non-interactive` sigue pasando.
- **Riesgo y autorización:** añade un campo a la API (solo se añade). `tools/test-api.py` habla con la placa: lo pregunta el arnés.
- **Notas:** diseño `RenderMetricsService.cpp:86-93`. Documentación wiki del campo en T-22. Cableado (refaseo 2026-12-02, C-17 usa C-6): `ledDriver` está en un namespace anónimo de `main.cpp` y `ApiService` no lo recibía. Esta tarea añade `LedDriver &ledDriver` al constructor de `ApiService` (miembro `ledDriver_`) y lo pasa desde `main.cpp:49`; T-14 reutiliza esa referencia. Sin singleton ni global nuevo. No cambia ninguna otra firma pública.
- **Ejecución:** 2026-12-02 · programador-arduino. Archivos: firmware/src/api/ApiService.h, ApiService.cpp, firmware/src/main.cpp, firmware/src/services/RenderMetricsService.h, RenderMetricsService.cpp (todos 1.1.0); driver sin tocar. ApiService recibe LedDriver &ledDriver (miembro ledDriver_, ultimo parametro del constructor) y main.cpp le pasa ledDriver; sin singleton ni global nuevo. ApiService::buildMetricsJson copia showCount(i) de las outputCount() salidas configuradas (indice = salida; una inactiva vale 0) con state_.lock() tomado y serializa fuera del mutex; ApiService::resetMetrics hace gRenderMetrics.reset() y resetShowCounts() con el mutex. HTTP GET /metrics, POST /metrics/reset y las ordenes Serie equivalentes usan esas dos funciones, asi que devuelven lo mismo. RenderMetricsService::toJson(const uint32_t*, uint8_t) con valores por defecto: el servicio no depende del driver; showCount siempre presente (array vacio si no hay salidas). OpenAPI: nuevo esquema RenderMetrics (showCount array de integer uint32, minimum 0) referenciado por la respuesta 200 de /metrics. Verificacion: pio run -e esp32dev (penv) SUCCESS, RAM 18.3 %, flash 43.8 %; check_cabecera --git --estampar 0 errores. Pendiente del usuario: subir firmware y la verificacion en placa (dos lecturas de /metrics con 10 s, reset a 0, PF-06, PF-40) y tools/test-api.py --non-interactive. Nota: la ficha dice uno por salida y PF-06 dice una entrada por salida activa; se devuelve una por salida configurada (las desactivadas a 0) para que el indice coincida con la salida.

### T-14 · Volcar los píxeles de una salida por Serie

- **Requisitos:** RF-28
- **Objetivo:** una orden por Serie imprime los N primeros píxeles de una salida tal como salen al bus.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp`, `firmware/src/drivers/LedDriverNeoPixelBus.h`, `firmware/src/drivers/LedDriverNeoPixelBus.cpp`, `firmware/src/drivers/LedDriverFastLed.h`, `firmware/src/drivers/LedDriverFastLed.cpp`, `firmware/src/drivers/LedDriverDigital.h`, `firmware/src/drivers/LedDriverDigital.cpp`, `firmware/src/api/ApiService.cpp`, `firmware/src/api/ApiService.h`, `firmware/src/main.cpp` · no tocar los efectos
- **Hecho cuando:**
  - [x] `GET /api/v1/debug/pixels {"output":<i>,"count":<n>}` existe solo por Serie, con `n` de 1 a 300, y responde `{"ok":true,"output":<i>,"pixels":[[r,g,b],…]}` (con `w` en RGBW) en orden lógico de color, tal como están en el bus tras el límite de potencia.
  - [x] Una salida o un `n` fuera de rango responde `invalid_parameter`; la orden no está registrada en HTTP.
  - [x] El temporal de hasta 300 × 4 B se reserva con `new (std::nothrow)` antes de tomar el mutex (si devuelve `nullptr`, responde `insufficient_memory` sin tomarlo), se copia con el mutex tomado y se imprime fuera de él.
  - [x] `insufficient_memory` figura en el enum de `errorResponse` del OpenAPI.
- **Pruebas:** manual: PF-09, PF-10, PF-11, PF-12 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · con el monitor serie, pedir 10 píxeles de la salida 0 con un efecto Fijo de color conocido y comprobar que los bytes coinciden con el color y el límite configurados; pedir `count` 0 y 301 y ver `invalid_parameter`; compilación · `pio run -e esp32dev` (DT-15); revisión de código (con FastLED comentado, DT-15) · firma `readBusPixel` con `override` y su bloque `#if` en `LedDriverFastLed.*`, con el resultado en «Ejecución».
- **Riesgo y autorización:** añade una orden de depuración por Serie (nada de HTTP); sube firmware (lo pregunta el arnés).
- **Notas:** DA-11. Imprimir 300 píxeles a 115200 baudios tarda unos 0,35 s: por eso se copia con el mutex y se imprime fuera. Lo que se lee es lo que el backend envió, no un recálculo. En F3 el volcado sigue leyendo el bus (T-51 lo mantiene). Once archivos porque `readBusPixel` es virtual en los tres backends; no se separa. Depende de T-13 (refaseo 2026-12-02): T-13 inyecta `LedDriver &` en `ApiService` (`ledDriver_`); aquí solo se usa. Si en `main.cpp` no queda nada por tocar, se deja sin cambios.
- **Ejecución:** 2026-12-02 · programador-arduino. Archivos: firmware/src/drivers/LedDriver.h, LedDriverNeoPixelBus.h/.cpp, LedDriverFastLed.h/.cpp, LedDriverDigital.h/.cpp (cabeceras nuevas 1.0.0), firmware/src/api/ApiService.h y .cpp (1.2.0). LedDriver.cpp y main.cpp sin cambios (se reutiliza ledDriver_ de T-13). LedDriver: bool readBusPixel(uint8_t outputIndex, uint16_t pixelIndex, uint32_t &wrgb) const virtual pura, valor 0xWWRRGGBB. NeoPixelBus: NeoOutputBase::readPixel con bus_.GetPixelColor (orden logico, con limite de potencia ya aplicado; W real en RGBW). FastLED: lee gFastLedPixels (CRGB) de la salida activa, W=0. Digital: solo pixel 0, 0xFFFFFF si nivel > 0 (HIGH) y 0 si no (LOW). ApiService::printDebugPixels: orden solo Serie GET /api/v1/debug/pixels {output,count}; output y count deben ser enteros, output 0..3 y count 1..300 (si no, invalid_parameter; sin llave invalid_payload; JSON roto invalid_json); temporal new (std::nothrow) uint32_t[count] antes del mutex (nullptr -> insufficient_memory sin tomarlo); copia con state_.lock() tomado e imprime fuera, en streaming, [r,g,b] o [r,g,b,w] si isRgbw. Sin ruta HTTP. insufficient_memory en el enum de ErrorResponse (indice 42) y la orden en la lista serialCommands del OpenAPI. Verificacion: pio run -e esp32dev (penv) SUCCESS, RAM 18.3 %, flash 43.9 %; check_cabecera --git --estampar 0 errores. Revision de codigo FastLED (DT-15, entorno comentado, no compilado): readBusPixel con override en LedDriverFastLed.h y definido en .cpp; su bloque #if DUX_LED_BACKEND == DUX_LED_BACKEND_FASTLED devuelve false si no inicializado, sin buffer, salida distinta de activeOutputIndex_ o pixel >= activeLedCount_; usa solo CRGB::r/g/b, ya incluido por FastLED.h; rama #else con (void) de los tres parametros. Desviaciones/decisiones: count mayor que los pixeles de la salida devuelve solo los que tiene (P-9 del plan lo admite); una salida configurada que el backend no controla (bus no creado, otro pin en FastLED, desactivada) responde invalid_parameter. Pendiente del usuario: subir firmware y la verificacion en placa (10 pixeles de salida 0 con Fijo de color conocido, count 0 y 301, PF-09 a PF-12).

### T-15 · Llamar a show() una sola vez por ciclo

- **Requisitos:** RF-8
- **Objetivo:** el gestor llama a `show()` una sola vez al final de cada ciclo de render, también durante una transición, y ningún efecto lo llama.
- **Archivos:** modificar `firmware/src/effects/EffectManager.cpp` y los 22 efectos de `firmware/src/effects/visual-only/*.cpp` y `firmware/src/effects/audio-reactive/*.cpp` (una línea cada uno) · no tocar `firmware/src/drivers/**`
- **Hecho cuando:**
  - [x] `Grep` de `show()` en `firmware/src/effects/**` solo encuentra `EffectManager.cpp`.
  - [x] El gestor llama a `show()` una vez por ciclo después de la transición, y `applyTransitionFrame` ya no llama a `show()`; el camino de `power` apagado conserva su único `show()`.
  - [x] En placa, con una transición activa y frames que cambian, la diferencia de `showCount` por salida es igual a la de `frameCount` de `/metrics` en el mismo intervalo (nunca más de 1 por ciclo).
  - [x] Con cada uno de los 22 efectos, el volcado de la salida 0 no es todo ceros (RG-7; BlinkFixed y BlinkGradient tenían dos `show()`).
- **Pruebas:** manual: PF-07, PF-08, PF-13 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); placa · `Grep` sin resultados, y con `/metrics` leer `showCount` antes y después de 100 ciclos con una transición `fade`.
- **Riesgo y autorización:** toca los 22 efectos; riesgo RG-7 de la arquitectura (un efecto deja de verse si dependía de su `show()`); sube firmware (lo pregunta el arnés).
- **Notas:** DA-4 y DT-5. Veintitrés archivos de producción justificados: es una línea por efecto y partirlo deja dos `show()` por ciclo entre tareas. Cuenta de `show()` en efectos hoy: 28 apariciones en 23 archivos (EffectManager 4).
- **Ejecución:** 2026-12-05 · programador-arduino. Archivos: firmware/src/effects/EffectManager.cpp y los 22 efectos de firmware/src/effects/visual-only/*.cpp y audio-reactive/*.cpp (cabeceras 1.0.0 con Version, fecha, Funcion y Ultimo cambio; drivers sin tocar). EffectManager::renderFrame llama a impl_->driver.show() una sola vez tras activeEffect.renderFrame() y applyTransitionFrame(), con el mutex tomado; applyTransitionFrame ya no llama a show(); el camino de power apagado conserva su unico show(). Se quito la llamada show() de cada efecto (24 llamadas: BlinkFixed y BlinkGradient tenian una mas en la rama de fondo, que conserva su return). Ningun efecto tenia otro return que saltara su show(), asi que todos los ciclos con power encendido envian exactamente una vez. Verificacion: Grep de show( en firmware/src/effects solo encuentra EffectManager.cpp (2 llamadas: power apagado y fin de ciclo; el resto son comentarios); pio run -e esp32dev (penv) SUCCESS, RAM 18.4 %, flash 82.2 % (1401037 de 1703936 bytes: el porcentaje se mide sobre la particion de aplicacion OTA de 1,6 MB, no sobre la de T-14; esta tarea solo quita codigo); check_cabecera --git --estampar 24 archivos, 0 errores. Pendiente del usuario: subir firmware y criterios 3 y 4 en placa (showCount frente a frameCount con transicion fade en /metrics, volcado no nulo de la salida 0 con los 22 efectos; PF-07, PF-08, PF-13). 2026-12-05 · criterio 3 en placa: PF-08 pasa en doc/pruebas/2026-11-29-efectos-y-gpio/informe-2026-12-05-180913.md (run.py ya exigia Δ showCount = Δ frameCount, con tolerancia de lectura ±2 documentada en el caso, y showCount <= frameCount + 1).

### T-16 · Guardar el frame sin límite de potencia

- **Requisitos:** RF-7
- **Objetivo:** la transición guarda y mezcla frames sin límite de potencia y el límite se aplica una sola vez, sobre la mezcla.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp`, `firmware/src/effects/EffectManager.cpp`, `firmware/src/effects/EffectEngine.cpp` (`getPixel`) · no tocar los backends, `firmware/test/**`
- **Hecho cuando:**
  - [x] Antes de cambiar nada se guarda en `docs/baseline/` el volcado actual de una transición `fade` con límite activo y escala < 1 (caracterización de diseño C-14: hoy el brillo cae a escala² durante la transición).
  - [x] `frameColors_` guarda el color sin límite; `outputLevels_` conserva el color limitado (lo usa el backend digital); `outputPixelColor` y `EffectEngine::getPixel` devuelven el color sin límite.
  - [x] El frame guardado al cambiar de efecto coincide byte a byte con el último frame del efecto anterior antes del límite.
  - [x] Con el volcado de RF-28: en un `fade`, cada canal de cada píxel está entre el mínimo y el máximo del origen y el destino; en un `wipe`, cada píxel es el de origen o el de destino; con dos efectos del mismo color fijo y `powerLimitEnabled` con escala < 1, ningún frame de la transición es más oscuro que el saliente ni que el entrante.
- **Pruebas:** manual: PF-19, PF-20 · paso escrito en «Verificación» (ESP32 DevKit, con el volcado)
- **Verificación:** placa · transición `fade` y `wipe` de 1000 ms con límite activo entre dos efectos del mismo color fijo, y entre colores distintos, volcando el frame en tres instantes (UAT-7).
- **Riesgo y autorización:** cambia lo que ven las transiciones con límite activo; anotar en CHANGELOG (T-22). Sube firmware (lo pregunta el arnés).
- **Notas:** DA-3 y RI-19 (confirmado: el backend digital no lee `frameColors_`; sus únicos lectores son `outputPixelColor` y `EffectEngine::getPixel`). Los backends siguen limitando al escribir el bus: no se tocan. Mezcla con `blendColorLerp`, que no cambia (RN-5). Corrige diseño Z-5.
- **Ejecución:** 2026-12-05 · programador-arduino. Captura previa (criterio 1): docs/baseline/VOLCADO-FADE-LIMITE_2026-12-05-174726.md (escala 0.50; blanco→blanco cae de 128 a 64 durante el fade, escala²). Cambio minimo: firmware/src/drivers/LedDriver.cpp (setOutputColor y setPixelColor guardan en frameColors_ el color recibido, sin limite; outputLevels_ sigue con colorLevel del color limitado para el backend digital; cabecera 1.0.0 añadida) y firmware/src/drivers/LedDriver.h 1.0.1 (comentario de outputPixelColor: sin limite; readBusPixel da lo limitado). EffectManager.cpp y EffectEngine.cpp sin cambios de codigo: captureCurrentFrame, applyTransitionFrame y getPixel ya leen outputPixelColor, que ahora devuelve el color sin limite; la mezcla (blendColorLerp, sin cambios) se escribe con setPixelColor/setOutputColor y los backends aplican el limite una sola vez al escribir el bus (backends sin tocar). Efecto colateral esperado: los efectos que leen getPixel y reescriben (desvanecidos) ya no acumulan el limite en cada ciclo. Verificacion: pio run -e esp32dev (penv) SUCCESS, RAM 18.4 %, flash 82.2 % (1401269 bytes); check_cabecera --git --estampar 30 archivos, 0 errores. Pendiente del usuario: subir firmware y criterios 2-4 en placa (PF-19, PF-20, UAT-7: fade y wipe de 1000 ms con limite activo, mismo color y colores distintos, volcado en tres instantes; esperado blanco→blanco a 128 constante). CHANGELOG en T-22. 2026-12-05 · verificacion en placa (esp32dev): PF-19 (fade sin doble limite) pasa, doc/pruebas/2026-11-29-efectos-y-gpio/informe-2026-12-05-181907.md; PF-20 (wipe, cada pixel es origen o destino, transicion de 1500 ms) pasa, doc/pruebas/2026-11-29-efectos-y-gpio/informe-2026-12-05-182459.md. Criterio 4 por PF-19 y PF-20. Criterio 3 por PF-20 mas revision de codigo: EffectManager::captureCurrentFrame copia driver.outputPixelColor, que lee frameColors_ (color sin limite tras este cambio), sin transformacion intermedia; no hay comparacion byte a byte automatizada, evidencia aceptada asi por el usuario.

### T-17 · Dibujar la cuarta salida de Audio Spectrum

- **Requisitos:** RF-9
- **Objetivo:** con 4 salidas, Audio Spectrum dibuja también la cuarta con la banda 0.
- **Archivos:** modificar `firmware/src/effects/audio-reactive/EffectAudioSpectrum.cpp` · no tocar otros efectos
- **Hecho cuando:**
  - [x] La salida de posición k (k = 0..3 entre las activas, digitales incluidas) usa la banda k mod 3; la cuarta repite los bajos con su destello de beat (RN-6).
  - [x] Con 1, 2 y 3 salidas el resultado no cambia.
  - [x] En placa, con 4 salidas y música, el volcado de la salida 3 no es todo ceros.
- **Pruebas:** manual: PF-34 · paso escrito en «Verificación» (ESP32 DevKit, más revisión del bucle)
- **Verificación:** placa · configurar 4 salidas, activar Audio Spectrum con música o `audioLevel` alto y volcar la salida 3 (UAT-9); revisión del bucle `bandIdx < 3` (`EffectAudioSpectrum.cpp:159-179`).
- **Riesgo y autorización:** sube firmware (lo pregunta el arnés).
- **Notas:** corrige diseño Z-8. Si el DevKit no tiene 4 tiras, basta con las 4 salidas configuradas y el volcado.
- **Ejecución:** 2026-12-05 · programador-arduino. Archivo: firmware/src/effects/audio-reactive/EffectAudioSpectrum.cpp (cabecera 1.0.1). Cambio minimo en el modo A (>= 3 salidas per-pixel): se quita el tope bandIdx < 3 del bucle y la banda sale de la posicion entre salidas activas, bandIdx = activePos % 3 (digitales incluidas); la cuarta salida activa usa la banda 0 (bajos) con su destello de beat, por la misma rama que la primera. Con 1, 2 o 3 salidas activas la posicion k vale 0..2 y k % 3 = k: el resultado no cambia; el modo B (menos de 3 per-pixel) no se toca. Revision del bucle (criterios 1 y 2): hecha sobre el codigo. Verificacion: pio run -e esp32dev (penv) SUCCESS, RAM 18.4 %, flash 82.2 % (1401277 bytes); check_cabecera --git --estampar 30 archivos, 0 errores. Pendiente del usuario: subir firmware y criterio 3 en placa (PF-34, UAT-9: 4 salidas configuradas, Audio Spectrum con musica o audioLevel alto, volcado de la salida 3 no todo ceros). 2026-12-05 · criterio 3 en placa: PF-34 pasa en doc/pruebas/2026-11-29-efectos-y-gpio/informe-2026-12-05-181907.md (4 salidas en GPIO 16-19, Audio Spectrum con musica, la salida 3 muestra luz).

### T-18 · Cerrar la carrera del driver en el streaming

- **Requisitos:** RF-1
- **Objetivo:** (descartada) `renderExternalFrame` escribiría en el driver con el mutex de CoreState tomado (DA-5 (a)).
- **Archivos:** ninguno (descartada)
- **Hecho cuando:**
  - [ ] Descartada por decisión del usuario del 2026-11-29: la carrera del driver en el streaming no se corrige, solo se documenta (T-22 y T-65).
- **Pruebas:** no aplica: descartada
- **Verificación:** no aplica: descartada
- **Riesgo y autorización:** ninguno
- **Notas:** DA-5 (a) no se implementa. El descarte del frame de otro tamaño (DA-5 (d), PA-2) pasa a T-19 y el aviso del riesgo RG-3 también. Ver DT-4.
- **Ejecución:** —

### T-19 · Proteger los buffers del streaming al redimensionarlos

- **Requisitos:** RF-1
- **Objetivo:** `ensureFrameBuffers` libera y reserva `frontBuffer_` y `stagingBuffer_` solo con `frameMutex_` tomado, y un frame de otro tamaño que la configuración vigente se descarta (DA-5 (b) y (d)).
- **Archivos:** modificar `firmware/src/services/SyncService.cpp`, `firmware/src/services/SyncService.h` · no tocar el resto
- **Hecho cuando:**
  - [x] `ensureFrameBuffers` toma `frameMutex_` con espera acotada antes de liberar o reservar.
  - [x] Si no lo obtiene, no toca nada y reintenta en el siguiente `tick`.
  - [x] Ningún otro camino libera ni reserva esos buffers sin `frameMutex_`.
  - [x] Con `frameMutex_` tomado y sin tomar el mutex de CoreState (DA-5 (a) no se cierra), si el tamaño de los buffers del streaming (`frameBufferSize_`) es distinto de 3 B por píxel lógico de las salidas activas que declara el driver, `renderExternalFrame` no escribe ni envía el frame (ni `show()` ni `showCount`); en los demás casos no cambia nada (PA-2).
  - [x] Sobre `renderExternalFrame` hay un comentario que avisa del riesgo aceptado RG-3: escribe en el driver sin el mutex de CoreState y una reconfiguración de `gpio` o un perfil aplicado durante el streaming puede dar un resultado incorrecto o usar memoria liberada.
- **Pruebas:** no aplica: concurrencia sin prueba automática posible; revisión de código (RG-11)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); revisión de código · `Grep` de `delete[]` y `new` sobre `frontBuffer_` y `stagingBuffer_` y lectura de `renderExternalFrame` (descarte y comentario), con el resultado en «Ejecución».
- **Riesgo y autorización:** concurrencia (RS-4); cambia lo que ve el streaming durante una reconfiguración (se descarta un frame).
- **Notas:** DA-5 (b) y (d); RI-22 (b) (`SyncService.cpp:302-343`, `:57`, `:168-222`). El criterio (d) lo tenía T-18; la lectura del tamaño del driver no está protegida por el mutex de CoreState y se acepta (RG-3). Cinco criterios: el último es solo un comentario.
- **Ejecución:** 2026-12-05 · Archivos: firmware/src/services/SyncService.cpp, firmware/src/services/SyncService.h (cabeceras estampadas). ensureFrameBuffers toma frameMutex_ con espera acotada (kFrameMutexWaitMs = 2 ms) antes de stopListeners/delete[]/new y lo suelta en las tres salidas; si no lo obtiene (o el mutex no existe) vuelve sin tocar nada y reintenta en el siguiente tick. renderExternalFrame, con frameMutex_ tomado y sin el mutex de CoreState, suma 3 B por pixel logico (isDigital ? 1 : ledCount) de las salidas enabled del driver y, si no coincide con frameBufferSize_, suelta el mutex y devuelve false sin clear, setPixel ni show (showCount intacto). Comentario RG-3 sobre renderExternalFrame. Verificacion: pio run -e esp32dev SUCCESS (RAM 18.4 %, Flash 82.2 %). Revision de codigo: Grep de delete[]/new uint8_t en SyncService.cpp solo en ensureFrameBuffers (lineas tras xSemaphoreTake de kFrameMutexWaitMs); commitStagingFrame solo intercambia punteros con frameMutex_; ningun otro archivo usa frontBuffer_ ni stagingBuffer_; main.cpp ignora el retorno de renderExternalFrame, asi que el descarte no activa el render de efectos. Desviaciones: ninguna. Nota: los frames pueden descartarse hasta 1 tick (10 ms) tras un cambio de gpio, comportamiento esperado (PA-2). check_cabecera: el unico error restante es pruebas/funcionales/efectos-y-gpio/volcado_c14.py, zona del Probador, ajeno a T-19.

### T-20 · Publicar el render externo como booleano atómico

- **Requisitos:** RF-1
- **Objetivo:** `dux-render` decide si hay render externo leyendo un `std::atomic<bool>` que publica `tick`, y ninguna función del render lee `syncConfig_`.
- **Archivos:** modificar `firmware/src/services/SyncService.cpp`, `firmware/src/services/SyncService.h`, `firmware/src/main.cpp` · no tocar `SyncConfig::applyPatchJson`
- **Hecho cuando:**
  - [x] `SyncService::tick` (en `dux-control`) calcula cada 10 ms el valor que hoy devuelve `shouldRenderExternal()` y lo publica en un `std::atomic<bool>`.
  - [x] `main.cpp:124`, `main.cpp:241` (planificador de reserva en `loop()`) y `SyncService.cpp:164` leen solo ese booleano.
  - [x] Revisión de código: ninguna función llamada desde `dux-render` lee `syncConfig_` ni sus `String`.
- **Pruebas:** no aplica: concurrencia sin prueba automática posible; revisión de código (RG-11)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); revisión de código · `Grep` de `syncConfig_` y de `shouldRenderExternal` con el recorrido desde `main.cpp` en «Ejecución»; placa · cambiar el modo `sync` por la API y ver que el render sigue.
- **Riesgo y autorización:** concurrencia; cambiar de modo `sync` tarda hasta 10 ms más en notarse en el render (DA-5). Sube firmware (lo pregunta el arnés).
- **Notas:** DA-5 (c); RI-22 (c) (`main.cpp:124`, `SyncService.cpp:633-653`, `:159-161`).
- **Ejecución:** 2026-12-05 · Archivos: firmware/src/services/SyncService.h, firmware/src/services/SyncService.cpp, firmware/src/main.cpp (cabeceras estampadas; main.cpp a 1.1.1). No tocado SyncConfig::applyPatchJson. SyncService gana std::atomic<bool> renderExternalActive_ (privado), publishRenderExternal() (privado; store release de shouldRenderExternal()) e isRenderingExternal() (publico; load acquire). tick llama a publishRenderExternal() en sus dos salidas (la temprana sin paquetes y la final), tras recibir, hacer commit y actualizar sourceAlive: se publica cada 10 ms. Lectores del booleano: main.cpp:153 (renderTask, dux-render), main.cpp:277 (planificador de reserva en loop()) y SyncService.cpp:205 (renderExternalFrame); las lineas de la ficha (124, 241, 164) se desplazaron por cambios previos. Verificacion: pio run -e esp32dev SUCCESS (RAM 18.4 %, Flash 82.2 %). Revision de codigo: Grep de shouldRenderExternal( da solo la definicion (SyncService.cpp:724) y su llamada en publishRenderExternal (dux-control); ningun uso en main.cpp ni en ApiService. Recorrido de dux-render desde renderTask: OtaService::isUpdateInProgress, ledDriver.clear/show, gRenderMetrics, state.snapshot, syncService.isRenderingExternal (atomico), syncService.renderExternalFrame (lee frameMutex_, frontBuffer_, frontBufferLength_, frameBufferSize_, configuracion del driver y scaleRgb; ningun syncConfig_) y effectManager.renderFrame (Grep de syncService/SyncConfig/syncConfig en effects, drivers y core: sin resultados). Ninguna funcion llamada desde dux-render lee syncConfig_ ni sus String. Desviaciones: shouldRenderExternal() sigue publica (comentada como solo dux-control) para no cambiar la interfaz mas alla de la ficha. Pendiente: comprobacion en placa (cambiar el modo sync por la API y ver que el render sigue), la hace el usuario y sube firmware. check_cabecera --git: 0 errores.

### T-21 · Medir el rendimiento de la entrega 1

- **Requisitos:** RNF-1, RNF-3, RNF-4, RNF-5, RNF-6
- **Objetivo:** el rendimiento y la memoria de la entrega 1 en ESP32 DevKit están medidos y comparados con el baseline de T-06.
- **Archivos:** crear `docs/baseline/BASELINE_entrega1_<fecha>.md` · no tocar `firmware/**`
- **Hecho cuando:**
  - [x] `pio run -e esp32dev` termina con 0 errores (RNF-6, DT-15).
  - [x] Las cinco escenas del baseline están medidas con las lecturas a los 10 s y 40 s; en las cinco, `fps` ≥ 40, `heapFreeBytes` ≥ 30000 y `renderStackWords` ≥ 128 (RNF-3 en su parte de heap libre y RNF-4); y cada incumplimiento de `frameTimeAvgUs` ≤ 8000 o `frameTimeMaxUs` ≤ 15000 (RNF-1) está anotado con su valor. **RNF-1 no se cumple** y el usuario lo acepta el 2026-12-05 solo como punto de partida, a revisar en T-43: `frameTimeAvgUs` en smooth, aggressive, polar_ice y trig_ribbon; `frameTimeMaxUs` en smooth, polar_ice y trig_ribbon. RNF-1 no cambia.
  - [x] Con un efecto activo 10 min, `heapMinFreeBytes` baja ≤ 2048 B respecto al valor a los 60 s (RNF-5).
  - [x] Cada valor se compara con T-06 y toda diferencia se anota.
- **Pruebas:** no aplica: medición
- **Verificación:** placa · mismo procedimiento que T-06 con el firmware de la entrega 1.
- **Riesgo y autorización:** subir firmware (siempre lo pregunta el arnés); las órdenes HTTP las lanza el usuario.
- **Notas:** RS-9 del análisis. `heapLargestBlockBytes` aún no existe (T-31): su parte de RNF-3 se mide en F2. Ningún efecto de la entrega 1 añade reservas al render.
- **Ejecución:** 2026-12-05 · Creado docs/baseline/BASELINE_entrega1_2026-12-05.md con PF-41 y PF-42 de resultados-2026-12-05-184449 (el PF-42 de 182847 se descarta: el usuario genero el pico durante la medida). pio run -e esp32dev SUCCESS, 0 errores (RAM 18,4 %, Flash 82,2 % de 1703936 B; flash no comparable con T-06 por la nueva particion OTA). Limites: fps, heap libre y pila cumplen en las 5 escenas; frameTimeAvgUs falla en smooth 13355, aggressive 10619, polar_ice 20927, trig_ribbon 15646; frameTimeMaxUs falla en smooth 15044, polar_ice 51500, trig_ribbon 30737 (criterio 2 sin marcar). RNF-5: bajada 0 B en 10 min. Frente a T-06: avg baja 29-60 % y fps sube en todas; empeoran heapFreeBytes (-3 a -7 KB en las 5), heapMinFreeBytes de polar_ice (141880, ~5 KB bajo su heap libre) y frameTimeMaxUs de polar_ice frente a P2-P3 de T-06 (51500 frente a 41264; frente a P1 mejora). renderStackWords es minimo desde el arranque (uxTaskGetStackHighWaterMark), no por escena: 2892 en T-06 frente a 2900 hoy. fps topado en ~62 por la planificacion. Desviaciones: una pasada por escena (sin dispersion); heapLargestBlockBytes no existe (T-31, F2). No se toco firmware/**.

### T-22 · Preparar la liberación de la entrega 1

- **Requisitos:** RF-28, RNF-6
- **Objetivo:** versión, CHANGELOG y documentación de la entrega 1 están al día y sincronizados.
- **Archivos:** modificar `CHANGELOG.md`, `README.md`, `docs/wiki/API-v1.md`, `docs/wiki/Architecture.md`, y los sitios que declare `.agentes/version.json` mediante `tools/version.py` (no a mano) · no tocar `.agentes/**`
- **Hecho cuando:**
  - [x] `python.exe tools/version.py --set <X.Y.Z> --write` (autorizado por el usuario, con la versión que él elija; `--set` porque hoy `BuildProfile.h` difiere del resto y `--nivel` se niega) y después `--check` dejan versión y fecha iguales en todos los sitios, con la entrada del CHANGELOG.
  - [x] El CHANGELOG anota los cambios visibles de la entrega: suma saturada, blur simétrico, tope de la ganancia reactiva, transiciones sin doble límite, un `show()` por ciclo, cuarta salida de Audio Spectrum, que C3 y S3 no están probados en placa ni compilados (DT-15) y que los releases publican solo el binario de `esp32dev` (PQ-6).
  - [x] `API-v1.md` documenta `showCount` y la orden `debug/pixels` (solo Serie).
  - [x] El CHANGELOG y `docs/wiki/Architecture.md` anotan como limitación conocida que `renderExternalFrame` escribe en el driver sin el mutex de CoreState y que una reconfiguración durante el streaming puede usar memoria liberada o mezclar tamaños (carrera RI-22 (a), no corregida por decisión del usuario del 2026-11-29).
  - [x] `pio run -e esp32dev` termina con 0 errores (DT-15).
- **Pruebas:** no aplica: documentación y versión
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); `python.exe tools/version.py --check` sin errores; `Grep` de «RI-22» o «sin el mutex» en `CHANGELOG.md` y `docs/wiki/Architecture.md`.
- **Riesgo y autorización:** `version.py --write` siempre pregunta. Requiere `.agentes/version.json`: si no existe, se propone la lista de sitios (T-05) y lo crea el usuario. La etiqueta git local la crea el usuario (RS-9), y antes de publicarla comprueba en verde el job `build` del `push` a `main` (T-74). El commit de liberación incluye todos los archivos que declara `.agentes/version.json` (también `release-info.json` y `BuildProfile.h`) y el `CHANGELOG.md`.
- **Notas:** propuesta: MINOR (cambios visibles, API solo con campos añadidos); decide el usuario. La documentación de usuario la amplía el Documentador en el cierre de fase.
- **Ejecución:** 2026-12-05 · programador-arduino. Version 1.0.0-beta2 y fecha 2026-12-05 elegidas por el usuario: tools/version.py --set 1.0.0-beta2 --write en platformio.ini (se conserva el cambio del usuario en esp32dev; la herramienta tambien actualizo las dos lineas comentadas de C3 y S3), firmware/config/release-info.json y firmware/src/core/BuildProfile.h (antes 0.6.4-alpha); --check coherente. CHANGELOG.md: entrada [1.0.0-beta2] - 2026-12-05 (el contenido de Unreleased pasa a ella) con Added (showCount, debug/pixels, insufficient_memory, entorno native), Changed (suma saturada, blur simetrico, tope de ganancia reactiva, transiciones sin doble limite, un show() por ciclo, cuarta salida de Audio Spectrum, streaming T-19/T-20, CI solo esp32dev) y Known limitations (RNF-1 incumplido en tiempos por frame segun docs/baseline/BASELINE_entrega1_2026-12-05.md, carrera RI-22 (a), C3/S3 sin probar ni compilar DT-15, releases solo esp32dev PQ-6). README.md: insignia 1.0.0-beta2. docs/wiki/API-v1.md: filas /metrics y /metrics/reset, showCount y seccion del volcado debug/pixels (solo Serie). docs/wiki/Architecture.md: limitacion RI-22 (a) en Sincronizacion. BuildProfile.h: cabecera estandar (solo comentario, autorizada por el usuario el 2026-12-05). Verificacion: pio run -e esp32dev SUCCESS, 0 errores (RAM 18,4 %, Flash 82,2 %); Grep de RI-22 en CHANGELOG.md y Architecture.md: 1 y 1; check_cabecera --git --estampar 31 archivos, 0 errores. Sin commit, sin push, sin subir firmware; la etiqueta git la crea el usuario (RS-9).

### T-75 · Quitar la barra del nombre del zip en la CI

- **Requisitos:** habilitadora
- **Objetivo:** el job `build` forma un nombre de zip sin barras también cuando el nombre de la referencia las lleva, como en un pull request (`<n>/merge`).
- **Archivos:** modificar `.github/workflows/firmware-build-release.yml` (solo la asignación de `VERSION` del paso «Package artifacts», hoy línea 60) · no tocar la matriz, los demás pasos, el job `release` ni `platformio.ini`
- **Hecho cuando:**
  - [x] La asignación es `VERSION="${GITHUB_REF_NAME//\//-}"`.
  - [x] No cambia ninguna otra línea del archivo respecto a como estaba antes de la tarea.
- **Pruebas:** no aplica: configuración de la CI, sin comportamiento del firmware
- **Verificación:** manual · `Grep` de `VERSION=` y de `GITHUB_REF_NAME` en el workflow: la línea del paso «Package artifacts» es la del criterio, y la de `TAG`/`value` del job `release` no cambia; `git diff -- .github/workflows/firmware-build-release.yml` no añade más cambios que esa línea a los que hubiera antes de la tarea.
- **Riesgo y autorización:** cambia el workflow de la CI; con una referencia sin barra (`main`, etiqueta de versión) el nombre del zip es el mismo que hoy. El commit y el `git push` los hace el usuario.
- **Notas:** objeción #6 del acta de cierre de F0 (2026-12-01): en `pull_request`, `GITHUB_REF_NAME` es `<n>/merge` y la barra hace que `zip` apunte a un directorio inexistente. El fallo está razonado, no observado en GitHub Actions; la comprobación real (job `build` en verde en un pull request) solo se ve tras el `push` del usuario y, si falla, es un defecto.
- **Ejecución:** 2026-12-01 · programador-arduino · Línea 60 del paso «Package artifacts»: VERSION="${GITHUB_REF_NAME//\//-}" (sustitución de bash: cada / pasa a -). git diff -U0: además de los cambios previos de T-74 (matriz), solo cambia esa línea; el job release (TAG/value) no se toca. Pendiente: job build en verde en un pull request tras el push del usuario.

### T-23 · Guardar como referencia las respuestas actuales de la API

- **Requisitos:** habilitadora
- **Objetivo:** existe un registro de las respuestas de la API y del arranque antes de cambiar la validación, contra el que comparar las entregas 2 y 3.
- **Archivos:** crear `docs/baseline/API-REFERENCIA-<versión>.md`, `tools/api_referencia.py` · no tocar `firmware/**`
- **Hecho cuando:**
  - [ ] Se guarda la respuesta de `PATCH /api/v1/config/gpio` para pines −1, 0, 2, 5, 6–11, 12–21, 26–32, 33–39, 45–48 y 49 en `esp32dev` (diseño C-7), restaurando la configuración al terminar.
  - [ ] Se guardan los códigos de error actuales de `/config/gpio`, `/config/all`, `/profiles/save` y `/state` con su forma exacta (diseño C-9).
  - [ ] `python.exe tools/test-api.py --url http://<ip> --non-interactive` pasa sus 38 pruebas y se anota el resultado.
  - [ ] Se registra por Serie qué carga el arranque con un `/config.json` de una salida inválida y con un `/profiles.json` cuyo perfil de arranque es inválido (diseño C-8 y C-15).
- **Pruebas:** no aplica: caracterización del estado actual
- **Verificación:** placa · `python.exe tools/api_referencia.py --url http://<ip>` y `python.exe tools/test-api.py --url http://<ip> --non-interactive`; el arranque con el LittleFS preparado y el log de `log/`.
- **Riesgo y autorización:** habla con la placa (lo pregunta el arnés); subir el LittleFS preparado (`uploadfs`) y el firmware siempre se preguntan. Cambia temporalmente la configuración de la placa y la restaura.
- **Notas:** el script usa solo la biblioteca estándar. Diseño Z-9, Z-10. Es la referencia de T-26 (refactor sin cambio de respuestas) y de la regresión de F2.
- **Ejecución:** —

### T-24 · Crear las reglas de pin de la placa en la librería

- **Requisitos:** RF-15, RF-16, RF-17, RF-30
- **Objetivo:** la librería decide si un pin es válido como salida con una tabla por placa y devuelve el código o el aviso que corresponde.
- **Archivos:** crear `firmware/lib/dux_logic/src/PinRules.h`, `firmware/lib/dux_logic/src/PinRules.cpp` · no tocar `firmware/test/**`, `firmware/src/**`
- **Hecho cuando:**
  - [ ] La tabla de ESP32 sigue RN-9: rango 0–39; flash 6–11 y inexistentes 20, 24 y 28–31 rechazados como reservados; 34–39 rechazados como solo entrada; 0, 2, 12 y 15 aceptados con aviso de arranque; −1 desactivada; el 5 no es de arranque.
  - [ ] Las tablas de C3 y S3 reproducen la validación de hoy (−1..48, 34, 35, 36 y 39 rechazados, sin avisos ni choques).
  - [ ] La lógica es común: con una tabla de prueba distinta el resultado sigue esa tabla.
  - [ ] Devuelve código (`invalid_pin`, `pin_reserved`, `pin_input_only`) o aviso (`boot_pin`) sin `String` ni memoria dinámica.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa con las tres tablas (rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** hardware: la tabla decide qué pines se aceptan (RN-9, datasheets de Espressif sin abrir en el análisis); riesgo asumido por el usuario.
- **Notas:** DA-6 y C-3. Cómo se selecciona la tabla con `CONFIG_IDF_TARGET_*` lo decide el programador. El pin 5 por defecto de `esp32dev` se mantiene (RI-4).
- **Ejecución:** —

### T-25 · Crear las reglas de validación entre secciones

- **Requisitos:** RF-18, RF-20, RF-30
- **Objetivo:** la librería detecta choques entre funciones de un pin y comprueba si se supera el presupuesto de LEDs, sobre estructuras planas.
- **Archivos:** modificar `firmware/lib/dux_logic/src/PinRules.h`, `firmware/lib/dux_logic/src/PinRules.cpp` · no tocar `firmware/test/**`, `firmware/src/**`
- **Hecho cuando:**
  - [ ] Un pin ≥ 0 solo puede ser de una función entre salida LED, `bclk`/`ws`/`din` del micrófono (con micrófono activo) y sensor de temperatura (con `thermalThrottlingEnabled`); el choque devuelve `pin_conflict_<a>_<b>` con los nombres `output_<i>`, `mic_bclk`, `mic_ws`, `mic_din` y `temp_sensor`, la salida LED primero y, entre dos salidas, el índice menor primero.
  - [ ] Se evalúa sobre la configuración completa resultante: LED 5→4 con `ws` 4→5 se acepta.
  - [ ] El presupuesto es Σ max(`ledCount_i`, pico_i) de las salidas con pin ≥ 0 comparado con el tope T de la tabla de la placa; sin tope en C3 y S3.
  - [ ] La regla de degradación del arranque (la salida de mayor índice con pin repetido pasa a −1; si poner −1 no basta, se sustituye por los valores por defecto con `pin` −1 e `id = i`) es una función pura con su prueba; T-40 solo la aplica.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** ninguno.
- **Notas:** RN-10 y RN-11. El valor de T lo fija T-36 (aquí es un dato de la tabla de ESP32 con un valor provisional «sin medir»); las pruebas usan una tabla de prueba con T explícito.
- **Ejecución:** —

### T-26 · Separar el parseo de la validación en GpioConfig

- **Requisitos:** habilitadora
- **Objetivo:** `GpioConfig` tiene `parsePatchJson` (rellena sin validar), `validate()` y `validateOutput(i)`, sin cambiar lo que responde la API.
- **Archivos:** modificar `firmware/src/core/Config.h`, `firmware/src/core/Config.cpp` · no tocar `ApiService`, `StorageService`
- **Hecho cuando:**
  - [ ] `parsePatchJson` lee siempre todas las salidas (hasta `kMaxLedOutputs`), devuelve el primer código de parseo y marca en una máscara de 8 bits las salidas que traían un valor fuera del rango del tipo.
  - [ ] `validate()` recorre `validateOutput(i)`; `applyPatchJson` usa las dos por dentro y su interfaz no cambia.
  - [ ] Con la referencia de T-23 repetida, las respuestas de la matriz de pines son idénticas a las de antes.
- **Pruebas:** manual: PF-40 (el diff contra T-23 no tiene caso PF) · paso escrito en «Verificación» (ESP32 DevKit, contra la referencia de T-23)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); placa · `python.exe tools/api_referencia.py --url http://<ip>` y diff vacío con T-23; `python.exe tools/test-api.py --url http://<ip> --non-interactive` pasa.
- **Riesgo y autorización:** toca la validación de GPIO (zona frágil Z-9); sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-8. En esta tarea la máscara se rellena pero nadie la usa todavía (la usan T-27 y T-40). En C3 y S3 se recorta e ignora como hoy.
- **Ejecución:** —

### T-27 · Validar los pines de salida con la tabla de la placa

- **Requisitos:** RF-15, RF-16
- **Objetivo:** en `esp32dev`, `GpioConfig` rechaza los pines que la tabla de RN-9 no admite, incluido un valor fuera del rango del tipo.
- **Archivos:** modificar `firmware/src/core/Config.cpp`, `firmware/src/core/Config.h`, `tools/test-api.py` (casos de pines) · no tocar `ApiService`
- **Hecho cuando:**
  - [ ] Un pin fuera de rango, inexistente o de flash responde HTTP 400 `invalid_pin_output_<i>` o `pin_reserved_output_<i>` y no cambia nada; `pin: 200` se rechaza en lugar de ignorarse (`parsePatchJson`, solo en ESP32).
  - [ ] Los pines 34, 35, 36, 37, 38 y 39 responden `pin_input_only_output_<i>`.
  - [ ] `-1` sigue dejando la salida desactivada y dos salidas con el mismo pin responden `pin_conflict_output_<a>_output_<b>` en lugar de `duplicate_pin_outputs_<j>_<i>`.
  - [ ] En C3 y S3 la validación sigue como hoy (revisión de código, DT-15; la tabla de T-24 lo reproduce en `native`).
- **Pruebas:** manual: PF-43, PF-44, PF-45, PF-46 · paso escrito en «Verificación» (ESP32 DevKit; la lógica está probada en T-24)
- **Verificación:** placa · `python.exe tools/api_referencia.py --url http://<ip>` frente a la referencia de T-23: solo difieren los pines que deben cambiar; casos nuevos en `tools/test-api.py` (UAT-15 y UAT-16); revisión de código · camino de validación de C3 y S3, con el resultado en «Ejecución».
- **Riesgo y autorización:** cambio de conducta (un pin fuera del tipo pasa de ignorarse a rechazarse; CHANGELOG en T-44); toca la validación de GPIO; sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-6 y DA-8. Usa la máscara de T-26 para el valor fuera del tipo. La API no cambia de forma (solo códigos). El código `pin_conflict_output_<a>_output_<b>` lo produce la función de T-25 (una sola regla: `Config.cpp` la llama, no la reescribe). PA-4: `pin_conflict_output_<a>_output_<b>` sustituye a `duplicate_pin_outputs_<j>_<i>` (`Config.cpp:666-671`), sin compatibilidad; se anota en el CHANGELOG (T-44).
- **Ejecución:** —

### T-28 · Rechazar más de cuatro salidas en ESP32

- **Requisitos:** RF-19
- **Objetivo:** un array `gpio.outputs` con más de 4 salidas se rechaza en ESP32 en lugar de recortarse.
- **Archivos:** modificar `firmware/src/core/Config.cpp`, `tools/test-api.py` · no tocar C3 y S3
- **Hecho cuando:**
  - [ ] En `esp32dev`, un `PATCH` con 5 salidas responde HTTP 400 `too_many_outputs` y no cambia nada; con 4 se acepta.
  - [ ] En C3 y S3 se sigue recortando a 4 como hoy (revisión de código, DT-15).
- **Pruebas:** manual: PF-48, PF-49, PF-50 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · `PATCH /api/v1/config/gpio` con 5 salidas (UAT-19), y con 4; compilación · `pio run -e esp32dev` (DT-15); revisión de código · camino de C3 y S3, con el resultado en «Ejecución».
- **Riesgo y autorización:** cambio de conducta (de recortar a rechazar); CHANGELOG en T-44; sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** `Config.cpp:693` recorta hoy; DA-6: la regla se detecta en `parsePatchJson`, solo con `CONFIG_IDF_TARGET_ESP32`.
- **Ejecución:** —

### T-29 · Mover los picos por salida a la base del driver

- **Requisitos:** habilitadora
- **Objetivo:** el máximo histórico de LEDs de cada salida vive en `LedDriver` y se consulta con `outputPeakLedCount(i)`.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp`, `firmware/src/drivers/LedDriverNeoPixelBus.h`, `firmware/src/drivers/LedDriverNeoPixelBus.cpp` · no tocar FastLED ni digital
- **Hecho cuando:**
  - [ ] `peakLedCounts_` pasa de `LedDriverNeoPixelBus` a la base, se actualiza en `configure` y solo sube; un reinicio lo pone a cero.
  - [ ] `outputPeakLedCount(i)` lo expone y el bus de NeoPixelBus se sigue creando con el máximo histórico de cada salida.
  - [ ] En placa, cambiar `ledCount` de 1500 a 10 y a 1500 sigue funcionando sin reinicio.
- **Pruebas:** manual: sin caso PF todavía (guion por escribir) · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); placa · tres `PATCH /gpio` de `ledCount` (1500, 10, 1500) con la tira encendida y sin reinicio.
- **Riesgo y autorización:** sube firmware (lo pregunta el arnés).
- **Notas:** DA-7; RN-11: el bus guarda el máximo histórico hasta reiniciar.
- **Ejecución:** —

### T-30 · Devolver el resultado de configure con vuelta atrás

- **Requisitos:** RF-14
- **Objetivo:** `configure` y `begin` devuelven `bool`, las reservas de configuración usan `new (std::nothrow)` y un fallo restaura la configuración anterior y responde `insufficient_memory`.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp`, `firmware/src/drivers/LedDriverNeoPixelBus.cpp`, `firmware/src/api/ApiService.cpp`, `firmware/src/services/ProfileService.cpp`, `firmware/src/main.cpp` · no tocar los efectos
- **Hecho cuando:**
  - [ ] `configure` y `begin` devuelven `bool`; `begin` devuelve `false` si alguna salida activa no tiene bus (hoy se salta en silencio, `LedDriverNeoPixelBus.cpp:315-317`).
  - [ ] Los picos solo se confirman cuando `configure` y `begin` terminan bien; si no, se restauran (la capacidad del buffer lógico se une en T-47).
  - [ ] En cada punto de confirmación el orden es asignar, aplicar al driver y solo si va bien `requestSaveConfig` y `syncDefaultProfileFromActiveConfig` (hoy van antes, `ApiService.cpp:1402-1412`).
  - [ ] Si falla, se restauran la copia de la configuración y los picos, se vuelve a aplicar, la API responde `insufficient_memory` (en el enum del OpenAPI) y queda traza por Serie; ni el archivo ni el perfil por defecto guardan la que falló.
- **Pruebas:** manual: sin caso PF todavía (guion por escribir) · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); placa · una configuración que no cabe devuelve `insufficient_memory` y la anterior sigue funcionando (si no se puede provocar el fallo en el DevKit, revisión del camino de restauración); la configuración válida se guarda como antes.
- **Riesgo y autorización:** toca varios puntos de confirmación y la persistencia (DA-10); sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-10. La vuelta a la configuración anterior es de mejor esfuerzo: en ESP32 la cubre el tope T; en C3 y S3, sin presupuesto, puede no lograrse y queda la traza. `nothrow` devuelve `nullptr` con o sin excepciones en el núcleo (RI-12).
- **Ejecución:** —

### T-31 · Añadir heapLargestBlockBytes a las métricas

- **Requisitos:** RF-34
- **Objetivo:** `GET /api/v1/metrics` incluye `heapLargestBlockBytes`, el mayor bloque contiguo libre del heap.
- **Archivos:** modificar `firmware/src/services/RenderMetricsService.h`, `firmware/src/services/RenderMetricsService.cpp`, `firmware/src/api/ApiService.cpp` · no tocar el driver
- **Hecho cuando:**
  - [ ] `/metrics` devuelve `heapLargestBlockBytes` como entero ≥ 0 y ≤ `heapFreeBytes`.
  - [ ] El campo figura en el esquema OpenAPI y en la salida por Serie.
- **Pruebas:** manual: PF-66 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · `GET /api/v1/metrics` con el dispositivo en marcha (UAT-34).
- **Riesgo y autorización:** añade un campo a la API; sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** cómo se mide con el núcleo 2.0.17 lo decide el programador.
- **Ejecución:** —

### T-32 · Crear el validador de hardware común

- **Requisitos:** RF-18, RF-20
- **Objetivo:** existe un único punto, `HardwareValidation`, que convierte `GpioConfig`, `MicrophoneConfig` y los picos del driver en la vista de la librería y devuelve el primer error o los avisos.
- **Archivos:** crear `firmware/src/core/HardwareValidation.h`, `firmware/src/core/HardwareValidation.cpp` · no tocar `ApiService`, `ProfileService`
- **Hecho cuando:**
  - [ ] Descartada: su contenido pasa a T-33 (Cuestionador #9, sin verificación propia).
- **Pruebas:** no aplica: adaptador sin lógica propia, la lógica está probada en T-24 y T-25 (DT-3)
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); su comportamiento se comprueba por la API en T-33 y T-34.
- **Riesgo y autorización:** ninguno (nadie la llama todavía).
- **Notas:** DA-6 y C-5. Los puntos de confirmación están en «Interfaces y contratos» de la arquitectura.
- **Ejecución:** —

### T-33 · Aplicar el validador en las rutas PATCH de hardware

- **Requisitos:** RF-17, RF-18, RF-20, RF-21
- **Objetivo:** existe el validador común `HardwareValidation` y `PATCH /config/gpio` y `PATCH /config/microphone`, por HTTP y por Serie, validan choques sobre la configuración completa antes de asignar y devuelven `warnings`.
- **Archivos:** crear `firmware/src/core/HardwareValidation.h`, `firmware/src/core/HardwareValidation.cpp` · modificar `firmware/src/api/ApiService.cpp`, `firmware/src/api/ApiService.h`, `tools/test-api.py` · no tocar `ProfileService`
- **Hecho cuando:**
  - [ ] `HardwareValidation` convierte candidatos (`GpioConfig`, `MicrophoneConfig`, pin del sensor, picos) en la vista de la librería y devuelve el primer error de choque o de presupuesto o los avisos; no lee la configuración viva; su cabecera lista los puntos de confirmación; en C3 y S3 no devuelve errores ni avisos (revisión de código, DT-15).
  - [ ] Cada una de las cuatro rutas hace copia, parche, `HardwareValidation` con la otra sección viva y asigna solo si pasa (el patrón de `config/all`).
  - [ ] Un choque responde HTTP 400 `pin_conflict_<a>_<b>` (sin prefijo de sección) y no cambia nada; `PATCH /microphone` que activa el micrófono sobre un pin LED se rechaza.
  - [ ] Las respuestas de éxito llevan siempre `warnings` (vacío si no hay): pin 12 devuelve HTTP 200 `ok: true` con `"warnings":["boot_pin_output_<i>"]`.
  - [ ] Los códigos nuevos (`pin_reserved_output_<i>`, `pin_conflict_<a>_<b>`) figuran en el enum de `errorResponse` del OpenAPI y hay un caso de API por ruta en `tools/test-api.py`.
- **Pruebas:** manual: PF-47, PF-51, PF-57 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · `python.exe tools/test-api.py --url http://<ip> --non-interactive` con los casos nuevos (UAT-17, UAT-18 y UAT-21); revisión de código · camino de C3 y S3 en `HardwareValidation`, con el resultado en «Ejecución».
- **Riesgo y autorización:** cambia el contrato de las rutas (solo campos añadidos); sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-6. Rutas: `ApiService.cpp:1396`, `:1357` (HTTP) y `:628`, `:589` (Serie). `GET`/`PATCH` mantienen el formato `{"ok":false,"error":"<código>"}` (RS-6).
- **Ejecución:** —

### T-34 · Aplicar el validador en config/all, perfiles e importación

- **Requisitos:** RF-17, RF-18, RF-21
- **Objetivo:** `POST /config/all` (HTTP y Serie), guardar y aplicar perfil e importación validan choques sobre candidatos antes de asignar y devuelven `warnings`.
- **Archivos:** modificar `firmware/src/api/ApiService.cpp`, `firmware/src/services/ProfileService.cpp`, `firmware/src/services/ProfileService.h`, `tools/test-api.py` · no tocar `StorageService`
- **Hecho cuando:**
  - [ ] `POST /config/all` (`ApiService.cpp:2133-2245`, `:786-850`), `applyProfileById`, `applyProfileFromJson`, guardar perfil e importación llaman al validador sobre candidatos y antes de asignar.
  - [ ] El choque responde `pin_conflict_<a>_<b>` sin prefijo de sección; el resto de errores conserva el prefijo de sección de hoy; un perfil que intercambia LED 5↔4 con `ws` 4↔5 se aplica.
  - [ ] Las respuestas de éxito de `config/all` y de aplicar perfil llevan `warnings` siempre.
  - [ ] `Grep` de las asignaciones de `gpioConfig_` y `microphoneConfig_`: ninguna sin el validador delante (RG-1), y hay un caso de API por punto en `tools/test-api.py`.
- **Pruebas:** manual: PF-52, PF-68, PF-70, PF-71 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · `python.exe tools/test-api.py --url http://<ip> --non-interactive` con los casos nuevos (UAT-18) y el `Grep` con su resultado en «Ejecución».
- **Riesgo y autorización:** cambia el contrato de varias rutas y de los perfiles guardados (RI-3); sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-6 y RG-1. No se mete el validador en `ProfileService::applyActiveConfig` (corre con la configuración ya asignada). Diseño Z-9, Z-10.
- **Ejecución:** —

### T-35 · Contar las configuraciones rechazadas

- **Requisitos:** RF-33
- **Objetivo:** `GET /api/v1/metrics` incluye `configRejectedCount` con las configuraciones rechazadas con HTTP 400 desde el arranque.
- **Archivos:** modificar `firmware/src/api/ApiService.cpp`, `firmware/src/api/ApiService.h`, `firmware/src/services/RenderMetricsService.cpp` · no tocar el driver
- **Hecho cuando:**
  - [ ] Cada respuesta 400 de las vías de configuración (API, perfil o importación) incrementa un contador `uint32` que solo escribe `dux-control`.
  - [ ] `/metrics` lo devuelve y figura en el OpenAPI; `POST /metrics/reset` no lo pone a cero y un reinicio sí.
  - [ ] Tras 3 `PATCH` rechazados vale 3.
- **Pruebas:** manual: PF-67 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · reiniciar, 3 `PATCH` rechazados con 400, `GET /metrics`, `POST /metrics/reset`, `GET /metrics` y reiniciar (UAT-33).
- **Riesgo y autorización:** añade un campo a la API; sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** RF-33; el contador se cuenta en las mismas rutas de T-33 y T-34.
- **Ejecución:** —

### T-36 · Medir el tope de LEDs del DevKit

- **Requisitos:** RF-20, RNF-3
- **Objetivo:** se conoce el tope T de LEDs de `esp32dev` medido con el caso más caro y con las condiciones escritas.
- **Archivos:** crear `docs/baseline/PRESUPUESTO-LEDS-<fecha>.md` · no tocar `firmware/**`
- **Hecho cuando:**
  - [ ] T es el mayor total de LEDs con el que, en `esp32dev`, tras una transición, con todas las salidas RGBW repartidas en 4 salidas y con el efecto de menor `heapMinFreeBytes`, `heapFreeBytes` queda ≥ 30000 B y `heapLargestBlockBytes` ≥ el mayor buffer individual más 8192 B.
  - [ ] Queda escrito qué efecto es el de menor `heapMinFreeBytes` (medido entre los 22) y el coste por LED (bus + 4 B del buffer lógico + 4 B del frame de transición).
  - [ ] El archivo dice que el presupuesto cuenta el máximo desde el arranque y que un reinicio lo libera.
- **Pruebas:** no aplica: medición
- **Verificación:** placa · el usuario configura por `PATCH /gpio` totales crecientes (sin validador de presupuesto todavía) y pega `/metrics`; el programador calcula T.
- **Riesgo y autorización:** puede reiniciar la placa por falta de memoria al probar totales altos; subir firmware lo pregunta el arnés. Recuperación (Cuestionador #13): en F2 el lienzo y el frame de transición aún usan `new` normal y la configuración se guarda, así que una configuración que no cabe puede dejar la placa reiniciándose en bucle; antes de medir se deja a mano un `/config.json` válido para subir con `uploadfs` (o se mide sin persistir).
- **Notas:** RN-11 y DA-7: el tope se fija contando ya los buffers de la entrega 3 (RI-18); como DA-9 reutiliza `frameColors_`, la entrega 3 no añade coste por LED. La medición se repite en la entrega 3 (T-66).
- **Ejecución:** —

### T-37 · Rechazar la configuración que supera el presupuesto

- **Requisitos:** RF-20, RF-21
- **Objetivo:** una configuración que supera el tope T se rechaza con `led_budget_exceeded` por todas las vías de confirmación.
- **Archivos:** modificar `firmware/lib/dux_logic/src/PinRules.cpp` (valor de T de la tabla de ESP32), `firmware/src/core/HardwareValidation.cpp`, `firmware/src/api/ApiService.cpp`, `tools/test-api.py` · no tocar los backends
- **Hecho cuando:**
  - [ ] T figura en la tabla de ESP32 con las condiciones de su medición como comentario.
  - [ ] Un total > T devuelve HTTP 400 `led_budget_exceeded` sin cambios, por HTTP y por Serie, en los puntos de T-33 y T-34; `led_budget_exceeded` figura en el enum del OpenAPI.
  - [ ] La secuencia de UAT-20 (1500 → 10 LEDs en una salida, otra a 1500 y 4 × 1500) da en cada paso el resultado calculado con T y el pico de RN-11.
- **Pruebas:** manual: PF-61, PF-62, PF-63, PF-64 · paso escrito en «Verificación» (ESP32 DevKit; la regla está probada en T-25)
- **Verificación:** placa · secuencia de UAT-20 con `PATCH /gpio` y `GET /metrics` (`heapFreeBytes` ≥ 30000, `heapLargestBlockBytes` ≥ mayor buffer + 8192).
- **Riesgo y autorización:** cambio de conducta (se rechazan configuraciones que hoy se aceptan); CHANGELOG en T-44; sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-7 y RN-11. Cerrar la entrega 2 sin T es incumplir RF-20; si T-36 no encuentra un valor que cumpla, se devuelve al Faseador por el canal `bloqueo`.
- **Ejecución:** —

### T-38 · Ajustar el micrófono a las reglas de ESP32

- **Requisitos:** RF-27
- **Objetivo:** los pines del micrófono se validan contra la tabla de ESP32 solo con el micrófono activo y el perfil por defecto es el de Gledopto solo en ESP32.
- **Archivos:** modificar `firmware/src/core/Config.cpp`, `firmware/src/core/Config.h`, `tools/test-api.py` · no tocar `ApiService`
- **Hecho cuando:**
  - [ ] En `esp32dev` con la configuración de fábrica, `PATCH /api/v1/config/microphone {"microphone":{"gainPercent":50}}` (ruta y cuerpo como `ApiService.cpp:985` y `:2957`) responde 200 y el perfil Gledopto se conserva.
  - [ ] Los pines `bclk`, `ws` y `din` se validan contra la tabla de ESP32 solo con el micrófono activo.
  - [ ] Un micrófono guardado con pines válidos no vuelve a los valores por defecto al arrancar.
  - [ ] En C3 y S3 el perfil de micrófono por defecto es neutro y `PATCH /microphone` con la configuración de fábrica devuelve 200 (revisión de código o prueba native, no en placa; si la ruta es otra, manda la de `ApiService.cpp`).
- **Pruebas:** manual: PF-53, PF-54, PF-55, PF-56 · paso escrito en «Verificación» (ESP32 DevKit; la tabla de pines está probada en T-24)
- **Verificación:** placa · el `PATCH` con la configuración de fábrica y reinicio (UAT-27); compilación · `pio run -e esp32dev` (DT-15); revisión de código o prueba native · perfil por defecto de C3 y S3, con el resultado en «Ejecución».
- **Riesgo y autorización:** hardware: pines del micrófono (21, 5, 26 de Gledopto) en la configuración por defecto de C3 y S3; sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** `Config.cpp:299-305`, `:314`, `:408-410`, `:488-490`. Con el micrófono Gledopto activo hay choque con el pin 5 por defecto y se avisa (RI-4, decisión del usuario).
- **Ejecución:** —

### T-39 · Publicar los avisos de arranque en bootWarnings

- **Requisitos:** RF-32
- **Objetivo:** `GET /api/v1/state` incluye `bootWarnings`, la lista de hasta 8 códigos de lo que el arranque restauró, desactivó, descartó o cedió.
- **Archivos:** crear `firmware/lib/dux_logic/src/BootLog.h`, `firmware/lib/dux_logic/src/BootLog.cpp` (registro puro), `firmware/src/core/BootReport.h`, `firmware/src/core/BootReport.cpp` (envoltorio) · modificar `firmware/src/api/ApiService.cpp` · no tocar `StorageService`, `firmware/test/**`
- **Hecho cuando:**
  - [ ] El registro es fijo, de 8 códigos de hasta 47 caracteres, sin memoria dinámica ni cerrojo, y solo se escribe en `setup()` antes de crear las tareas; añadir el noveno aviso lo descarta.
  - [ ] `/state` devuelve `bootWarnings` siempre (`[]` si no hay avisos) y figura en el OpenAPI.
  - [ ] Los códigos posibles son `section_restored_<sección>`, `output_disabled_<i>`, `profile_discarded`, `pin_conflict_<a>_<b>` y `led_budget_exceeded`.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (el registro de 8 códigos descarta el noveno; rojo y verde en `tools/tdd.py`); placa · arranque limpio: `bootWarnings` es `[]` (UAT-32); revisión de que nada escribe el registro después de crear las tareas.
- **Riesgo y autorización:** añade un campo a la API; sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-8 y C-14. Los avisos reales se rellenan en T-40, T-41 y T-42; el criterio de «10 avisos → 8» lo prueba aquí el registro de avisos en `dux_logic` (tdd).
- **Ejecución:** —

### T-40 · Desactivar al arrancar la salida inválida

- **Requisitos:** RF-31
- **Objetivo:** al arrancar en ESP32, una salida de `gpio` que no valida pasa a `pin` −1 y las demás salidas y secciones se conservan.
- **Archivos:** modificar `firmware/src/services/StorageService.cpp`, `firmware/src/services/StorageService.h` · no tocar `ProfileService`
- **Hecho cuando:**
  - [ ] Dado un `/config.json` con una de tres salidas inválida (incluido un valor fuera del rango del tipo), esa salida queda con `pin` −1, las otras dos y el resto de secciones se conservan, con aviso por Serie y `output_disabled_<i>` en `bootWarnings`.
  - [ ] Dos salidas con el mismo pin ≥ 0: la de mayor índice pasa a −1 con `output_disabled_<i>`.
  - [ ] Si poner el pin a −1 no basta (por ejemplo, `ledType` inválido), la salida se sustituye entera por la de `GpioConfig::defaults()` con `pin` −1 e `id = i`.
  - [ ] Un fallo no atribuible a una salida (más de 4 salidas, sección `power` inválida) deja `gpio` por defecto con aviso `section_restored_gpio`.
- **Pruebas:** manual: PF-72, PF-74, PF-75 · paso escrito en «Verificación» (ESP32 DevKit, con el LittleFS preparado)
- **Verificación:** placa · subir al LittleFS los cuatro `/config.json` de UAT-31 y comprobar el log de arranque y `/state` en cada uno.
- **Riesgo y autorización:** cambia lo que carga el arranque (RI-3, RG-12); subir el LittleFS y el firmware siempre se preguntan.
- **Notas:** DA-8 y RN-10. Una salida marcada por la máscara nunca se queda con un pin que el usuario no configuró. El presupuesto solo avisa (T-41). Diseño R-19 a R-22.
- **Ejecución:** —

### T-41 · Resolver al arrancar los conflictos de hardware

- **Requisitos:** RF-18, RF-20, RF-31
- **Objetivo:** al arrancar, un choque entre secciones cede la función correspondiente y una configuración que solo incumple el presupuesto se conserva, ambos con aviso.
- **Archivos:** modificar `firmware/src/main.cpp`, `firmware/src/core/HardwareValidation.cpp`, `firmware/src/core/BootReport.cpp` · no tocar los efectos
- **Hecho cuando:**
  - [ ] Hay una sola llamada al validador en `setup()`, después de `storageService.begin()` y `applyStartupProfile()` y antes de `ledDriver.configure()`.
  - [ ] Un choque entre secciones desactiva la función que cede (micrófono `enabled = false` o sensor `thermalThrottlingEnabled = false`), conserva sus pines, mantiene las salidas LED y escribe una línea por Serie y `pin_conflict_<a>_<b>` en `bootWarnings`.
  - [ ] Una configuración de `gpio` que solo supera el presupuesto se conserva entera, con aviso `led_budget_exceeded`.
  - [ ] Un pin de arranque válido (RF-17) no genera aviso de arranque.
- **Pruebas:** manual: PF-73 (el choque entre secciones no tiene caso PF) · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · LittleFS con un micrófono activo sobre un pin LED y otro con `gpio` por encima de T (UAT-31); log de arranque y `/state`.
- **Riesgo y autorización:** cambia lo que carga el arranque; si `configure` falla al arrancar con una configuración conservada por presupuesto, T-30 deja la traza y se aplica la configuración por defecto de la salida (a confirmar al probarlo); subir el LittleFS y el firmware siempre se preguntan.
- **Notas:** DA-6 y DA-8. Cubre carga, migración de archivos antiguos y perfil de arranque con una sola llamada.
- **Ejecución:** —

### T-42 · Adaptar los perfiles de arranque a ESP32

- **Requisitos:** RF-31
- **Objetivo:** al arrancar, un perfil de usuario que no valida se descarta con aviso y el perfil integrado Gledopto solo se crea en ESP32.
- **Archivos:** modificar `firmware/src/services/ProfileService.cpp`, `firmware/src/services/ProfileService.h`, `firmware/src/services/StorageService.cpp` · no tocar el resto
- **Hecho cuando:**
  - [ ] Dado un `/profiles.json` con un perfil inválido que es el de arranque, se descarta con el aviso `[profiles] skipping …` y `profile_discarded` en `bootWarnings`, y arranca el perfil por defecto; ninguna otra sección ni perfil se pierde.
  - [ ] En `esp32dev` existe el perfil Gledopto; en C3 y S3 no se crea (revisión de código, DT-15).
- **Pruebas:** manual: PF-76 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · LittleFS con el `/profiles.json` de UAT-31, log de arranque y `GET /api/v1/profiles`; compilación · `pio run -e esp32dev` (DT-15); revisión de código · creación del perfil Gledopto en C3 y S3, con el resultado en «Ejecución».
- **Riesgo y autorización:** cambia lo que carga el arranque; subir el LittleFS y el firmware siempre se preguntan.
- **Notas:** diseño R-21 y R-22, C-15. En C3 y S3 el resto del comportamiento es el de hoy.
- **Ejecución:** —

### T-43 · Medir el rendimiento de la entrega 2

- **Requisitos:** RNF-1, RNF-3, RNF-4, RNF-5, RNF-6, RNF-8
- **Objetivo:** el rendimiento y la memoria de la entrega 2 en ESP32 DevKit están medidos y comparados con el baseline, y los 50 ciclos de reconfiguración están anotados.
- **Archivos:** crear `docs/baseline/BASELINE_entrega2_<fecha>.md` · no tocar `firmware/**`
- **Hecho cuando:**
  - [ ] `pio run -e esp32dev` termina con 0 errores (DT-15) y las cinco escenas cumplen RNF-1 y RNF-4; RNF-5 con 10 min.
  - [ ] Con la configuración máxima aceptada y el efecto de menor `heapMinFreeBytes`: `heapFreeBytes` ≥ 30000 y `heapLargestBlockBytes` ≥ el mayor buffer + 8192 (RNF-3).
  - [ ] Los 50 ciclos de `PATCH /gpio` (1500 → 10 → 1500) en 60 min están medidos y anotados: `heapMinFreeBytes` frente al valor tras el primer ciclo (RNF-8, UAT-37); si la bajada supera 2048 B se anota también y se avisa al Orquestador (se adelantaría la regla de capacidad a `frameColors_` y al frame de transición).
  - [ ] Cada valor se compara con T-06 y T-21.
- **Pruebas:** no aplica: medición
- **Verificación:** placa · procedimiento de T-06 más los 50 ciclos con `python.exe tools/api_referencia.py` o un bucle del usuario.
- **Riesgo y autorización:** subir firmware y habla con la placa (los pregunta el arnés).
- **Notas:** en esta entrega RNF-8 se mide y se anota; empieza a bloquear en F3 (T-66). Seguimiento de T-21 (decisión del usuario del 2026-12-05): se revisan aquí los incumplimientos de RNF-1 aceptados como punto de partida, con los valores de `docs/baseline/BASELINE_entrega1_2026-12-05.md`: `frameTimeAvgUs` de smooth 13355, aggressive 10619, polar_ice 20927 y trig_ribbon 15646; `frameTimeMaxUs` de smooth 15044, polar_ice 51500 y trig_ribbon 30737. La aceptación no se extiende a la entrega 2: si siguen incumpliendo, se anota y decide el usuario.
- **Ejecución:** —

### T-44 · Preparar la liberación de la entrega 2

- **Requisitos:** RF-21, RNF-6
- **Objetivo:** versión, CHANGELOG y documentación de la entrega 2 están al día y sincronizados.
- **Archivos:** modificar `CHANGELOG.md`, `README.md`, `docs/wiki/API-v1.md`, `docs/wiki/Configuration-Schema.md`, `docs/wiki/GPIO-Profiles.md`, `docs/wiki/FAQ.md`, y los sitios de `.agentes/version.json` mediante `tools/version.py` · no tocar `.agentes/**`
- **Hecho cuando:**
  - [ ] `python.exe tools/version.py --write` (autorizado por el usuario) y `--check` sin errores.
  - [ ] El CHANGELOG anota los cambios de conducta: más de 4 salidas y valores fuera del tipo pasan de recortarse o ignorarse a rechazarse en ESP32, `duplicate_pin_outputs_<j>_<i>` pasa a `pin_conflict_output_<a>_output_<b>` sin compatibilidad (PA-4), el tope de LEDs T con su condición de medida, los avisos de arranque y que C3 y S3 no están probados en placa ni compilados (DT-15).
  - [ ] `API-v1.md`, `Configuration-Schema.md` y `GPIO-Profiles.md` documentan los códigos nuevos, `warnings`, `bootWarnings`, `configRejectedCount`, `heapLargestBlockBytes`, el presupuesto (un reinicio lo libera) y la regla de validación por placa; las notas de discrepancia de T-04 que ya no valgan se corrigen.
  - [ ] `pio run -e esp32dev` termina con 0 errores (DT-15).
- **Pruebas:** no aplica: documentación y versión
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); `python.exe tools/version.py --check` sin errores.
- **Riesgo y autorización:** `version.py --write` siempre pregunta; la etiqueta git la crea el usuario.
- **Notas:** DT-8. El manual de usuario lo amplía el Documentador en el cierre de fase.
- **Ejecución:** —

### T-45 · Caracterizar el streaming actual con un frame de rampa

- **Requisitos:** habilitadora
- **Objetivo:** existe un emisor DDP de pruebas y un registro de lo que el streaming escribe hoy en el bus con una rampa de 0 a 255, antes de mover el brillo y la gamma.
- **Archivos:** crear `tools/ddp_emisor.py`, `docs/baseline/STREAMING-REFERENCIA-<fecha>.md` · no tocar `firmware/**`
- **Hecho cuando:**
  - [ ] `tools/ddp_emisor.py` (solo biblioteca estándar) envía por UDP al puerto 4048 un frame DDP de color fijo o de rampa 0..255 por canal, durante un tiempo dado y con la cadencia elegida.
  - [ ] Con la rampa y brillo 128 y 255, el volcado de RF-28 de la salida 0 queda guardado: hoy el streaming no lleva gamma y se escala una sola vez (diseño C-16).
  - [ ] El mismo emisor envía un frame de (100, 100, 100) y el volcado correspondiente queda registrado.
- **Pruebas:** no aplica: caracterización del estado actual
- **Verificación:** placa · el dispositivo en modo cliente, `python.exe tools/ddp_emisor.py --host <ip> --rampa` y el volcado por Serie.
- **Riesgo y autorización:** envía UDP a la placa (lo pregunta el arnés); sube firmware si hace falta.
- **Notas:** el usuario no tiene emisores de terceros (acta 11): este emisor sirve también a T-65 y a UAT-1 y UAT-29. Diseño Z-19.
- **Ejecución:** —

### T-46 · Crear la bandera de escena determinista

- **Requisitos:** RF-35
- **Objetivo:** en una compilación `DUX_DEBUG`, una orden por Serie congela el reloj de efectos, fija la semilla de los efectos con azar y fija un `audioLevel`.
- **Archivos:** crear `firmware/src/core/DebugScene.h`, `firmware/src/core/DebugScene.cpp` · modificar `firmware/src/effects/EffectEngine.cpp`, `firmware/src/effects/EffectManager.cpp`, `firmware/src/effects/visual-only/EffectRandomColorPop.cpp`, `firmware/src/effects/audio-reactive/EffectStellarTwinkle.cpp`, y los seis efectos de audio que leen `millis()`/`micros()` directamente (`EffectAudioPulse.cpp`, `EffectAudioNeonEq.cpp`, `EffectAudioRainbowWave.cpp`, `EffectAudioSectionStrobe.cpp`, `EffectAudioSpectrum.cpp`, `EffectAudioSpectrumChase.cpp`; una línea cada uno), `firmware/src/api/ApiService.cpp`, `platformio.ini` · no tocar el driver
- **Hecho cuando:**
  - [ ] Todos los efectos leen el tiempo del reloj de efectos congelable y ninguno llama a `millis()` ni `micros()` por su cuenta (Grep sin resultados en `firmware/src/effects/**` salvo el reloj).
  - [ ] Con `DUX_DEBUG`, `POST /api/v1/debug/scene {"freeze":true,"timeMs":<t>,"seed":<s>,"audioLevel":<0..255>}` y `{"freeze":false}` existen solo por Serie.
  - [ ] Dada la misma escena con la bandera activa, dos volcados de RF-28 son idénticos.
  - [ ] En la compilación normal la orden no existe (respuesta de orden desconocida) y la bandera no se persiste: tras reiniciar está desactivada.
  - [ ] El gestor fija `audioLevel` al empezar el frame con el mutex de CoreState tomado.
- **Pruebas:** manual: PF-82, PF-83, PF-84 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · compilar con el entorno `DUX_DEBUG`, activar la bandera, pedir dos volcados y compararlos; compilar sin ella y comprobar que la orden no existe; reiniciar (UAT-35).
- **Riesgo y autorización:** añade un entorno o bandera de compilación `DUX_DEBUG` a `platformio.ini` (RS-7): lo autoriza el usuario al aprobar la tarea; sube firmware (lo pregunta el arnés).
- **Notas:** DA-11 y C-15. Es la primera tarea de funcionalidad de F3 (DT-7): sin ella se retiran los criterios byte a byte de RF-12 y RF-36. Las medidas de rendimiento se hacen con la compilación normal (SP-21).
- **Ejecución:** —

### T-47 · Hacer persistente el buffer lógico del driver

- **Requisitos:** RF-1, RF-14
- **Objetivo:** `frameColors_` es el buffer lógico persistente, con capacidad `max(ledCount, pico)` por salida, reservado al configurar y a cero tras reconfigurar.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp` · no tocar los efectos
- **Hecho cuando:**
  - [ ] El buffer se reserva con `new (std::nothrow)` en `configure`, solo si se supera la capacidad Σ max(`ledCount`, pico); el resto de reconfiguraciones no reservan.
  - [ ] Queda a cero tras reconfigurar, al activar un efecto y al pasar de streaming a efectos.
  - [ ] Cuando cambia `ledCount`, el buffer tiene el tamaño nuevo en el siguiente frame.
- **Pruebas:** manual: sin caso PF todavía (guion por escribir) · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · `PATCH /gpio` de `ledCount` 60 → 300 → 60 con un efecto en marcha: el frame se ve completo y a cero tras cada reconfiguración (volcado); revisión de que `ledCount` bajando y subiendo sin pasar del pico no reserva.
- **Riesgo y autorización:** toca el buffer central del driver (DA-9); sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** DA-9 (1) y DA-10; el frame de transición sigue la misma regla en T-49. Los picos y la capacidad se confirman solo si `configure` termina bien (T-30).
- **Ejecución:** —

### T-48 · Convertir el lienzo en vista del buffer lógico

- **Requisitos:** RF-1, RF-14
- **Objetivo:** `EffectCanvas1D` es una vista (puntero y tamaño) sobre el buffer lógico de una salida, sin memoria propia, y los 13 efectos visuales dejan de reservar el lienzo en cada frame.
- **Archivos:** modificar `firmware/src/effects/EffectCanvas1D.h`, `firmware/src/effects/EffectCanvas1D.cpp`, los 13 efectos de `firmware/src/effects/visual-only/*.cpp`, `firmware/src/drivers/LedDriver.h` (`pixelSpan(i)`) · no tocar los efectos de audio
- **Hecho cuando:**
  - [ ] `Grep` de `allocate()` en `firmware/src/effects/` sin resultados (hoy 16 apariciones en 13 efectos).
  - [ ] El lienzo no tiene memoria propia y su `blur` no reserva.
  - [ ] En escena determinista (T-46), el volcado de cada uno de los 13 efectos coincide con el de antes del cambio, byte a byte.
  - [ ] `flushToDriver` (`EffectCanvas1D.cpp:139-153`) se conserva y sigue enviando cada píxel por `setPixelColor`, de modo que ningún estado intermedio deja la tira sin imagen; hay un buffer lógico de 4 B por píxel y el del bus, sin tercera copia. Desde T-51 su bucle copia el buffer sobre sí mismo y es inocuo; retirarlo (los 13 efectos lo llaman) no entra en este documento.
- **Pruebas:** manual: sin caso PF todavía (guion por escribir) · paso escrito en «Verificación» (ESP32 DevKit, con el volcado)
- **Verificación:** placa · volcar antes y después de este cambio los 13 efectos con la bandera de T-46 y comparar; compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** toca 13 efectos; riesgo de regresión visual (RI-6); sube firmware (lo pregunta el arnés).
- **Notas:** DA-9 (2). Quince archivos de producción justificados: cada efecto cambia una línea de reserva por una vista y no se pueden dejar a medias. Los tres efectos con estela siguen vaciando el lienzo en cada frame hasta T-56 a T-58.
- **Ejecución:** —

### T-49 · Quitar las reservas del render

- **Requisitos:** RF-14
- **Objetivo:** ningún código alcanzable desde `renderFrame` reserva memoria; el frame de transición se reserva al configurar.
- **Archivos:** modificar `firmware/src/effects/EffectEngine.cpp`, `firmware/src/effects/EffectManager.cpp`, `firmware/src/drivers/LedDriver.cpp` (aviso al gestor al configurar) · no tocar los efectos
- **Hecho cuando:**
  - [ ] `Grep` de `new`, `new[]` y `malloc` en el código alcanzable desde `renderFrame` sin resultados, incluidos `EffectCanvas1D::blur` y `EffectEngine::blur1D` (que se hace en sitio, con el valor anterior en una variable).
  - [ ] El frame de transición se reserva al configurar con capacidad `max(ledCount, pico)` y `new (std::nothrow)`; una salida cuyo `ledCount` baja y vuelve a subir sin pasar del pico no hace ninguna reserva nueva.
  - [ ] Las comprobaciones de `nullptr` tras un `new` normal que no pueden cumplirse desaparecen.
- **Pruebas:** manual: PF-42, PF-99 · paso escrito en «Verificación» (ESP32 DevKit, más revisión)
- **Verificación:** placa · con un efecto 10 min, `heapMinFreeBytes` baja ≤ 2048 B respecto al valor a los 60 s (UAT-14); `Grep` con el resultado en «Ejecución».
- **Riesgo y autorización:** sube firmware (lo pregunta el arnés).
- **Notas:** DA-10 y RN-8. `EffectEngine::blur1D` se queda (sin usos hoy) y pasa a usar C-1 sin reservas; quitarlo sería un borrado que pide autorización y no se propone. Dónde vive el frame de transición lo decide el programador dentro de DA-9 y DA-10 (consulta-arquitectura si duda).
- **Ejecución:** —

### T-50 · Crear la tabla de salida en la librería

- **Requisitos:** RF-5, RF-10, RF-13, RF-30
- **Objetivo:** la librería construye la tabla de salida por canal y calcula el detector de 32 bits sobre bytes ya procesados.
- **Archivos:** crear `firmware/lib/dux_logic/src/OutputMath.h`, `firmware/lib/dux_logic/src/OutputMath.cpp` · no tocar `firmware/test/**`, `firmware/src/**`
- **Hecho cuando:**
  - [ ] La tabla gamma es `LUT[i] = ⌊255·(i/255)^2,2 + 0,5⌋`, igual que `gammaLut()`: `LUT[0] = 0`, `LUT[255] = 255`, no decreciente, `LUT[14] = 0` y `LUT[15] = 1`.
  - [ ] Para todo B, K y canal 0..255, la tabla de una salida da `límite(⌊LUT[c]·B·K/65025 + 0,5⌋)` byte a byte contra una referencia en coma flotante; la variante sin gamma (streaming) da `límite(⌊c·B·K/65025 + 0,5⌋)`.
  - [ ] El límite de potencia es la escala fija del peor caso de hoy y se aplica una sola vez.
  - [ ] El detector de 32 bits devuelve la misma firma para la misma entrada, sin depender del número de LEDs.
  - [ ] Una función pura decide el envío: envía si la firma cambió, si pasaron 1000 ms desde el último envío o si es el primer frame tras `begin()` o reconfigurar; T-64 solo la integra.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** ninguno.
- **Notas:** RN-3, RN-7 y C-2. La función del detector (FNV-1a u otra) y la forma de calcular la tabla son del programador mientras cumplan RN-3 y RN-7. El límite se replica de `LedDriver.cpp` (escala fija calculada en `:132-139` y aplicada en `:268-283`; PA-15 del análisis).
- **Ejecución:** —

### T-51 · Aplicar la tabla de salida con gamma al enviar

- **Requisitos:** RF-5, RF-10
- **Objetivo:** `show(fuente, brillo, mezcla)` envía cada salida a través de su tabla (gamma para efectos, límite) y los backends reciben bytes ya procesados.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp`, `firmware/src/drivers/LedDriverNeoPixelBus.h`, `firmware/src/drivers/LedDriverNeoPixelBus.cpp`, `firmware/src/drivers/LedDriverFastLed.h`, `firmware/src/drivers/LedDriverFastLed.cpp`, `firmware/src/drivers/LedDriverDigital.h`, `firmware/src/drivers/LedDriverDigital.cpp`, `firmware/src/effects/EffectManager.cpp`, `firmware/src/services/SyncService.cpp` · no tocar los efectos
- **Hecho cuando:**
  - [ ] `setPixelColor` y `setOutputColor` escriben solo el buffer lógico; `show` aplica por salida la tabla (con gamma si la fuente es «efectos», sin ella si es «externo» y sin gamma en las salidas digitales) y entrega a los backends los bytes con `writeBusPixel` y `writeBusLevel`; los backends ya no limitan.
  - [ ] El gestor pasa brillo 255 (neutro) mientras los efectos siguen escalando por brillo (lo cambia T-53), de modo que no hay brillo doble; el streaming llama a `show(externo, 255)` con su `scaleRgb` de hoy.
  - [ ] En escena determinista, el volcado de RF-28 coincide con la fórmula de RN-3 con B = 255 (gamma y límite una sola vez).
  - [ ] El volcado sigue leyendo el bus (lo enviado).
- **Pruebas:** manual: sin caso PF todavía (guion por escribir) · paso escrito en «Verificación» (ESP32 DevKit, con el volcado; la fórmula está probada en T-50)
- **Verificación:** placa · volcado de lava_flow con B = 255 comparado con la fórmula de RN-3 (UAT-10 en la verificación de fase) y compilación · `pio run -e esp32dev` (DT-15); revisión de código (con FastLED comentado, DT-15) · firmas `writeBusPixel`, `writeBusLevel` y `showOutput` con `override` y su bloque `#if` en `LedDriverFastLed.*`, con el resultado en «Ejecución».
- **Riesgo y autorización:** cambia lo que se ve (gamma 2,2: riesgo aceptado por el usuario, acta 11); CHANGELOG en T-67; sube firmware (lo pregunta el arnés).
- **Notas:** DA-9 (3, 4) y DT-6. Diez archivos de producción justificados: el contrato `writeBusPixel` cambia en los tres backends a la vez (lo propio de FastLED no se compila mientras su entorno siga comentado, DT-15) y el streaming debe seguir entrando por la tabla sin doble gamma. La mezcla de transición sigue escribiendo el buffer hasta T-52 (las tres estelas no están todavía).
- **Ejecución:** —

### T-52 · Mezclar la transición dentro de show()

- **Requisitos:** RF-7
- **Objetivo:** la mezcla de la transición se hace dentro de `show()` en espacio lógico, sin escribir en el buffer lógico.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp`, `firmware/src/effects/EffectManager.cpp` · no tocar los backends
- **Hecho cuando:**
  - [ ] `show(fuente, brillo, mezcla)` acepta la mezcla (frame anterior, `t256`, estilo) y la aplica antes de la tabla; `applyTransitionFrame` ya no llama a `setPixelColor`.
  - [ ] En un `fade`, cada canal de cada píxel queda entre el mínimo y el máximo del origen y el destino; en un `wipe`, cada píxel es el de origen o el de destino; la salida es la tabla de RN-3 aplicada a la mezcla.
  - [ ] Con dos efectos del mismo color fijo y límite con escala < 1, ningún frame de la transición es más oscuro que el saliente ni que el entrante.
  - [ ] El frame de transición usa la capacidad de T-49 y el buffer lógico no se modifica durante la transición.
- **Pruebas:** manual: PF-19, PF-20 · paso escrito en «Verificación» (ESP32 DevKit, con el volcado)
- **Verificación:** placa · la secuencia de T-16 repetida con el volcado en tres instantes (UAT-7).
- **Riesgo y autorización:** cambia el camino de las transiciones; sube firmware (lo pregunta el arnés).
- **Notas:** DA-9 (4): mezclar escribiendo en el buffer lógico destruiría la estela persistente de RF-2. Mantiene RF-7 de la entrega 1.
- **Ejecución:** —

### T-53 · Aplicar el brillo global solo en la tabla

- **Requisitos:** RF-10, RF-6
- **Objetivo:** el brillo global se aplica una sola vez, en la tabla de salida, y ningún efecto lo lee.
- **Archivos:** modificar los 22 efectos de `firmware/src/effects/visual-only/*.cpp` y `firmware/src/effects/audio-reactive/*.cpp`, `firmware/src/effects/EffectEngine.cpp`, `firmware/src/effects/EffectEngine.h`, `firmware/src/effects/EffectManager.cpp` · no tocar los backends
- **Hecho cuando:**
  - [ ] `Grep` de `s.brightness`/`currentState.brightness` en `firmware/src/effects/**` sin lecturas en los efectos (hoy 30 apariciones en los 22 archivos).
  - [ ] El gestor pasa `state.brightness` a `show()` y `scaleColor`/`scaleColorFloat` ya no escalan por brillo: el tope de la ganancia total pasa a 1 (RN-4).
  - [ ] En escena determinista, el volcado coincide con RN-3 para B = 30, 120 y 255 (UAT-10).
  - [ ] Stellar Twinkle a B = 50 con música fuerte no supera el brillo elegido.
- **Pruebas:** manual: PF-15, PF-87, PF-88 · paso escrito en «Verificación» (ESP32 DevKit, con el volcado; la fórmula está probada en T-50)
- **Verificación:** placa · volcado de lava_flow y Stellar Twinkle a los tres brillos frente a la fórmula de RN-3; `Grep` con el resultado en «Ejecución».
- **Riesgo y autorización:** toca los 22 efectos (RI-11); cambia el redondeo del brillo; CHANGELOG en T-67; sube firmware (lo pregunta el arnés).
- **Notas:** DA-9 y DT-6. Veintiséis archivos de producción justificados: es el mismo cambio mecánico en cada efecto; partirlo duplicaría el brillo entre tareas. La firma de `scaleColor` la decide el programador.
- **Ejecución:** —

### T-54 · Enviar el streaming por la tabla sin gamma

- **Requisitos:** RF-29, RF-10
- **Objetivo:** los frames DDP y E1.31 se escriben en el buffer lógico y salen por la tabla con brillo global, límite y sin gamma; `scaleRgb` desaparece.
- **Archivos:** modificar `firmware/src/services/SyncService.cpp`, `firmware/src/services/SyncService.h` · no tocar el driver
- **Hecho cuando:**
  - [ ] `renderExternalFrame` ya no llama a `scaleRgb` y llama a `show(externo, B)`.
  - [ ] Un frame (100, 100, 100) con B = 255 sale con 100 (y no `LUT[100]`); con B = 128, con 50; con límite activo, aplicado una vez.
  - [ ] El redondeo pasa de hacia abajo a «al más cercano» (diferencia ≤ 1).
  - [ ] Al pasar de streaming a efectos el buffer lógico queda a cero.
- **Pruebas:** manual: PF-92, PF-93 · paso escrito en «Verificación» (ESP32 DevKit, con el emisor de T-45; la fórmula está probada en T-50)
- **Verificación:** placa · `python.exe tools/ddp_emisor.py --host <ip> --color 100,100,100` con B = 255 y 128, y volcado (UAT-29).
- **Riesgo y autorización:** cambia el redondeo del streaming; CHANGELOG en T-67; sube firmware y envía UDP a la placa (los pregunta el arnés).
- **Notas:** RN-16 y RF-29. No hay opción `streamingGamma` (acta 11). Compárese con la referencia de T-45.
- **Ejecución:** —

### T-55 · Crear el paso de estela por tiempo en la librería

- **Requisitos:** RF-2, RF-30
- **Objetivo:** la librería atenúa una estela por tiempo y compone cada canal como `max(fondo, estela)`.
- **Archivos:** modificar `firmware/lib/dux_logic/src/PixelOps.h`, `firmware/lib/dux_logic/src/PixelOps.cpp` · no tocar `firmware/test/**`, los efectos
- **Hecho cuando:**
  - [ ] Un paso de atenuación deja cada canal en `⌊V·(255 − fade)/255⌋`, menor que V si V > 0 y fade > 0.
  - [ ] Para todo V de 0 a 255 y todo `fade` entero de 18 a 24, la secuencia llega a 0 en ≤ 60 pasos.
  - [ ] El número de pasos depende del tiempo: un paso de `fade` por cada 25 ms con el resto acumulado entre frames, igual para frames de 10 a 40 ms.
  - [ ] El canal de salida es `max(fondo, estela)` y el byte alto vale 0.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (barrido de RF-2; rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** ninguno.
- **Notas:** RN-15 y SP-19. `fade = 24 − 6·levelNorm` por paso de 25 ms viene de Gradient Meteor (PA-14). Cómo se acumulan los pasos entre frames es del programador mientras cumpla RN-15.
- **Ejecución:** —

### T-56 · Dar estela persistente a Gradient Meteor

- **Requisitos:** RF-2
- **Objetivo:** Gradient Meteor pinta solo la cabeza y su cola sale de la atenuación persistente entre frames.
- **Archivos:** modificar `firmware/src/effects/visual-only/EffectGradientMeteor.cpp` · no tocar los otros efectos
- **Hecho cuando:**
  - [ ] El efecto no vacía el canvas en cada frame; pinta la cabeza y la cola sale de `fade = 24 − 6·levelNorm` por paso de 25 ms (hoy pinta toda la cola con `tailLen`).
  - [ ] Cada canal de salida es `max(fondo, estela)`.
  - [ ] Retirada la fuente, todo píxel vuelve al fondo en ≤ 60 pasos.
  - [ ] Al activar el efecto y al reconfigurar, el buffer parte a cero.
- **Pruebas:** manual: caso propio por escribir (PF-89 recorre los tres efectos y se cita en T-58) · paso escrito en «Verificación» (ESP32 DevKit; la atenuación está probada en T-55)
- **Verificación:** placa · con la bandera de T-46, volcados sucesivos: cabeza con cola decreciente y vuelta al fondo (UAT-2); `Grep` de `clear(` en el efecto.
- **Riesgo y autorización:** cambia lo que se ve (CU-1); CHANGELOG en T-67; sube firmware (lo pregunta el arnés).
- **Notas:** diseño Z-3 (`EffectGradientMeteor.cpp:43-69`).
- **Ejecución:** —

### T-57 · Dar estela persistente a Scanning Pulse

- **Requisitos:** RF-2
- **Objetivo:** Scanning Pulse gana una atenuación persistente entre frames, que hoy no tiene (solo `blur`).
- **Archivos:** modificar `firmware/src/effects/visual-only/EffectScanningPulse.cpp` · no tocar los otros efectos
- **Hecho cuando:**
  - [ ] El efecto no vacía el canvas en cada frame y usa la atenuación de Gradient Meteor (`fade = 24 − 6·levelNorm` por paso de 25 ms).
  - [ ] Cada canal de salida es `max(fondo, estela)`.
  - [ ] Retirada la fuente, todo píxel vuelve al fondo en ≤ 60 pasos y no queda ninguno fijo.
  - [ ] Al activar el efecto y al reconfigurar, el buffer parte a cero.
- **Pruebas:** manual: caso propio por escribir (PF-89 recorre los tres efectos y se cita en T-58) · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · volcados sucesivos con la bandera de T-46 (UAT-2); `Grep` de `clear(` en el efecto.
- **Riesgo y autorización:** cambia lo que se ve; CHANGELOG en T-67; sube firmware (lo pregunta el arnés).
- **Notas:** diseño Z-3 (`EffectScanningPulse.cpp:44`, `:65`, `:69`).
- **Ejecución:** —

### T-58 · Dar estela persistente a Triple Chase

- **Requisitos:** RF-2
- **Objetivo:** Triple Chase aplica el fondo como suelo (`max`) y no lo pinta encima de la estela.
- **Archivos:** modificar `firmware/src/effects/visual-only/EffectTripleChase.cpp` · no tocar los otros efectos
- **Hecho cuando:**
  - [ ] El efecto no vacía el canvas en cada frame y usa la atenuación de Gradient Meteor.
  - [ ] El fondo es el suelo de cada canal (`max(fondo, estela)`) y no se compone en cada píxel encima de la estela (hoy `:54`).
  - [ ] Con las escenas `show` y `aggressive` de `IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md`, ningún píxel queda fijo con un valor distinto del fondo durante más de 60 pasos tras retirarse la fuente.
  - [ ] Al activar el efecto y al reconfigurar, el buffer parte a cero.
- **Pruebas:** manual: PF-89 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · volcados sucesivos de las escenas `show` y `aggressive` con la bandera de T-46 (UAT-2).
- **Riesgo y autorización:** el roadmap (`:183-186`) quitó el posprocesado acumulativo de Triple Chase por «LEDs aparentemente fijos»: la causa real no está verificada (RI-9); sube firmware (lo pregunta el arnés).
- **Notas:** diseño Z-3, D-2 y P-3. El criterio numérico de T-55 (barrido) cubre la parte matemática.
- **Ejecución:** —

### T-59 · Capturar el golden de los 13 efectos

- **Requisitos:** RF-36
- **Objetivo:** existe una referencia byte a byte de los 13 efectos de `visual-only` a brillo 30, 120 y 255 y un script que la compara.
- **Archivos:** crear `tools/golden_efectos.py`; el script escribe `firmware/test/golden/` al capturar (salida del script, no se edita a mano) · no tocar `firmware/src/**`
- **Hecho cuando:**
  - [ ] El script captura por Serie, en una compilación `DUX_DEBUG` y en escena determinista, el volcado de los 13 efectos a B = 30, 120 y 255, y los compara con la referencia con tolerancia 0.
  - [ ] Antes de capturar, dos volcados seguidos de cada escena son idénticos (UAT-35).
  - [ ] Un cambio provocado de un byte falla señalando el efecto y el brillo.
  - [ ] La captura se hace con el grupo RF-1, RF-2, RF-5, RF-10 y RF-14 terminado (T-47 a T-58) y antes de R3.
- **Pruebas:** no aplica: es la herramienta de comparación; su verificación es provocar el fallo
- **Verificación:** placa · `python.exe tools/golden_efectos.py --capturar --puerto <COM>` y después `--comparar`; cambiar un byte a mano en la referencia y ver el fallo.
- **Riesgo y autorización:** abre el puerto serie y sube la compilación `DUX_DEBUG` (lo pregunta el arnés).
- **Notas:** C-19 y DA-11. Los efectos de R2 (Lava Flow, Polar Ice, Trig Ribbon) tienen tolerancia 0 hasta T-63 y ±2 por canal si R2 se hace, con nueva captura anotada en el CHANGELOG. Si los efectos compilan en `native` (no lo hacen hoy, RI-21), el comparador pasa a native.
- **Ejecución:** —

### T-60 · Sacar de los bucles los cálculos fijos del frame

- **Requisitos:** RF-12
- **Objetivo:** los cálculos que no cambian entre píxeles de un mismo frame se hacen una vez antes del bucle, sin cambiar el resultado.
- **Archivos:** modificar `firmware/src/effects/EffectEngine.cpp` y los efectos donde un cálculo constante está dentro del bucle por píxel (como mínimo `firmware/src/effects/visual-only/EffectLavaFlow.cpp`, `firmware/src/effects/visual-only/EffectPolarIce.cpp`, `firmware/src/effects/visual-only/EffectTripleChase.cpp`, `firmware/src/effects/audio-reactive/EffectTrigRibbon.cpp`, `firmware/src/effects/audio-reactive/EffectStellarTwinkle.cpp`, `firmware/src/effects/audio-reactive/EffectAudioNeonEq.cpp`) · no tocar el driver
- **Hecho cuando:**
  - [ ] Cada cálculo que no depende del píxel sale del bucle: el `scaleColorFloat(s.backgroundColor…)` de Lava Flow y Polar Ice (línea 54), Triple Chase L54, Trig Ribbon L62, Stellar Twinkle L81 y Audio Neon EQ L118, y `reactiveGain()` (que contiene el `powf`, `EffectEngine.cpp:90` y `:251`) se calcula una vez por frame y no por llamada a `scaleColorFloat`; además los que la búsqueda encuentre.
  - [ ] Con la bandera de T-46, `audioLevel` 0 y `audioLevel` 200, los volcados antes y después son idénticos byte a byte en cada efecto tocado.
  - [ ] La comparación del golden de T-59 sigue pasando para los efectos visuales.
- **Pruebas:** manual: PF-85 (los volcados a `audioLevel` 0 y 200 no tienen caso PF) · paso escrito en «Verificación» (ESP32 DevKit, con el volcado)
- **Verificación:** placa · volcar antes de empezar los efectos afectados a `audioLevel` 0 y 200, aplicar el cambio y volver a volcar (UAT-12); `python.exe tools/golden_efectos.py --comparar`.
- **Riesgo y autorización:** sube firmware (lo pregunta el arnés).
- **Notas:** RF-12 y RI-1: R3 va antes de R2. Cuestionador #4: el `powf` por píxel no está escrito en los efectos sino dentro de `reactiveGain()`, que `scaleColorFloat` llama en cada píxel; no hay ninguna `cosf` y Lava Flow, Polar Ice y Trig Ribbon tienen 2 `sinf` por píxel cada uno (RN-14 contaba 4, 4 y 3 sin verificar). Esto reduce R2 a una tabla de seno (T-62, T-63).
- **Ejecución:** —

### T-61 · Medir la puerta de R2

- **Requisitos:** RF-11, RNF-2
- **Objetivo:** queda decidido con datos si R2 se hace.
- **Archivos:** crear `docs/baseline/PUERTA-R2-<fecha>.md` · no tocar `firmware/**`
- **Hecho cuando:**
  - [ ] Con R3 aplicada, se mide tres veces `frameTimeAvgUs` (lectura a los 40 s tras `reset`) en Lava Flow, Polar Ice y Trig Ribbon con las escenas del baseline, y se anotan mediana y dispersión (máximo menos mínimo) de cada uno junto a las tres mediciones de T-06.
  - [ ] La decisión es: R2 se hace si algún efecto supera `frameTimeAvgUs` = 8000 µs o si R3 mejora la mediana menos que la dispersión de las tres mediciones previas; si no, no se hace y se anota la medición.
  - [ ] Si R2 no se hace, «Ejecución» dice que T-62 y T-63 deben pasar a `descartada` para que el Orquestador pida refasear.
- **Pruebas:** no aplica: medición
- **Verificación:** placa · compilación normal (no `DUX_DEBUG`), el procedimiento de T-06 sobre los tres efectos.
- **Riesgo y autorización:** subir firmware (lo pregunta el arnés).
- **Notas:** RI-24: con la línea base publicada (215 µs en Lava Flow) la primera condición es improbable y decide la segunda. DT-9.
- **Ejecución:** —

### T-62 · Crear las tablas de R2 en la librería

- **Requisitos:** RF-11, RF-30
- **Objetivo:** la librería ofrece una tabla de seno con aritmética entera dentro de la tolerancia de R2.
- **Archivos:** modificar `firmware/lib/dux_logic/src/PixelOps.h`, `firmware/lib/dux_logic/src/PixelOps.cpp` · no tocar `firmware/test/**`, los efectos
- **Hecho cuando:**
  - [ ] La tabla cubre el dominio de las llamadas a `sinf` por píxel de Lava Flow, Polar Ice y Trig Ribbon (si T-60 deja algún `powf` por píxel, también el suyo).
  - [ ] El error máximo por canal, convertido a color, es ≤ 2 sobre 255 frente a la versión en coma flotante en un barrido exhaustivo del dominio.
  - [ ] La ruta no usa funciones trascendentes en coma flotante.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** ninguno.
- **Notas:** condicional a T-61 (DT-9). RN-14 contaba 4, 4 y 3 llamadas sin verificar; hoy son 2 `sinf` por píxel en Lava Flow, Polar Ice y Trig Ribbon, y no hay `cosf`; el dominio y los parámetros salen de leer los tres efectos.
- **Ejecución:** —

### T-63 · Sustituir las llamadas trigonométricas por tablas

- **Requisitos:** RF-11, RNF-2
- **Objetivo:** Lava Flow, Polar Ice y Trig Ribbon usan la tabla de seno de T-62 en lugar de `sinf` por píxel (y de `powf` si T-60 deja alguno).
- **Archivos:** modificar `firmware/src/effects/visual-only/EffectLavaFlow.cpp`, `firmware/src/effects/visual-only/EffectPolarIce.cpp`, `firmware/src/effects/audio-reactive/EffectTrigRibbon.cpp` · no tocar los otros efectos
- **Hecho cuando:**
  - [ ] `Grep` de `sinf`, `cosf` y `powf` dentro del bucle por píxel de los tres efectos sin resultados (hoy `sinf` ×2 por píxel en cada uno).
  - [ ] La diferencia por canal frente al volcado de T-60 es ≤ 2 sobre 255 (esto bloquea la entrega).
  - [ ] Se mide `frameTimeAvgUs` tres veces tras R2 y se anotan mediana y dispersión (no bloquea, RNF-2).
  - [ ] El golden de los tres efectos se vuelve a capturar con tolerancia ±2 y la nueva captura se anota para el CHANGELOG.
- **Pruebas:** manual: PF-85 (Lava Flow y Polar Ice con tolerancia ±2, comparando con la referencia anterior antes de recapturar; Trig Ribbon sin caso PF) · paso escrito en «Verificación» (ESP32 DevKit; la tolerancia está probada en T-62)
- **Verificación:** placa · `python.exe tools/golden_efectos.py --comparar` con tolerancia ±2 en los tres efectos y las tres mediciones.
- **Riesgo y autorización:** cambia el cálculo (≤ 2 sobre 255); sube firmware (lo pregunta el arnés).
- **Notas:** condicional a T-61 (DT-9). No se fija porcentaje de mejora: el ESP32 tiene FPU y la ganancia será menor que en C3 (RI-13). El golden de T-59 cubre los 13 efectos `visual-only` y Trig Ribbon es `audio-reactive`: su diferencia se comprueba por volcado frente a T-60 (criterio 2), no con el golden (acta del 2026-12-01).
- **Ejecución:** —

### T-64 · Omitir show() cuando el frame no cambia

- **Requisitos:** RF-13, RF-8
- **Objetivo:** una salida cuyo frame procesado no ha cambiado no se envía, salvo el refresco de 1000 ms.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp` · no tocar los backends ni los efectos
- **Hecho cuando:**
  - [ ] Cada salida guarda un detector de 32 bits (4 B de firma y 4 B de instante) calculado sobre los bytes procesados, no sobre cada LED.
  - [ ] Un frame sin cambios no llama a `showOutput(i)`, salvo un refresco cada 1000 ms; tras `begin()` o reconfiguración se envía siempre.
  - [ ] Con el efecto Fijo 10 s sin cambios, `showCount` solo sube por el refresco; al cambiar un parámetro que altere un byte, el siguiente frame se envía.
  - [ ] Un falso «sin cambios» (probabilidad ≤ 2⁻³² por frame) se corrige en ≤ 1000 ms.
- **Pruebas:** manual: PF-90, PF-91 · paso escrito en «Verificación» (ESP32 DevKit, con `showCount`; el detector y la decisión de envío están probados en T-50)
- **Verificación:** placa · efecto Fijo 10 s con `showCount` y cambio de un parámetro (UAT-13); degradado y efecto en pausa igual.
- **Riesgo y autorización:** riesgo aceptado por el usuario (RI-7): una interferencia que corrompa la tira no se corrige hasta el siguiente refresco; sube firmware (lo pregunta el arnés).
- **Notas:** RN-7 y DA-9 (4). Desde esta tarea RF-8 dice «exactamente uno cuando el frame cambió». Va después de R3 y de la puerta de R2 (orden de RI-1); el streaming también se beneficia.
- **Ejecución:** —

### T-65 · Revisar el streaming contra el criterio de RF-1

- **Requisitos:** RF-1
- **Objetivo:** consta por revisión de código qué caminos del streaming siguen pudiendo usar memoria liberada tras las entregas 1 y 3 (la carrera del driver se documenta, no se corrige) y queda medida la prueba de 30 s de DDP con reconfiguración.
- **Archivos:** crear `docs/baseline/REVISION-STREAMING-<fecha>.md` · no tocar `firmware/**`
- **Hecho cuando:**
  - [ ] El archivo lista cada escritura del streaming (buffer lógico, bus, `frontBuffer_` y `stagingBuffer_`) y dice si queda protegida (T-19, T-20) o es la carrera del driver sin corregir (decisión del usuario del 2026-11-29), con el buffer lógico de T-47 incluido.
  - [ ] Confirma que un frame de tamaño distinto a la configuración vigente se descarta (T-19, PA-2) y que no depende del mutex de CoreState.
  - [ ] Se confirma por revisión que `ensureFrameBuffers` solo libera con `frameMutex_` (T-19) y que `dux-render` no lee `syncConfig_` (T-20).
  - [ ] Se anota el resultado de la prueba de 30 s de DDP con una reconfiguración por segundo (reinicio sí o no y `heapMinFreeBytes`); no bloquea la entrega mientras la limitación esté documentada en T-22.
- **Pruebas:** no aplica: revisión de código
- **Verificación:** revisión de código · lectura de `SyncService.cpp` y de `LedDriver.cpp` con el resultado escrito en el archivo; la prueba de 30 s de DDP con una reconfiguración de `ledCount` por segundo (sin reinicio, `heapMinFreeBytes` ≤ 2048 B) la ejecuta el Probador en la verificación de fase con `tools/ddp_emisor.py` (UAT-1).
- **Riesgo y autorización:** ninguno.
- **Notas:** RF-1 (Cuestionador #10: «no es observable desde fuera»), DA-5 y RG-11. La carrera del driver no se corrige (decisión del usuario, 2026-11-29): la UAT-1 de F3 puede fallar y se anota como limitación conocida, no como defecto bloqueante (PQ-4).
- **Ejecución:** —

### T-66 · Medir el rendimiento de la entrega 3

- **Requisitos:** RNF-1, RNF-3, RNF-4, RNF-5, RNF-6, RNF-8
- **Objetivo:** el rendimiento, la memoria y la estabilidad de la entrega 3 en ESP32 DevKit están medidos y comparados con el baseline y la entrega 2.
- **Archivos:** crear `docs/baseline/BASELINE_entrega3_<fecha>.md` · no tocar `firmware/**`
- **Hecho cuando:**
  - [ ] `pio run -e esp32dev` termina con 0 errores (DT-15) y las escenas del baseline cumplen RNF-1 y RNF-4; RNF-5 con 10 min.
  - [ ] Con la configuración máxima aceptada, `heapFreeBytes` ≥ 30000 y `heapLargestBlockBytes` ≥ el mayor buffer + 8192 (RNF-3), y T de la entrega 2 sigue valiendo (o se reajusta con constancia en el CHANGELOG).
  - [ ] Los 50 ciclos de reconfiguración en 60 min cumplen RNF-8 y esta vez bloquean; si falla, se avisa al Orquestador para ampliar la regla de capacidad a `ensureFrameBuffers` (RG-4).
  - [ ] Con DDP durante la medición, `fps` y `frameTimeMaxUs` siguen cumpliendo RNF-1 (RG-3).
- **Pruebas:** no aplica: medición
- **Verificación:** placa · procedimiento de T-06 y T-43 más `tools/ddp_emisor.py`.
- **Riesgo y autorización:** subir firmware y enviar UDP a la placa (los pregunta el arnés).
- **Notas:** RS-9 y RI-16. El tope de LEDs se vuelve a medir aquí (UAT-20, UAT-37).
- **Ejecución:** —

### T-67 · Preparar la liberación de la entrega 3

- **Requisitos:** RF-5, RF-29, RNF-6
- **Objetivo:** versión, CHANGELOG y documentación de la entrega 3 están al día y sincronizados.
- **Archivos:** modificar `CHANGELOG.md`, `README.md`, `docs/wiki/API-v1.md`, `docs/wiki/Architecture.md`, `docs/wiki/Configuration-Schema.md`, y los sitios de `.agentes/version.json` mediante `tools/version.py` · no tocar `.agentes/**`
- **Hecho cuando:**
  - [ ] `python.exe tools/version.py --write` (autorizado por el usuario) y `--check` sin errores.
  - [ ] El CHANGELOG anota gamma 2,2 (cambia el aspecto de los perfiles guardados), el tope de la ganancia reactiva en la tabla, el redondeo del brillo del streaming (hacia abajo → al más cercano), las estelas, el nuevo tope T si cambió, la tolerancia ±2 de R2 si se hizo y que C3 y S3 no están probados en placa ni compilados (DT-15).
  - [ ] `Architecture.md` describe el camino del píxel (buffer lógico → tabla de salida → backend) y `API-v1.md` la orden `debug/scene` solo con `DUX_DEBUG`.
  - [ ] `pio run -e esp32dev` termina con 0 errores (DT-15).
- **Pruebas:** no aplica: documentación y versión
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); `python.exe tools/version.py --check` sin errores.
- **Riesgo y autorización:** `version.py --write` siempre pregunta; la etiqueta git la crea el usuario.
- **Notas:** DT-1: si G6 se hace, F4 libera otra versión; si se corta, este es el cierre del desarrollo. El CHANGELOG anota también que `fftSize` queda reservado sin efecto y que la documentación ya no promete FFT (T-73, RF-37 y RF-38).
- **Ejecución:** —

### T-73 · Retirar de la documentación la promesa de FFT

- **Requisitos:** RF-37, RF-38
- **Objetivo:** ni la documentación ni la interfaz afirman que el firmware calcula una FFT o frecuencias reales, y `fftSize` figura como ajuste reservado sin efecto, con su validación intacta.
- **Archivos:** modificar `README.md` (línea 91), `docs/wiki/Architecture.md` (líneas 28 y 56), `docs/wiki/Configuration-Schema.md` (línea 108), `data/ui/docs.html`, `data/ui/microphone-config.html`, `data/ui/api-config-microphone.html`, `data/ui/i18n/es.json`, `data/ui/i18n/en.json`, `firmware/src/api/ApiService.cpp` (solo el texto de la etiqueta «FFT Size» de la página incrustada y la `description` de `fftSize` en el OpenAPI) · no tocar `firmware/src/core/Config.cpp` ni `Config.h` (la validación no cambia), `firmware/src/services/**`
- **Hecho cuando:**
  - [ ] `Grep` sensible a mayúsculas de `\bFFT\b` y, insensible, de `espectro de frecuencias|frequency spectrum` en `README.md`, `docs/wiki/`, `data/ui/` y los textos de `ApiService.cpp` solo encuentra la etiqueta del campo `fftSize` indicada como reservada sin efecto; los identificadores (`fftSize`, `invalid_microphone_fft_size`, el enum del OpenAPI y las claves JSON de los ejemplos) se conservan. README:91 describe Audio Spectrum por nivel RMS, no por frecuencias; Architecture:28 describe nivel, beat y peak hold.
  - [ ] La ayuda de la interfaz y la descripción de `fftSize` en el OpenAPI dicen que el ajuste no tiene efecto y se conserva por compatibilidad.
  - [ ] En ESP32, `PATCH /api/v1/config/microphone {"microphone":{"fftSize":512}}` responde HTTP 200 y con 300 responde `invalid_microphone_fft_size`, como antes del cambio (UAT-39).
  - [ ] `pio run -e esp32dev` termina con 0 errores (DT-15).
- **Pruebas:** manual: PF-37, PF-38, PF-97 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** manual · `Grep` de la búsqueda de UAT-38 sin afirmaciones de FFT; placa · el usuario sube el firmware y el sistema de archivos (`pio run -e esp32dev -t upload` y `-t uploadfs`) y lanza `PATCH /api/v1/config/microphone` con 512 y con 300 (UAT-39; el análisis la llama `/microphone`, la ruta real es `ApiService.cpp:985`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** solo cambia textos y una descripción del OpenAPI (RF-38 prohíbe tocar la validación); sube firmware y sistema de archivos (lo pregunta el arnés). Las órdenes HTTP las lanza el usuario (DT-13).
- **Notas:** RN-17 y opción A del usuario (2026-11-29): no se añade FFT; el audio sigue siendo RMS, beat y peak hold. Ocho archivos de texto más `ApiService.cpp`: son cambios de redacción independientes que se verifican juntos con una sola búsqueda; partirlos dejaría trozos sin verificación propia. Los números de línea son los de hoy; la búsqueda de los criterios manda. `firmware/config/POWER_CONFIG_GUIDE.md:329` y `VoltageOptimizer-README.md:201` hablan de «FFT-based consumption prediction» (otro asunto, no del micrófono): no se tocan.
- **Ejecución:** —

### T-68 · Crear la correspondencia de G6 en la librería

- **Requisitos:** RF-22, RF-23, RF-24, RF-25, RF-30
- **Objetivo:** una única correspondencia píxel físico → píxel lógico resuelve espejo, invertir y desplazar en el orden de RN-12.
- **Archivos:** modificar `firmware/lib/dux_logic/src/OutputMath.h`, `firmware/lib/dux_logic/src/OutputMath.cpp` · no tocar `firmware/test/**`, `firmware/src/**`
- **Hecho cuando:**
  - [ ] `reverse` da el físico `ledCount − 1 − i`; `offset` N da `(i + N) mod ledCount`; `mirror` copia los primeros ⌊n/2⌋ píxeles sobre los últimos en orden inverso y, si n es impar, el central queda como lo pinta el efecto.
  - [ ] Toda combinación de `reverse`, `mirror` y `offset` (0 ≤ N < `ledCount`) en tiras de 1, 2, 3 y 8 píxeles coincide con una tabla de referencia.
  - [ ] Es la misma función para efectos y streaming y no usa memoria dinámica.
- **Pruebas:** tdd
- **Verificación:** unitaria · `pio test -e native` pasa (rojo y verde en `tools/tdd.py`); compilación · `pio run -e esp32dev` (DT-15).
- **Riesgo y autorización:** ninguno.
- **Notas:** RN-12 y SP-18. Esta fase es cortable (DT-1).
- **Ejecución:** —

### T-69 · Admitir las opciones por salida en la configuración

- **Requisitos:** RF-26
- **Objetivo:** `gpio.outputs[i]` admite `reverse`, `offset`, `brightness` y `mirror` por la API y los perfiles, con valores neutros si faltan.
- **Archivos:** modificar `firmware/src/core/Config.h`, `firmware/src/core/Config.cpp`, `firmware/src/api/ApiService.cpp`, `firmware/src/services/ProfileService.cpp`, `tools/test-api.py` · no tocar el driver
- **Hecho cuando:**
  - [ ] Las cuatro claves se leen y escriben por la API y los perfiles y se persisten.
  - [ ] Un perfil guardado antes del cambio, sin las cuatro claves, se aplica con `reverse` false, `offset` 0, `brightness` 255 y `mirror` false.
  - [ ] Un valor fuera de rango (`offset` fuera de 0..`ledCount` − 1, `brightness` fuera de 0..255, un no booleano) responde HTTP 400 `invalid_<opción>_output_<i>` y los cuatro códigos figuran en el OpenAPI.
- **Pruebas:** manual: PF-110, PF-111, PF-112, PF-113 · paso escrito en «Verificación» (ESP32 DevKit)
- **Verificación:** placa · `PATCH /gpio` con cada opción válida y no válida y aplicar un perfil antiguo (UAT-26); casos en `tools/test-api.py`.
- **Riesgo y autorización:** añade campos a la configuración y a los perfiles (compatibles hacia atrás); sube firmware y habla con la placa (los pregunta el arnés).
- **Notas:** RN-12 y RN-13. Claves y neutros fijados (SP-12).
- **Ejecución:** —

### T-70 · Aplicar la geometría de G6 al enviar

- **Requisitos:** RF-22, RF-23, RF-25
- **Objetivo:** `show()` aplica espejo, invertir y desplazar a cada salida antes de la tabla, igual para efectos y streaming.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.h`, `firmware/src/drivers/LedDriver.cpp` · no tocar los backends ni los efectos
- **Hecho cuando:**
  - [ ] `show()` usa la correspondencia de T-68 en el orden espejo, invertir y desplazar antes de la tabla de salida (RN-3).
  - [ ] Con `reverse`, el efecto recorre la tira al revés; con `offset` 10 el inicio se desplaza 10 píxeles con vuelta; con `mirror` las mitades son simétricas.
  - [ ] No afecta a las salidas digitales y un frame de streaming recibe la misma geometría.
- **Pruebas:** manual: PF-105, PF-106, PF-108, PF-109 · paso escrito en «Verificación» (ESP32 DevKit, con el volcado; la correspondencia está probada en T-68)
- **Verificación:** placa · Gradient Meteor con cada opción y volcado (UAT-22, UAT-23 y UAT-25).
- **Riesgo y autorización:** sube firmware (lo pregunta el arnés).
- **Notas:** RN-3 y RN-12; DA-9 (4).
- **Ejecución:** —

### T-71 · Aplicar el brillo propio de cada salida

- **Requisitos:** RF-24
- **Objetivo:** el brillo propio K de cada salida alimenta la tabla de salida en lugar del 255 fijo.
- **Archivos:** modificar `firmware/src/drivers/LedDriver.cpp` · no tocar los backends
- **Hecho cuando:**
  - [ ] La tabla de cada salida usa K = `brightness` de la salida (255 neutro, 0 apaga la salida), también para salidas digitales y para el streaming.
  - [ ] Con `brightness` = 128 en una salida y dos salidas con el mismo efecto, la salida 2 sale al valor de RN-3.
- **Pruebas:** manual: PF-107 · paso escrito en «Verificación» (ESP32 DevKit; la fórmula con K está probada en T-50)
- **Verificación:** placa · dos salidas con el mismo efecto y `brightness` 128 en una, volcado de ambas (UAT-24).
- **Riesgo y autorización:** sube firmware (lo pregunta el arnés).
- **Notas:** RN-3 y RN-12 («no afectan a salidas digitales salvo `brightness`»). RF-10 dejó K = 255 fijo para poder cortar G6 sin tocar lo anterior.
- **Ejecución:** —

### T-72 · Preparar la liberación de G6

- **Requisitos:** RF-26, RNF-6
- **Objetivo:** versión, CHANGELOG y documentación de G6 están al día y sincronizados, y el rendimiento sigue dentro de RNF-1.
- **Archivos:** modificar `CHANGELOG.md`, `README.md`, `docs/wiki/Configuration-Schema.md`, `docs/wiki/API-v1.md`, `docs/wiki/GPIO-Profiles.md`, y los sitios de `.agentes/version.json` mediante `tools/version.py` · no tocar `.agentes/**`
- **Hecho cuando:**
  - [ ] `python.exe tools/version.py --write` (autorizado por el usuario) y `--check` sin errores.
  - [ ] La documentación describe las cuatro opciones, sus rangos, sus neutros y el orden de aplicación de RN-3 y RN-12.
  - [ ] Con las escenas del baseline y una salida con las cuatro opciones activas, RNF-1 sigue cumpliéndose.
  - [ ] El CHANGELOG de la versión dice que C3 y S3 no están probados en placa ni compilados (DT-15).
  - [ ] `pio run -e esp32dev` termina con 0 errores (DT-15).
- **Pruebas:** no aplica: documentación y versión
- **Verificación:** compilación · `pio run -e esp32dev` (DT-15); placa · una escena del baseline con las opciones activas; `python.exe tools/version.py --check`.
- **Riesgo y autorización:** `version.py --write` siempre pregunta; sube firmware; la etiqueta git la crea el usuario.
- **Notas:** DT-1.
- **Ejecución:** —

## Bitácora

### 2026-12-05 · F1 · T-21 cerrada con RNF-1 incumplido

- Decisión del usuario: se acepta como punto de partida (ver `doc/decisiones-arquitectura.md`); T-43 sigue exigiendo RNF-1 y las optimizaciones de render están en F3. Versión de la entrega 1: `1.0.0-beta2`.

### 2026-12-05 · F1 · Nota sobre el informe de PF-09

- PF-09 figura como «falla» en su informe: las comprobaciones automáticas pasaron y el usuario vio el color naranja, pero respondió «no» a la pregunta manual porque después parpadeó una secuencia de efectos guardada (Lava flow). El usuario quitó la secuencia.

### 2026-12-01 · Cierre de F0 · Preparar: documentación, baseline, entorno native, lógica de píxel y matriz de la CI

- **Disponible:** `pio test -e native` con la librería `dux_logic` (operaciones de píxel caracterizadas), referencia de rendimiento en ESP32 DevKit, `docs/` unificado y CI solo con `esp32dev`.
- **Pruebas:** `doc/pruebas/2026-11-29-efectos-y-gpio/informe-2026-12-01-112602.md` · apto · 6 casos (0 de regresión: es la primera fase). DEF-1 cerrado. El usuario comprobó en placa que arranque y efectos van igual que antes.
- **Documentación:** CHANGELOG [Unreleased] · README y wiki · memoria de decisiones (implementación de F0 con el acta de verificación; DA-12) · grafo actualizado · manual: sin cambios (no existe aún, primera versión en F1).
- **Decisiones y avisos:** se compila solo `esp32dev`; `native` y Unity sin versión fijada (hoy 1.2.1 y 2.6.1); las fichas «placa:» pasan a «manual:»; informe del Probador por tarea con solo sus casos; T-12 hecha sin ese informe (excepción aceptada); se cierra con 5 citas a documentos borrados en `doc/funcional/` y `doc/tecnica/`, pendientes para el cierre de F1 (falta permiso al Documentador). Pendiente del usuario: un único commit de F0 con los archivos sin seguimiento y versión subida, y comprobar el job `build` en GitHub tras el push. `pio` del PATH roto.
- **Siguiente:** F1, primera tarea T-75.

### 2026-11-29 · T-12 comprobada en placa por el usuario

- **Dicho por el usuario:** «comprobado funciona», tras la prueba del efecto Fijo en el ESP32 DevKit y el aviso sobre el fallo de compilación por dos PlatformIO (6.1.19 y 6.2.0) compartiendo `.pio`. T-12 sigue `en curso` hasta cerrarla.
- **Siguiente:** ejecutar T-12 y después T-74, T-07, T-01, T-02 y T-04.

### 2026-11-29 · Express sin entregas: T-12 en curso bloquea el resto

- **Hecho:** nada implementado. T-01, T-02, T-04, T-07 y T-74 (elegidas en express) quedan `bloqueada`.
- **Bloqueo:** T-12, no elegida, está `en curso` con cambios sin commit en los drivers, y el gestor solo admite una tarea en curso. [DECISION-EXPRESS] no se cambia su estado.
- **Siguiente:** el usuario decide qué pasa con T-12 (terminar su verificación en placa o dejarla bloqueada) y después se desbloquean las cinco; T-74 antes que T-07.

### 2026-11-29 · Compilación solo de esp32dev y matriz de la CI

- **Decisión del usuario:** se compila solo `esp32dev` mientras los demás entornos sigan comentados (acepta RI-25; un entorno reactivado vuelve a exigirse); la matriz de la CI queda en `[esp32dev]` y los releases dejan de publicar los binarios de C3 y S3 (PQ-6).
- **Hecho:** análisis, arquitectura, plan de pruebas y tareas ajustados; T-74 nueva; T-07 pasa a «pendiente» (g++ ya está en el PATH). `check_tareas.py`: 0 errores.
- **Siguiente:** el usuario elige tareas en express; T-74 antes que T-07.

### 2026-11-29 · T-06 cerrada por el usuario

- **Decisión del usuario:** acepta la referencia de 256 LEDs; T-06 pasa a «hecha», ya fuera del modo express.
- **Siguiente:** decidir qué tareas se desbloquean; T-07 y T-12 dependen solo de T-06.

### 2026-11-29 · T-06 medida y bloqueo del cierre

- **Hecho:** el usuario midió las cinco escenas en el ESP32 DevKit; la referencia está en `docs/baseline/BASELINE_v1.0.0-beta1_2026-11-29.md` y `polar_ice` y `trig_ribbon` en `docs/baseline/test-scenes.json`. Sin cambios en `firmware/**`.
- **Decisión del usuario:** la referencia se guarda solo con 256 LEDs (GPIO 16).
- **Resultado:** RNF-1 no se cumple en lava_flow, polar_ice, trig_ribbon ni audio_neon_eq (31 a 38 fps); los 128 fps de triple_chase no son comparables. RNF-4 se cumple.
- **Bloqueo:** T-06 queda «por verificar». El modo express rechazó el paso a «hecha» («desde la tarea anterior no ha intervenido programador»); no se forzó.
- **Hallazgos pendientes de decidir:** `renderTask` no descarta el atraso de `vTaskDelayUntil`; reinicio por vigilante de la tarea de control (15:49:30, causa sin confirmar) y espera de hora de hasta 10 s con vigilante de 5 s; `check_cabecera.py --git` falla en `pruebas/funcionales/efectos-y-gpio/run.py`.
- **Siguiente:** cerrar T-06 (decide el usuario cómo) y decidir si se desbloquean las tareas que dependen de ella (T-07, T-12).

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-29 | Ronda 1 del Cuestionador (13 objeciones: 1 bloqueante, 9 importantes, 3 menores). #1 DT-3 provisional y PA-3 (decide el usuario). #2 tdd en T-25 (degradación), T-39 (registro) y T-50 (decisión de envío). #3 criterio de `flushToDriver` en T-48. #4 T-60 con Lava Flow, Polar Ice y `reactiveGain()`; R2 reducida a `sinf` (T-62, T-63). #5 T-46 con el reloj de seis efectos de audio. #6 PA-4 (bloquea T-27). #7 riesgo escrito en DT-1. #8 dependencias corregidas y PA-5 (`version.json`, bloquea T-22). #9 T-32 descartada, unida a T-33; T-30 sin capacidad del buffer. #10 DT-13. #11 y #12 fichas T-15, T-20, T-50 y verificación de F1. #13 recuperación en T-36. Ronda 2 (réplica) no ejecutada: pendiente. Estado: cuestionado. | Acta de la ronda 1 recogida en la entrega. |
| 2026-11-29 | Respuestas del usuario: PA-2 descartar el frame de otro tamaño (manda RF-1; DA-5 por ajustar, T-18 y T-65 lo recogen); PA-3 práctica «Pruebas: placa» aplicada a ~38 tareas en lugar de «no aplica» (DT-3 reescrita); PA-4 `pin_conflict_…` sustituye a `duplicate_pin_outputs_…` (T-27); T-27 y T-65 pasan a `pendiente`. PA-1 y PA-5 (`.agentes/`) los edita el usuario: siguen bloqueando T-07 y T-22. G6 en F4 y RF-35 al inicio de F3 se mantienen. El usuario revisa antes de aprobar: sigue `cuestionado`. | Incorporar las respuestas del Orquestador. |
| 2026-11-29 | Ampliación del análisis (opción A, sin FFT): RF-37 y RF-38 pasan a «Requisitos» y «Alcance» (38 RF); tarea nueva T-73 (F3, documentación, interfaz y descripción OpenAPI de `fftSize`, con UAT-38 y UAT-39); T-67 depende de T-73 y anota en el CHANGELOG el `fftSize` reservado; DT-14; F3 cita UAT-38 y 39. Notas desfasadas de DA-5 corregidas en PA-2 y T-18 (DA-5 (d) ya ajustado en la arquitectura). Las fichas con «Pruebas: placa» no se tocan: el usuario declara la práctica y actualiza `tools/check_tareas.py`. | Encargo del Orquestador. |
| 2026-11-29 | Cierre del documento con tres decisiones del usuario: PQ-3 (T-19 y T-20 se quedan), PQ-4 (UAT-1 con DDP y reconfiguración es limitación conocida, no bloqueante; el Analista ya ajustó RF-1 y UAT-1) y DT-1 (acepta el riesgo de F2 y F3 con un solo cierre cada una). Según el Ingeniero de diseño, DA-5 (d) se mantiene sin mutex: el criterio del descarte del frame de otro tamaño y el comentario de aviso de RG-3 en `renderExternalFrame` pasan a T-19, T-65 lo revisa sin la condición del mutex. Corrige la fila anterior, que daba (d) por no implementado. PA-1, PA-3 y PA-5 cerradas (el usuario ya hizo los cambios en `.agentes/` y `tools/`); T-07 y T-22 pasan de `bloqueada` a `pendiente`. Estado: cuestionado. | Encargo del Orquestador. |
| 2026-11-29 | Decisión del usuario: la carrera del driver en el streaming no se corrige, solo se documenta. T-18 `descartada` (DA-5 (a) y su dependiente (d), el descarte del frame de otro tamaño, que necesita el mutex). Se conservan T-19 (DA-5 (b), buffers del streaming) y T-20 (DA-5 (c), `syncConfig_`): cierran otras dos carreras y no dependen del mutex; T-19 pasa a depender de T-06. T-22 documenta la limitación (CHANGELOG y Architecture.md); T-65 pasa a listar qué queda protegido y a medir los 30 s de DDP sin bloquear; RF-1, DT-4, DT-12, PA-2, Resumen, Alcance y F1 ajustados. | Orden del Orquestador. |
| 2026-11-29 | Ronda 2 del Cuestionador (12 de 13 resueltas, #7 con riesgo aceptado; 5 nuevas). #14 (criterio del descarte en T-18) queda sin objeto al descartarse T-18. #15 T-40 y T-27 dependen de T-25 (una sola regla de choque). #16 Grep de T-73 sobre prosa y ruta real `/api/v1/config/microphone` en T-73 y T-38. #17 T-48 conserva `flushToDriver`. #18 T-62, T-63, T-39, T-32, T-44 y DT-13 alineados. Ronda 3 no necesaria salvo que se rechace algo. | Acta de la ronda 2 en la entrega. |
| 2026-11-29 | Refaseo por RNF-6 nuevo (solo `esp32dev` mientras los demás entornos sigan comentados; reactivado, vuelve a exigirse; RI-25 aceptado), DA-12 y PQ-6. RNF-6, alcance, DT-3, F0 y las verificaciones y criterios que pedían cinco o nueve entornos pasan a DT-15 (nueva); T-27, T-28, T-33, T-38 y T-42 comprueban C3 y S3 por revisión de código o `native`; T-12 y T-51 precisan lo que no se compila de FastLED; el CHANGELOG de T-22, T-44, T-67 y T-72 dice «ni compilados» y T-22 que los releases publican solo `esp32dev`. Tarea nueva T-74 (matriz de la CI, F0, DT-16), de la que pasan a depender T-05 (que además actualiza los jobs y assets del checklist) y T-22. T-07 pasa de `bloqueada` a `pendiente` (`g++` en el PATH). No cambia el estado de ninguna otra tarea ni `platformio.ini`. | Decisiones del usuario del 2026-11-29 (RNF-6, RI-25, PQ-6) y encargo del Orquestador. |
| 2026-11-29 | Ronda 1 del Cuestionador sobre el refaseo (5 importantes, 2 menores). #1 T-07 depende de T-74 y DT-16 prohíbe el commit de `platformio.ini` sin T-74. #2 diff de T-07 acotado a `env:esp32dev`. #3 matriz definida en DT-16 y F0. #4 revisión de código de FastLED en T-12, T-14 y T-51. #5 T-22 usa `--set` y DT-15 lo anota. #6 `build` en verde antes de etiquetar (T-05, T-22). #7 no incorporada: el desfase de T-05 con `version.json` y el `git add` es anterior a este cambio; se eleva al Orquestador. | Acta de la ronda 1. |
| 2026-11-29 | Ronda 2 del Cuestionador sobre el refaseo: #1 a #6 resueltas; #7 aplazada con condición, anotada en las notas de T-05 (antes de desbloquearla) y en T-22 (archivos del commit de liberación). Sin objeciones nuevas bloqueantes ni importantes. Pendientes: caso PF de la matriz antes de cerrar F0 (Probador). | Acta de la ronda 2. |
| 2026-11-30 | Objeción #7 aplicada, solo en T-05: concuerda con `.agentes/version.json` (tres sitios declarados; `README.md` no, se revisa a mano) y el `git add` del checklist incluye esos archivos y `CHANGELOG.md`; el criterio de proponer `version.json` se sustituye por el contraste con el que ya existe (PA-5). T-05 pasa de `bloqueada` a `pendiente`. No cambian decisiones técnicas, alcance ni otras tareas. Réplica del Cuestionador: #7 resuelta en la ficha, falta comprobarla en el checklist al cerrar T-05; quedan abiertas dos menores, fuera de este encargo: #8 (PA-5 y T-22 aún dicen que T-05 propone la lista de sitios) y #9 (la ficha usa `python.exe`, como el resto del documento, y `CLAUDE.md` declara `py -3`). | Encargo del Orquestador; el usuario pide continuar F0 (2026-11-30). |
| 2026-12-01 | Decisión del usuario: cambiar las fichas en vez de restaurar el soporte «placa:». Las 38 fichas con «Pruebas: placa:» pasan a «Pruebas: manual:» con sus casos PF (o «sin caso PF» donde no lo hay), conservando el texto de cada procedimiento; T-12, `hecha`, solo cambia ese campo. DT-3 y PA-3 ajustadas. Del acta de cierre de F0: #5 entra en T-11 (constantes de los límites en `PixelOps.h`, se añade `EffectEngine.h` y un criterio) y #6 es la tarea nueva T-75 (F1, nombre del zip en pull request). No cambia el estado de ninguna tarea. | Encargo del Orquestador; acta de cierre de F0 del 2026-12-01 (#1, #5 y #6). |
| 2026-12-01 | Ronda 1 del Cuestionador sobre este refaseo (2 bloqueantes, 1 importante). #1: DT-3 define cómo se obtiene el informe de una tarea (`--caso`, sin `--nivel fase`). #2: dependencias nuevas T-15 de T-13, T-34 de T-28 y T-42 de T-27; T-56 y T-57 dejan de citar PF-89; T-63 acota PF-85 y lo anota; PA-6 abierta (tipos no numéricos); DT-3 lista los casos que el Probador debe corregir. #3: DT-3 impide empezar una tarea sin caso o con un caso imposible. La excepción de T-12 la acepta el usuario. | Acta de la ronda 1. |
| 2026-12-01 | Ronda 2 del Cuestionador: #1 a #3 resueltas, con aplazados con condición (casos de DT-3 antes de cada tarea, PA-6, criterio 4 y «Verificación» de T-63, T-12). #4 nueva, incorporada: PA-6 y DT-3 incluyen los pines de micrófono y sensor fuera de −1..127 (PF-53 y PF-58). | Acta de la ronda 2. |
| 2026-12-02 | Refaseo de T-13 y T-14 por el bloqueo de T-13: `ApiService` no tiene acceso a `LedDriver`. Decisión de cableado (opción a del programador): `LedDriver &` en el constructor de `ApiService`, sin globales. T-13 añade `ApiService.h` y `main.cpp` a «Archivos» y anota el cableado; T-14 añade `main.cpp` y depende también de T-13 (una sola tarea hace la inyección). T-13 pasa de `bloqueada` a `pendiente`. T-14 conserva su bloqueo previo («escala semanal»), ajeno a este cambio. No cambia el alcance ni ninguna DA. | Bloqueo de T-13 (programador-arduino); encargo del Orquestador. |
| 2026-12-05 | Decisión del usuario: T-21 se cierra con RNF-1 incumplido (`frameTimeAvgUs` en smooth, aggressive, polar_ice y trig_ribbon; `frameTimeMaxUs` en smooth, polar_ice y trig_ribbon) como punto de partida, a revisar en la entrega 2. Criterio 2 de T-21 reescrito sin ocultar el incumplimiento y nota de seguimiento en T-43. No cambian RNF-1, los criterios de T-43, las decisiones técnicas ni ningún estado. | Encargo del Orquestador. |
| 2026-11-28 | Primera versión (borrador): 5 fases, 72 tareas, a partir del análisis y la arquitectura aprobados y del encargo del Orquestador. | Fasear el análisis de efectos y GPIO. |
