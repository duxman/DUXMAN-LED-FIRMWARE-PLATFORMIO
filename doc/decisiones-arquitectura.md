# Decisiones de arquitectura

Memoria de decisiones del repositorio (ruta por defecto de `CLAUDE.md`). Las entradas se añaden en orden de fecha; no se reescriben las anteriores. Si una decisión sustituye a otra, la nueva lo dice.

Formato de cada entrada: decisión, motivo, impacto, alternativa descartada, documentación afectada, riesgos y seguimiento.

> **Reposición (2026-11-29):** las entradas del comité de efectos y GPIO, de la arquitectura (DA-1 a DA-12), de PQ-1, de PQ-2 y de DA-5 (d) se perdieron al sobrescribirse este archivo y se repusieron el 2026-11-29, con su fecha original, desde `doc/arquitectura/2026-11-28-efectos-y-gpio.md`, `doc/comite/2026-11-28-efectos-y-gpio/acta.md`, `doc/analisis/2026-11-28-efectos-y-gpio.md`, `doc/tareas/2026-11-28-efectos-y-gpio.md` (PA-2) y las actas `.agentes/registro/actas/2026-11-28-222720-cuestionador-tecnico.md` y `2026-11-28-223406-cuestionador-tecnico.md`; las tres entradas que quedaban (contraseña Wi-Fi, streaming sin mutex y FFT) se conservan sin cambios.

---

## 2026-11-28 · GET /config/network devuelve la contraseña Wi-Fi en claro

- **Decisión:** la contraseña Wi-Fi se devuelve en claro en `GET /api/v1/config/network` y en la orden Serial equivalente. Es correcto por diseño.
- **Motivo:** lo confirma el usuario como comportamiento buscado (decisión del usuario, no del agente).
- **Impacto:** cualquier cliente que llegue a la API en la red de la placa puede leer la contraseña. La API no tiene autenticación (ver `doc/tecnica/diseno-duxman-led.md`, sección Seguridad).
- **Alternativa descartada:** no se registró ninguna alternativa en el encargo. Queda asumida por decisión expresa del usuario, no por análisis.
- **Documentación afectada:** `doc/funcional/funcional-duxman-led.md` (sección Quién puede hacer qué), `doc/tecnica/diseno-duxman-led.md` (Seguridad).
- **Riesgos y seguimiento:** riesgo aceptado. Cambiarlo es una decisión nueva del usuario. Sin acta de cuestionamiento: es decisión del usuario.

---

## 2026-11-28 · Escritura del streaming sin el mutex de la reconfiguración (riesgo aceptado)

- **Decisión:** `SyncService::renderExternalFrame` escribe en el driver LED sin tomar el mutex de CoreState, aunque `applyActiveConfig` reconfigura el driver con ese mutex. No se cambia el código.
- **Motivo:** el usuario decide que no hace falta, porque en el uso real no coinciden un cambio de GPIO o de perfil con el streaming activo.
- **Impacto:** si se cambia el GPIO o aplica un perfil durante el streaming, el resultado puede ser incorrecto. Es el hallazgo Z-11 de `doc/tecnica/diseno-duxman-led.md`.
- **Alternativa descartada:** tomar el mutex también en el streaming. Descartada por el usuario (no hace falta en su uso).
- **Documentación afectada:** `doc/tecnica/diseno-duxman-led.md` (Puntos delicados), `doc/funcional/funcional-duxman-led.md` (Limitaciones).
- **Riesgos y seguimiento:** riesgo aceptado, sin cambio de código. Se revisa si cambia el uso real.

---

## 2026-11-28 · Efectos y GPIO: opción C del comité, tres entregas (sustituye a la entrega única de RS-9)

- **Decisión:** el usuario elige la opción C del comité («Tramos con valor propio y salvaguardas»). RS-9 se reabre: tres entregas, cada una con su UAT, su versión SemVer, su CHANGELOG y su etiqueta, y la siguiente no empieza sin la anterior aceptada: (1) correcciones visibles; (2) validación de ESP32; (3) render interno y, al final, G6, que se puede cortar (optimista:P-5). Con ella el usuario decide además: gamma 2,2 tal cual, sin suelo de 1 ni LUT de 16 bits (se descartan negocio:P-3, negativista:P-5 y tecnologo:P-4); no hace falta recuperar `gpio` sin reflashear (se descarta operador:P-2, aunque C la incluía); el pin 5 por defecto de `esp32dev` se mantiene y la validación avisa del choque con el micrófono Gledopto (se descarta negativista:P-7); uso propio en campo, sin usuarios externos de C3, S3, DDP ni E1.31 (se descarta negativista:P-9, `streamingGamma`).
- **Motivo:** decisión del usuario sobre el acta del comité (`doc/comite/2026-11-28-efectos-y-gpio/acta.md`, sección 11). Las seis voces votaron «a favor con condiciones» y romper la entrega única era acuerdo de todas. Defienden C negocio, negativista y operador (operador:P-3 es esta partición), y conservador en lo de partir (conservador:P-1).
- **Impacto:** el análisis `doc/analisis/2026-11-28-efectos-y-gpio.md` se reabre y reparte RF, UAT y riesgos por entrega, y añade las salvaguardas del comité (RF-31 a RF-36, RNF-8, RN-11 ampliada, SP-17 a SP-21). La arquitectura se organiza en las tres entregas (AC-7, RS-8) y el documento de tareas, en sus fases.
- **Alternativa descartada:** opción A, entregable único reforzado (tecnólogo y optimista): un fallo en la ruta del píxel bloquea toda la entrega sin punto de retorno intermedio. Opción B, mínima (conservador): la parte B (estelas, gamma, ahorro de CPU, G6) podría no hacerse nunca.
- **Sustituye a:** la entrega única con una sola UAT de RS-9 en el análisis aprobado el 2026-11-28.
- **Riesgos aceptados por escrito por el usuario:** C3 y S3 sin prueba en placa (negativista:R-1, conservador:R-2, optimista:R-1, tecnologo:R-1, negocio:R-1); la gamma 2,2 cambia el aspecto de los perfiles guardados (conservador:R-1); el presupuesto de LEDs medido una vez (negativista:R-2); placa remota sin Serie con `gpio` por defecto (operador:R-1); corrupción por ruido hasta el siguiente refresco (operador:R-2); criterio visual dependiente del ojo del usuario (negocio:R-2).
- **Documentación afectada:** `doc/analisis/2026-11-28-efectos-y-gpio.md` (alcance y RS-9), `doc/arquitectura/2026-11-28-efectos-y-gpio.md`, `doc/tareas/2026-11-28-efectos-y-gpio.md`.
- **Riesgos y seguimiento:** más ciclos de UAT y de calendario (operador:P-3); la entrega 3 sigue cambiando la ruta del píxel de los 22 efectos (conservador:H-1), mitigado con caracterizaciones previas, el volcado y el golden de RF-36. Cuestionamiento: el análisis reabierto pasó por el Cuestionador (`.agentes/registro/actas/2026-11-28-214651-cuestionador-tecnico.md`, «se sostiene con condiciones») antes de su reaprobación; las verificaciones que el comité dejó a la arquitectura (tecnologo:H-1, tecnologo:H-7, conservador:H-5) se resolvieron en RI-22 y RI-21 de la arquitectura.

---

## 2026-11-28 · DA-1 · Arquitectura de efectos y GPIO: cambios dentro de los componentes existentes (ALT-2)

- **Decisión:** se mantiene la arquitectura vigente (dos tareas, mutex de CoreState como mutex del driver, formato de la API, patrón candidato → parche → `validate()`) y se cambia solo dentro de los componentes existentes, más una librería de lógica pura (ALT-2).
- **Motivo:** AC-3 (simplicidad), AC-4 (compatibilidad) y AC-7 (reversibilidad por entrega). `LedDriver` ya es el único punto por el que pasan efectos y streaming.
- **Impacto:** cada entrega se fasea por componente (C-1 a C-19) y se deshace por su etiqueta; `LedDriver` concentra el camino del píxel.
- **Alternativa descartada:** ALT-3, subsistema de render nuevo (`FrameBuffer`, `OutputStage`, `RenderPipeline`): tres clases sin segundo consumidor y migración de los 22 efectos de una vez, no entregable por partes (AC-3, AC-7). ALT-1, corregir cada propuesta en su archivo: no cumple RF-1, RF-10, RF-13 ni RF-14 (AC-1, AC-2).
- **Documentación afectada:** `doc/arquitectura/2026-11-28-efectos-y-gpio.md` (aprobada por el usuario el 2026-11-28).
- **Riesgos y seguimiento:** `LedDriver` crece (buffer, tablas, detector, picos). Reversibilidad: fácil. Acta: intento de refutación ALT-3 frente a ALT-2, resiste (acta común al final de las DA).

---

## 2026-11-28 · DA-2 · Lógica sin hardware en la librería local `firmware/lib/dux_logic/`

- **Decisión:** la lógica sin hardware (operaciones de píxel C-1, matemática de salida C-2, reglas de pines C-3) vive en `firmware/lib/dux_logic/` (`lib_dir = firmware/lib`), sin Arduino ni FreeRTOS (solo `<stdint.h>`, `<stddef.h>`, `<string.h>`, `<math.h>`), y la compilan las placas y `native`. Primero se extrae el comportamiento actual sin cambiarlo (caracterización) y después se corrige.
- **Motivo:** AC-6 (testabilidad), AC-3, AC-1. RI-21 confirmó que ni `EffectCanvas1D` ni `EffectEngine` compilan en `native` tal como están.
- **Impacto:** RF-30 corre sin placa desde la entrega 1. Los efectos completos, Stellar Twinkle a B = 50 y el golden de RF-36 se comprueban en el DevKit con el volcado.
- **Alternativa descartada:** ALT-4, imitaciones de `Arduino.h`, `String` y FreeRTOS en `native` (mantener un segundo Arduino que diverge del real; probaría el doble, no el firmware). `test_build_src = yes` con filtro de fuentes (PlatformIO lo marca «NOT RECOMMENDED» y recomienda `lib_dir`).
- **Documentación afectada:** arquitectura (DA-2, C-1, C-2, C-3, C-18).
- **Riesgos y seguimiento:** RG-5 (compila en el host y no en la placa), mitigado por DA-12. Reversibilidad: fácil. Acta: refutación sobre `lib_dir` (no hay `lib` hoy), resiste.

---

## 2026-11-28 · DA-3 · `frameColors_` guarda el color sin límite desde la entrega 1

- **Decisión:** `LedDriver::setPixelColor` y `setOutputColor` guardan en `frameColors_` el color sin límite de potencia; `outputLevels_` sigue con el límite (lo usa el backend digital) y los backends siguen limitando al escribir el bus. Las transiciones mezclan frames sin limitar y el límite se aplica una vez, al escribir la mezcla.
- **Motivo:** AC-1 y AC-3. RI-19 confirmó que el backend digital no lee `frameColors_`.
- **Impacto:** RF-7 (sin doble límite en transiciones) se cumple en la entrega 1, sin esperar al buffer lógico de la entrega 3. `EffectEngine::getPixel` devuelve el color sin límite (sin usos hoy).
- **Alternativa descartada:** copia aparte sin limitar en `EffectManager` (4 B por LED más).
- **Documentación afectada:** arquitectura (DA-3, C-6, C-11).
- **Riesgos y seguimiento:** reversibilidad fácil. Acta: refutación sobre lectores de `frameColors_` que necesiten el color limitado, resiste.

---

## 2026-11-28 · DA-4 · Un solo `show()` por ciclo de render, con `showCount` por salida

- **Decisión:** `EffectManager` llama a un único `show()` al final del frame (después de la transición) y los efectos dejan de llamarlo. `LedDriver::show()` deja de ser virtual: recorre las salidas activas, llama a la virtual `bool showOutput(i)` y suma `showCount[i]` solo si devuelve `true`. El streaming hace su propio `show()` (otro camino del mismo ciclo, nunca los dos).
- **Motivo:** AC-1, AC-8 (observabilidad), AC-3.
- **Impacto:** los 22 efectos pierden su `show()` final en la entrega 1 (una línea cada uno); el contador por salida y R4 (entrega 3) usan el mismo `showOutput`.
- **Alternativa descartada:** `show()` diferido con bandera de «frame abierto» (comportamiento implícito); contar en cada backend (tres contadores).
- **Documentación afectada:** arquitectura (DA-4, C-6, C-7, C-10, C-11).
- **Riesgos y seguimiento:** RG-7 (un efecto deja de verse), mitigado: todos terminan hoy en `show()` en todos sus caminos; UAT-8 y baseline. Reversibilidad: fácil. Acta: objeción #8 (contar solo envíos reales), adoptada.

---

## 2026-11-28 · DA-5 · Cierre de las tres carreras del streaming (RI-22)

- **Decisión:** (a) `renderExternalFrame` escribe en el driver con el mutex de CoreState tomado, con el orden fijo CoreState → `frameMutex_`; (b) `ensureFrameBuffers` toma `frameMutex_` con espera acotada para liberar y reservar `frontBuffer_` y `stagingBuffer_` y, si no lo obtiene, no toca nada y reintenta en el siguiente `tick`; (c) `SyncService::tick` (en `dux-control`) publica cada 10 ms un `std::atomic<bool>` con lo que hoy devuelve `shouldRenderExternal()`, y el render solo lee ese booleano: ninguna función llamada desde el render lee `syncConfig_`. El punto (d) se añadió el 2026-11-29 (entrada propia más abajo).
- **Motivo:** AC-2, AC-1, AC-3. Las tres carreras pueden escribir en memoria liberada, en un bus destruido o leer un `String` mientras se realoja.
- **Impacto:** cambiar de modo `sync` tarda hasta 10 ms más en notarse en el render; la API espera como mucho un frame de streaming, igual que con los efectos. Con (a), el streaming lee la configuración `gpio` vigente.
- **Alternativa descartada:** mutex propio del driver más contador de generación (tecnologo:P-1): un segundo cerrojo con el mismo efecto y un orden más que vigilar. Para (c), tomar el mutex de CoreState en los cuatro puntos que parchean `sync` (más puntos que vigilar).
- **Documentación afectada:** arquitectura (DA-5, C-12, «Errores, concurrencia y seguridad»).
- **Riesgos y seguimiento:** RG-3 (el mutex en streaming alarga esperas o sube `frameTimeMaxUs`; se mide en la UAT de la entrega 3 y, si no cumple RNF-1, se revisa con la alternativa); RG-10 (pedir el mutex de CoreState con `frameMutex_` tomado; regla escrita en `SyncService`). Entrega: ver PQ-1. Reversibilidad: fácil. Acta: objeción #1 (tercera carrera, punto c), adoptada.

---

## 2026-11-28 · DA-6 · Validación de pines: tabla por placa, reglas por sección y validador común (C-5)

- **Decisión:** la tabla de pines de cada placa es un dato `constexpr` en C-3 (ESP32 con RN-9; C3 y S3 con la regla de hoy) y la lógica es común. Las reglas de una sección van en su modelo: las que el parseo destruiría (más de 4 salidas, valor fuera del rango del tipo) se detectan en el parseo, solo con `CONFIG_IDF_TARGET_ESP32` (en C3 y S3, como hoy); las demás, en `validate()`. Los choques entre secciones (RN-10) y el presupuesto (RN-11) los comprueba C-5 en cada punto de confirmación, siempre sobre candidatos y antes de asignar (copia → parche → C-5 → asignar). En el arranque, C-5 se llama una sola vez en `setup()`, después de `storageService.begin()` y `applyStartupProfile()` y antes de `ledDriver.configure()`. Los avisos se calculan sobre la configuración resultante.
- **Motivo:** AC-1, AC-4, AC-3.
- **Impacto:** añadir una placa es añadir su tabla. Un pin de arranque avisa en cada respuesta mientras siga configurado. Lista de puntos de confirmación en «Interfaces y contratos» de la arquitectura.
- **Alternativa descartada:** un servicio único por el que pasen todas las mutaciones (refactor de seis rutas de `ApiService`, perfiles y arranque); meter C-5 en `ProfileService::applyActiveConfig` (corre con la configuración ya asignada y `PATCH /config/microphone` no pasa por ella).
- **Documentación afectada:** arquitectura (DA-6, C-3, C-4, C-5, C-17, «Interfaces y contratos»).
- **Riesgos y seguimiento:** RG-1 (olvidar un punto de confirmación), mitigado con una prueba de API por punto y un `Grep` de las asignaciones de `gpioConfig_` y `microphoneConfig_` al cerrar la entrega 2. Reversibilidad: fácil. Acta: objeciones #2 (reglas en el parseo) y #3 (arranque en `setup()` y patrón de copia), adoptadas.

---

## 2026-11-28 · DA-7 · Presupuesto de LEDs: tope fijo T por placa, medido con el caso más caro

- **Decisión:** tope fijo T en LEDs por placa, constante en la tabla de C-3, medido en el DevKit con todas las salidas RGBW, los LEDs repartidos en 4 salidas, tras una transición y con el efecto de menor `heapMinFreeBytes`; esa condición se escribe junto a T. El pico por salida pasa de `LedDriverNeoPixelBus::peakLedCounts_` a la base `LedDriver`; total = Σ max(`ledCount_i`, pico_i) de las salidas con pin ≥ 0.
- **Motivo:** AC-2 y AC-1.
- **Impacto:** la entrega 2 fija T contando ya los buffers de la entrega 3 (DA-9 reutiliza `frameColors_`, sin coste nuevo por LED). Un reinicio pone los picos a cero.
- **Alternativa descartada:** comprobar el heap libre al aplicar (depende de la fragmentación y del momento; no es repetible).
- **Documentación afectada:** arquitectura (DA-7, C-3, C-6).
- **Riesgos y seguimiento:** negativista:R-2 (T se invalida con otra versión de la plataforma o del firmware), aceptado por el usuario; RG-8. Reversibilidad: fácil. Acta: objeción #5 (T con RGBW), adoptada.

---

## 2026-11-28 · DA-8 · Arranque con degradación por salida (RF-31)

- **Decisión:** `GpioConfig::applyPatchJson` se parte en `parsePatchJson` (rellena sin validar; la API no cambia) y `validate()`, con `validateOutput(i)` extraído. `parsePatchJson` lee siempre todas las salidas, devuelve el primer código y marca en una máscara de 8 bits las salidas con un valor fuera del rango del tipo. Al arrancar, toda salida marcada o cuyo `validateOutput(i)` falle se pone primero a `pin` −1 y, si sigue fallando, se sustituye por la de `GpioConfig::defaults()` con `pin` −1 e `id = i`, con aviso `output_disabled_<i>`. Un error no atribuible a una salida (más de 4 salidas, `power` inválida) deja `gpio` por defecto. El presupuesto solo avisa; los choques entre secciones desactivan la función que cede (micrófono o regulación térmica), conservan sus pines y avisan. Los avisos van a C-14 (8 códigos fijos), escrito solo en `setup()`.
- **Motivo:** AC-4, AC-8, AC-1. Decisión del usuario con la opción C: `gpio` no se pierde entera por una salida inválida (SP-6, SP-20).
- **Impacto:** una salida inválida ya no apaga las demás; ninguna salida marcada se queda con un pin que el usuario no configuró. El registro de avisos no usa memoria dinámica ni cerrojo.
- **Alternativa descartada:** leer el índice de la salida del sufijo del código de error (`…_output_<i>`): depende del texto.
- **Documentación afectada:** arquitectura (DA-8, C-4, C-13, C-14).
- **Riesgos y seguimiento:** RG-12 (la salida sustituida pierde su tipo y su número de LEDs; queda apagada de todos modos y avisa). Reversibilidad: fácil. Acta: objeciones #4 (adoptada salvo «quedarse con las 4 primeras salidas», rechazada porque contradice RF-31 y UAT-31) y #12 (máscara de salidas), adoptadas.

---

## 2026-11-28 · DA-9 · Entrega 3: etapa de salida en `LedDriver` sobre un buffer lógico persistente

- **Decisión:** (1) `frameColors_` es el buffer lógico persistente, con capacidad Σ max(`ledCount`, pico), reservado con `new (std::nothrow)` al configurar y a cero tras reconfigurar; (2) `EffectCanvas1D` es una vista sin memoria propia; (3) efectos y streaming solo escriben en el buffer lógico; (4) `show(fuente, brillo, mezcla)` hace por salida: mezcla de transición → geometría G6 → tabla de salida de 256 B (gamma solo con fuente «efectos», brillo B·K, límite de potencia) → bytes al backend → detector de 32 bits → `showOutput(i)` si cambió o pasaron 1000 ms. El brillo lo pasa quien llama; el driver no lee CoreState.
- **Motivo:** AC-1, AC-2, AC-3, AC-5.
- **Impacto:** un solo sitio aplica gamma, brillo y límite (RF-10, RN-3); el streaming usa la misma tabla sin gamma (RF-29); R4 y G6 caen en el mismo bucle. Pasar de streaming a efectos vacía el buffer lógico.
- **Alternativa descartada:** gamma en `show()` sin mover el brillo (conservador:P-3, descartada por el usuario); ALT-3; mezclar la transición escribiendo en el buffer lógico (destruiría la estela persistente de RF-2).
- **Documentación afectada:** arquitectura (DA-9, C-2, C-6, C-7, C-8, C-10).
- **Riesgos y seguimiento:** RG-6 (doble buffer de NeoPixelBus y R4). Reversibilidad: **costosa** (cambia la ruta del píxel de los 22 efectos); se caracteriza antes y se verifica con el golden de RF-36. Acta: refutación de DA-9 (estelas, `wipe` con índice global, tablas fuera de la pila), resiste.

---

## 2026-11-28 · DA-10 · Memoria de render sin reservas en el frame y vuelta atrás al configurar

- **Decisión:** ninguna reserva en el frame: `blur` en sitio; el frame de transición sigue la regla de capacidad del buffer lógico; toda reserva de configuración usa `new (std::nothrow)`; `configure` y `begin` devuelven `bool`. Los picos y la capacidad solo se confirman si `configure` y `begin` terminan bien. En cada punto de confirmación: asignar → aplicar al driver → solo si va bien, `requestSaveConfig` y `syncDefaultProfileFromActiveConfig`. Si falla: restaurar la copia y los picos, volver a aplicar, responder `insufficient_memory` y dejar traza por Serie.
- **Motivo:** AC-2 y AC-1 (RF-14, RNF-3, RNF-5).
- **Impacto:** ni el archivo ni el perfil por defecto guardan una configuración que falló. Se quitan las comprobaciones de `nullptr` tras `new` normal.
- **Alternativa descartada:** temporal de `blur` del tamaño máximo reservado al configurar (4 B por LED sin necesidad); comprobar el mayor bloque libre antes de destruir los buses con una estimación del tamaño interno de NeoPixelBus (acopla el driver a la librería; dato no verificado).
- **Documentación afectada:** arquitectura (DA-10, C-6, C-7, C-13, C-17).
- **Riesgos y seguimiento:** RG-8 (fragmentación al crecer por encima del pico). La vuelta atrás es de mejor esfuerzo: en ESP32 la cubre T; en C3 y S3 puede no lograrse y queda la traza. Reversibilidad: fácil. Acta: objeciones #6 (adoptada en `begin` con `bool`; rechazada la estimación del bus, criterio 3) y #11 (picos y guardado solo tras el éxito), adoptadas.

---

## 2026-11-28 · DA-11 · Diagnóstico: volcado por Serie, bandera de escena y golden en placa

- **Decisión:** el volcado de RF-28 lee el buffer del backend (lo que se envía), solo por Serie: reserva un temporal en `dux-control` con `new (std::nothrow)` (como mucho 300 × 4 B) antes de tomar el mutex (si da `nullptr`, `insufficient_memory` sin tomarlo), copia con el mutex, lo suelta e imprime fuera. La bandera de RF-35 vive en `core/DebugScene.*`, solo con `DUX_DEBUG`. El golden de RF-36 se captura y compara en el DevKit con un script de `tools/`; la referencia va a `firmware/test/golden/`.
- **Motivo:** AC-6, AC-8, AC-3.
- **Impacto:** el firmware normal no lleva la bandera; el golden necesita placa y puerto serie; las medidas de rendimiento se hacen con la compilación normal.
- **Alternativa descartada:** volcado por HTTP (el análisis pide Serie); golden en `native` (imposible sin ALT-4); buffer estático de 1200 B (resta RAM fija a T).
- **Documentación afectada:** arquitectura (DA-11, C-15, C-17, C-19).
- **Riesgos y seguimiento:** RG-9 (golden frágil). Reversibilidad: fácil. Acta: objeción #10 (copiar fuera del mutex), adoptada en la variante del diseñador con dos precisiones.

---

## 2026-11-28 · DA-12 · Entorno `native` de pruebas sin herencia de la placa

- **Decisión:** `platform = native`, `test_framework = unity`, sin heredar de `[env]` el framework, la plataforma de la placa ni `lib_deps`; compila `firmware/lib/dux_logic/` y `firmware/test/` con el mismo `-std` que la placa. El mecanismo lo decide el programador con tres condiciones: `pio test -e native` corre; la configuración resuelta de los nueve entornos de placa sale idéntica antes y después (`pio project config --json-output`, diff vacío adjunto); `native` no tiene `framework` ni `lib_deps` de la placa.
- **Motivo:** AC-6 y AC-4. Plataformas: `native` 1.2.1 y Unity 2.7.0 (fuente oficial consultada el 2026-11-28); `espressif32@6.9.0` impuesta por el proyecto.
- **Impacto:** si la sobrescritura en el propio entorno no basta, `[env]` pasa a `[esp32_common]` con `extends`, sin cambiar ninguna opción efectiva de las placas. Dar de alta el entorno lo autoriza el usuario en su tarea (RS-7).
- **Alternativa descartada:** partir hoy `[env]` en una sección con nombre y `extends` en cada placa sin saber si hace falta (más cambio en `platformio.ini`).
- **Documentación afectada:** arquitectura (DA-12, C-18), `platformio.ini` al implementarse.
- **Riesgos y seguimiento:** RG-2 (la herencia cambia la configuración de las placas sin romper la compilación) y RG-5. Reversibilidad: fácil. Acta: objeciones #7 (diff de `pio project config`) y #9 (mismo `-std`), adoptadas.

---

## 2026-11-28 · Acta de cuestionamiento de la arquitectura de efectos y GPIO (DA-1 a DA-12)

Copia del acta de la ronda 2 (`.agentes/registro/actas/2026-11-28-223406-cuestionador-tecnico.md`, que recoge también la ronda 1 de `2026-11-28-222720-cuestionador-tecnico.md`). El estado final de #11 a #13 sale de «Cambios» de la arquitectura: incorporadas sin tercera ronda. Después el usuario aprobó el documento de forma expresa (2026-11-28).

### Acta de cuestionamiento · 2026-11-28 · Arquitectura de efectos, driver LED y validación GPIO (DA-1..DA-12), rondas 1 y 2

Decisión cuestionada: DA-1..DA-12 de doc/arquitectura/2026-11-28-efectos-y-gpio.md (ALT-2: cambios dentro de los componentes existentes más la librería pura firmware/lib/dux_logic) y las verificaciones RI-19, RI-21 y RI-22.
Problema que resuelve: construir las 17 propuestas del análisis aprobado (opción C, tres entregas) sin capas nuevas, con un solo camino del píxel, validación de pines del ESP32 por todas las vías y la lógica sin hardware probada sin placa.
Mejor argumento a favor: LedDriver ya es el único punto por el que pasan efectos y streaming; poner allí la etapa de salida da un solo sitio para gamma, brillo, límite, detector y geometría, sin piezas nuevas, y cada entrega se deshace por su etiqueta. La lógica pura se prueba en el host sin un segundo Arduino de imitación. Reutilizar el mutex de CoreState evita un segundo cerrojo.
Porqués: RI-19, RI-21 y RI-22: documentado (código abierto) · los 22 efectos terminan en show(): documentado (24 llamadas) · new (std::nothrow) devuelve nullptr: documentado (norma de C++) · T y el coste por LED: supuesto hasta la medida de la entrega 2 · en ESP32 T garantiza que la configuración nueva cabe: supuesto razonable (RNF-8 lo mide) · en el uso real no coinciden streaming y reconfiguración (RG-11): supuesto · el mutex en streaming no sube frameTimeMaxUs (RG-3): supuesto, con medida prevista · test_build_src desaconsejado por PlatformIO: documentado por el autor · RGBW cuesta más bus por LED: razonado · RF-31 deja gpio por defecto con más de 4 salidas: documentado (análisis y UAT-31) · el pico se sube antes de crear el bus: documentado (LedDriverNeoPixelBus.cpp:312-313).
Alternativas: A ALT-2 (la propuesta): un camino del píxel y ninguna capa, a cambio de que LedDriver crezca · B ALT-3, subsistema de render: tres clases sin segundo consumidor, no entregable por partes · C ALT-4, imitaciones de Arduino en native: prueba un doble y no el firmware · no hacer nada: no cumple RF-1, RF-7, RF-8, RF-14 ni RF-15.
Intentos de refutación: ALT-3 frente a ALT-2: no hay segundo consumidor de FrameBuffer u OutputStage (SyncService.cpp:204, :218; EffectManager.cpp:240, :251); resiste · DA-3: los únicos lectores de frameColors_ son outputPixelColor y EffectEngine::getPixel, sin usos; resiste · DA-4: el único llamador del renderFrame de un efecto es EffectManager.cpp:317 y el show() diferido sería conducta implícita; resiste, con la objeción 8 · DA-5: sin inversión de cerrojos (commitStagingFrame no pide CoreState; parseClusterPacket pide CoreState sin frameMutex_ tomado); resiste, salvo la objeción 1 · DA-6 frente a C-5 en applyActiveConfig: corre con la configuración ya mutada y PATCH /config/microphone no pasa por ella; resiste, con las objeciones 2 y 3 · DA-9: mezclar escribiendo en el buffer lógico destruye las estelas; el wipe usa un índice global que el driver resuelve con outputOffsets_; resiste · DA-12 frente a [esp32_common] ya: equivalentes y reversibles con la prueba de la objeción 7; resiste · DA-2: no hay carpeta lib hoy; resiste · ronda 2, #1: ninguna lectura de syncConfig_ en renderExternalFrame; tick y la API en la misma tarea; resiste · #3: la llamada única cabe entre main.cpp:151 y :153; resiste · #4: RF-31 pide gpio por defecto con más de 4 salidas; la réplica tiene razón · #6: la vuelta atrás no recupera la anterior (pico y perfil por defecto); no resiste: objeción 11 · #10: la reserva es bajo demanda, acotada y en dux-control; resiste con dos precisiones · #2 con DA-8: un pin 200 no cabe en int8_t y se descarta; no resiste: objeción 12 · check_arquitectura.py a ojo: secciones, atributos, alternativas, decisiones, componentes sin ciclos, trazabilidad y riesgos; resiste (no ejecutado).

| # | Gravedad | Criterio | Objeción | Solución propuesta (coste · gana · pierde) | Qué la resolvería | Réplica | Estado | Decisión sobre la solución |
|---|---|---|---|---|---|---|---|---|
| 1 | Importante | 8 Concurrencia | Tercera carrera: dux-render llama a shouldRenderExternal() sin cerrojo y compara los String de syncConfig_ mientras dux-control los reasigna. | std::atomic<bool> calculado en tick(); el render solo lee el bool · unas 6 líneas · gana: el render no lee String · pierde: hasta 10 ms al cambiar de modo. | Ninguna función del render lee syncConfig_; 200 PATCH /config/sync con DDP activo sin reinicio. | Aceptada: DA-5 (c) y C-12. | resuelta | adoptada |
| 2 | Importante | 6 Contratos | DA-6 ponía en validate() reglas que el parseo destruye (recorte a 4 salidas, valor fuera del tipo ignorado). | Detectarlas en el parseo solo en ESP32; C3 y S3 como hoy · unas 10 líneas · gana: RF-15 · pierde: nada. | PATCH con 5 salidas y con pin 200: 400 en esp32dev. | Aceptada: DA-6 y C-4. | resuelta | adoptada |
| 3 | Importante | 7 Errores | Faltaba migrateFromLegacyFiles en los puntos y no se decía si C-5 va antes o después de asignar. | Una llamada de C-5 en setup(); copia → parche → C-5 → asignar en los cuatro puntos · gana: sin puntos olvidados ni configuración a medias · pierde: nada. | Grep de asignaciones al cerrar la entrega 2; UAT-31 con archivo heredado. | Aceptada: DA-6 e «Interfaces y contratos». | resuelta | adoptada |
| 4 | Importante | 7 Errores; RF-31 | DA-8 no se podía construir: applyPatchJson parsea y valida de una vez; pin −1 no arregla un ledType inválido. | parsePatchJson separado; salida entera de defaults() con pin −1; con más de 4 salidas, las 4 primeras · gana: RF-31 construible · pierde: tipo y LEDs de la salida degradada. | UAT-31 con la salida 1 inválida. | Aceptada en dos pasos (pin −1 y, si sigue, salida de defaults()); rechaza «las 4 primeras». Nuevo RG-12. | resuelta | adoptada salvo «las 4 primeras salidas», rechazada (contradice RF-31 y UAT-31) |
| 5 | Importante | 11 Recursos | T sin decir con qué tipo de LED se mide; RGBW ocupa 4 B de bus por LED. | Medir T con todo RGBW, 4 salidas, tras transición y con el efecto de menor heap · gana: T vale para cualquier tipo · pierde: T algo menor para RGB. | Medir con RGB y RGBW. | Aceptada: DA-7. | resuelta | adoptada |
| 6 | Importante | 7 Errores | La vuelta atrás de DA-10 no cubría el bus: begin() es void y se salta la salida no creada. | begin() devuelve bool; comprobar el mayor bloque libre antes de destruir los buses · unas 15 líneas · pierde: estimación atada a la librería. | ledCount que no quepa: 400 y configuración anterior intacta. | (1) aceptada; (2) sustituida por volver a configurar con la copia anterior (criterio 3, dato no verificado). | resuelta | adoptada en (1); rechazada en (2), sustituida por la vuelta a la configuración anterior |
| 7 | Importante | 14 Reversibilidad | DA-12 solo exigía compilar; la herencia de [env] cambia opciones sin romper la compilación y hay cuatro entornos más. | Diff de pio project config --json-output de los nueve entornos · dos órdenes · pierde: nada. | Diff vacío adjunto. | Aceptada: DA-12 y RG-2. | resuelta | adoptada |
| 8 | Menor | 13 Observabilidad | showCount se sumaba aunque el backend no enviara. | bool showOutput(i) y sumar solo si true · pierde: nada. | UAT-8 con salida sin bus: contador 0. | Aceptada: DA-4. | resuelta | adoptada |
| 9 | Menor | 12 Testabilidad | native podía compilar con otro -std que la placa. | Fijar el -std de la placa en native · dos líneas · pierde: nada. | Un rasgo no soportado falla también en native. | Aceptada: DA-12 y RG-5. | resuelta | adoptada |
| 10 | Menor | 11 Rendimiento; 8 Concurrencia | Imprimir el volcado con el mutex tomado para el render unos 0,35 s. | Copiar a un buffer estático de 300 × 4 B con el mutex e imprimir fuera · pierde: 1,2 KB fijos. | frameTimeMaxUs en 10 volcados dentro de AC-5. | Aceptada con cambio: temporal con new (std::nothrow) en dux-control. | resuelta | adoptada la variante del diseñador: reserva antes del mutex y, si da nullptr, insufficient_memory sin tomarlo |
| 11 | Importante | 7 Errores; RF-14 | La vuelta atrás no recupera la anterior: el pico ya vale el ledCount que falló y el perfil por defecto se refresca antes de aplicar. | Picos y capacidad solo tras el éxito, restaurados si falla; asignar → aplicar → guardar y perfil · unas 8 líneas · pierde: nada. | Revisión de código y, en el DevKit, configuración por encima de T sin C-5: 400, tiras con la anterior y perfil por defecto intacto. | Aceptada e incorporada sin tercera ronda (límite de dos rondas): DA-10. | resuelta | adoptada; se verifica al cierre de la entrega 2 |
| 12 | Importante | 4 Interfaces; RF-31 | DA-8 contradecía C-4 y DA-6: un valor fuera del tipo no se guarda y validateOutput(i) no puede verlo al arrancar. | parsePatchJson lee todas las salidas y marca en una máscara de 8 bits las que traen valor fuera del tipo; al arrancar, marcada cuenta como inválida · un uint8_t y unas 6 líneas · pierde: nada. | UAT-31 con la salida 1 a pin 200: pin −1 y output_disabled_1; por PATCH, 400. | Aceptada e incorporada sin tercera ronda: DA-8 y C-4. | resuelta | adoptada; se verifica al cierre de la entrega 2 |
| 13 | Menor | 16 Mantenibilidad | Los identificadores de caracterización del documento de diseño coincidían con los componentes C-n. | Prefijo «diseño:» y columna «Caracterización (doc. de diseño)» · una edición · pierde: nada. | Ningún identificador ambiguo en la tabla. | Aceptada e incorporada: «Impacto en lo existente». | resuelta | adoptada |

Descartadas por falta de solución: ninguna.
Riesgos aceptados: RG-11 (DA-5 en la entrega 1 con su criterio con DDP en la UAT de la entrega 3); C3 y S3 sin prueba en placa (decisión del usuario con la opción C).
Veredicto: se sostiene con condiciones; las condiciones (#1 a #7 de la ronda 1; #11, #12 y las precisiones de #10 de la ronda 2) se incorporaron al documento, que quedó en estado cuestionado y después aprobado por el usuario.
Sin verificar: reservas internas de NeoPixelBus y bytes por LED de cada tipo; si NeoPixelBus comprueba su malloc; la salida de pio project config en la versión instalada; si un framework vacío anula la herencia en native; el -std del núcleo 2.0.17; si el String de Arduino 2.0.17 se realoja en operator= al crecer; si config/all asigna syncConfig_ sin cerrojo (sin efecto en el render tras DA-5 c); que PersistenceSchedulerService serialice la RAM al guardar; check_arquitectura.py no ejecutado.
Verificación de cierre: pendiente (al cierre de cada entrega).
Decide: el usuario.

---

## 2026-11-28 · PQ-1 · DA-5 se adelanta a la entrega 1 (sustituye en el código a «streaming sin el mutex»)

- **Decisión:** el cierre de las tres carreras del streaming (DA-5) va en la entrega 1, no en la 3. Su criterio de aceptación con 30 s de DDP (RF-1, UAT-1) sigue en la UAT de la entrega 3, donde lo pone el análisis.
- **Motivo:** decisión del usuario al aprobar la arquitectura (2026-11-28, PQ-1). DA-5 son pocas líneas, independiente del resto, y el orden de criterios pone la corrección primero.
- **Impacto:** cambian el alcance de la entrega 1, DA-5, C-12, RG-11 y el orden de tareas de la arquitectura. Desde la entrega 1, `renderExternalFrame` toma el mutex de CoreState.
- **Sustituye a:** la entrada «2026-11-28 · Escritura del streaming sin el mutex de la reconfiguración (riesgo aceptado)» en lo que dice del código («no se cambia el código»): el riesgo Z-11 deja de aceptarse cuando se implemente DA-5 en la entrega 1. Esa entrada se conserva sin cambios.
- **Alternativa descartada:** dejar DA-5 en la entrega 3 junto al render interno y mantener Z-11 como riesgo aceptado hasta entonces.
- **Documentación afectada:** arquitectura (alcance, DA-5, C-12, RG-11, «Lo que no se decide aquí», «Preguntas abiertas», «Cambios»); documento de tareas (DA-5 en la fase de la entrega 1).
- **Riesgos y seguimiento:** RG-11: durante las entregas 1 y 2 el cierre de las carreras solo se comprueba por revisión de código (ninguna función del render lee `syncConfig_`, streaming con el mutex, `ensureFrameBuffers` con `frameMutex_`); si el usuario lo pide, el analista añade el caso de 30 s de DDP a la UAT de la entrega 1. Acta: el Cuestionador lo trató como intento de refutación (adelantarlo lo favorece la corrección; decide el usuario).

---

## 2026-11-28 · PQ-2 · `ledCount` fuera del rango del tipo queda como hoy

- **Decisión:** un `ledCount` fuera del rango de su tipo (por ejemplo, 70000) se sigue ignorando en silencio, como hoy (diseño R-7). No se añade rechazo.
- **Motivo:** decisión del usuario al aprobar la arquitectura (2026-11-28, PQ-2).
- **Impacto:** el rechazo de «valor fuera del rango del tipo» de DA-6 (y la máscara de DA-8) cubre el pin, no `ledCount`; la API conserva la conducta actual para ese campo.
- **Alternativa descartada:** rechazarlo también en ESP32 en el parseo, como el pin fuera del tipo (DA-6).
- **Documentación afectada:** arquitectura («Preguntas abiertas», «Cambios»).
- **Riesgos y seguimiento:** un `PATCH` con `ledCount` fuera de rango responde éxito y conserva el valor anterior, sin aviso. Riesgo aceptado por el usuario; cambiarlo es una decisión nueva. Sin acta propia: decisión del usuario.

---

## 2026-11-29 · La FFT no se implementa ni está prevista (opción A)

- **Decisión:** no se implementa una FFT en el firmware. Los efectos de espectro siguen usando las bandas de `audioLevel` y `audioPeakHold`. El ajuste `fftSize` se conserva como reservado, sin efecto, por compatibilidad de la API y de los perfiles.
- **Motivo:** decisión del usuario (opción A). Antes la documentación (README y `docs/wiki/Architecture.md`) hablaba de FFT y de «espectro de frecuencias» como si existiera.
- **Impacto:** la documentación describe la FFT como «no implementada, no prevista». Los documentos `README.md` y `docs/wiki/` que la mencionan se corregirán con el requisito RF-32 del análisis `doc/analisis/2026-11-28-efectos-y-gpio.md`, que implementará `/express`. Este documentador no los edita.
- **Alternativa descartada:** implementar la FFT. Descartada por el usuario.
- **Documentación afectada:** `doc/funcional/funcional-duxman-led.md`, `doc/tecnica/diseno-duxman-led.md`.
- **Riesgos y seguimiento:** el nombre «Audio Spectrum» puede inducir a error hasta que se corrija RF-32. Se documenta en la sección de preguntas frecuentes.

---

## 2026-11-29 · DA-5 (d) · En el streaming, un frame de otro tamaño durante la reconfiguración se descarta (PA-2)

- **Decisión:** con el mutex de CoreState y `frameMutex_` tomados, `renderExternalFrame` compara el tamaño para el que están dimensionados los buffers del streaming (`frameBufferSize_`, el de la configuración con la que se recibió el frame) con el que pide la configuración vigente del driver (3 B por píxel lógico de las salidas activas). Si no coinciden, hay una reconfiguración en curso y el frame no se escribe ni se envía (ni `show()` ni `showCount`): la tira conserva el último frame hasta que `ensureFrameBuffers` redimensiona en el siguiente `tick` y llega uno nuevo. Fuera de ese caso no cambia nada: un frame recibido más corto o más largo que su buffer se sigue rellenando con 0 o recortando como hoy.
- **Motivo:** decisión del usuario (2026-11-29, PA-2 del documento de tareas `doc/tareas/2026-11-28-efectos-y-gpio.md`): manda RF-1. AC-2, AC-1, AC-3.
- **Impacto:** DA-5 gana el punto (d); se ajustan C-12 y «Errores, concurrencia y seguridad» de la arquitectura (que sigue `aprobado`). Un frame de streaming con buffers de otro tamaño que la configuración vigente se descarta en silencio, porque se corrige solo en el siguiente `tick`. Lo siguen T-18 y T-65 del documento de tareas.
- **Alternativa descartada:** rellenar con 0 o recortar el frame de otro tamaño durante la reconfiguración, como hace hoy con cualquier frame de longitud distinta (escribiría un frame dimensionado para la configuración anterior sobre la nueva).
- **Amplía a:** la entrada «2026-11-28 · DA-5 · Cierre de las tres carreras del streaming (RI-22)»; no la sustituye.
- **Documentación afectada:** `doc/arquitectura/2026-11-28-efectos-y-gpio.md` (DA-5, C-12, «Errores, concurrencia y seguridad», «Cambios»), `doc/tareas/2026-11-28-efectos-y-gpio.md` (PA-2, T-18, T-65).
- **Riesgos y seguimiento:** durante una reconfiguración la tira puede quedarse hasta un `tick` (10 ms) más el siguiente frame con el último frame enviado; es lo buscado. Se comprueba con el criterio de RF-1 (30 s de DDP con reconfiguración) en UAT-1 de la entrega 3 (RG-11). Sin acta del Cuestionador sobre el punto (d): es decisión del usuario sobre PA-2.

---

## 2026-11-29 · El streaming no toma el mutex de CoreState: PQ-1 deja de aplicar al mutex y vuelve el riesgo aceptado

- **Decisión:** el usuario descarta cerrar la carrera (a) de RI-22. `renderExternalFrame` sigue escribiendo en el driver sin el mutex de CoreState, como hoy; la carrera con la reconfiguración queda como riesgo aceptado y solo se documenta. Vuelve a estar vigente la entrada «2026-11-28 · Escritura del streaming sin el mutex de la reconfiguración (riesgo aceptado)».
- **Motivo:** decisión del usuario (2026-11-29): en su uso real no coinciden un cambio de GPIO o de perfil con el streaming activo.
- **Sustituye a:** la entrada «2026-11-28 · PQ-1 · DA-5 se adelanta a la entrega 1», solo en lo que toca al mutex (DA-5 a) y a lo que esa entrada decía de sustituir el riesgo aceptado. PQ-1 sigue para (b) `ensureFrameBuffers` con `frameMutex_`, (c) booleano atómico y (d) descarte del frame, que van en la entrega 1. Sustituye también a la entrada «2026-11-28 · DA-5» en su punto (a). Ninguna de las anteriores se reescribe.
- **Impacto:** se mantiene **DA-5 (d)** (frame de otro tamaño se descarta), porque cubre una ventana que el mutex nunca cubrió: la reconfiguración ya terminó y los buffers del streaming siguen con el tamaño anterior hasta el siguiente `tick`. Sin el mutex, la comparación se hace con `frameMutex_` tomado y la lectura del tamaño vigente del driver no está protegida: el descarte no cubre el frame que coincide con la propia reconfiguración. Así queda precisado lo que decía la entrada de DA-5 (d) («con el mutex de CoreState y `frameMutex_` tomados»). La arquitectura ya no garantiza el criterio de RF-1: 30 s de DDP con una reconfiguración de `ledCount` por segundo, sin reinicio (SP-17, UAT-1).
- **Alternativa descartada:** tomar el mutex de CoreState en el streaming (la decisión del 2026-11-28, con el orden CoreState → `frameMutex_`). Descartada también la anterior a esa: mutex propio del driver con contador de generación (tecnologo:P-1).
- **Documentación afectada:** `doc/arquitectura/2026-11-28-efectos-y-gpio.md`: alcance de las entregas 1 y 3, RI-22, DA-5, C-12, tabla de concurrencia, RG-3 (ahora el riesgo aceptado), RG-11, PQ-1, PQ-3 y PQ-4 nuevas, y «Cambios». También `doc/tareas/2026-11-28-efectos-y-gpio.md`, que ajusta el Faseador: T-18 (el mutex) se descarta; (b) y (d) van en T-19, (c) en T-20 y la revisión en T-65. Así queda corregido lo que decía la entrada de DA-5 (d) («lo siguen T-18 y T-65»). PA-2 sigue vigente: el usuario no la ha revertido (PQ-5, cerrada sin objeto).
- **Riesgos y seguimiento:** RG-3, riesgo aceptado: cambiar el GPIO o aplicar un perfil durante el streaming puede dar un resultado incorrecto o escribir en memoria liberada o en un bus destruido, con reinicio por el watchdog. Se revisa si cambia el uso real. Quedan abiertas dos preguntas para el usuario:
  - **PQ-3:** si la aceptación cubre también (b) y (c), que no usan ese mutex y no dependen de que coincidan streaming y reconfiguración de `gpio`. Mientras no se diga, siguen decididas.
  - **PQ-4:** si se ajusta el criterio de RF-1 y UAT-1 en el análisis.

  Sin acta del Cuestionador: es aceptación de riesgo por el usuario.

---

## 2026-11-29 · PQ-3 y PQ-4: el riesgo aceptado no cubre las carreras (b) y (c), y la UAT-1 de DDP con reconfiguración pasa a limitación conocida

- **Decisión:** PQ-3: la aceptación del riesgo del streaming sin mutex cubre solo la carrera (a). No cubre (b), `ensureFrameBuffers` sin `frameMutex_`, ni (c), el render leyendo los `String` de `syncConfig_`. Las dos siguen decididas y se implementan en la entrega 1 (T-19 y T-20). PQ-4: la UAT-1 (30 s de DDP con reconfiguración, sin reinicio) pasa a limitación conocida, no bloqueante.
- **Motivo:** respuestas del usuario a PQ-3 y PQ-4 de la arquitectura (2026-11-29).
- **Impacto:** el Analista ajustó RF-1 y UAT-1 en `doc/analisis/2026-11-28-efectos-y-gpio.md`. La arquitectura queda `aprobado` sin preguntas abiertas. Completa la entrada anterior («El streaming no toma el mutex de CoreState»), que dejaba las dos preguntas abiertas.
- **Alternativa descartada:**
  - en PQ-3, extender la aceptación a (b) y (c) y quitar T-19 y T-20;
  - en PQ-4, mantener la UAT-1 como bloqueante sabiendo que sin el mutex puede fallar.
- **Documentación afectada:** `doc/arquitectura/2026-11-28-efectos-y-gpio.md` (DA-5, PQ-3, PQ-4, «Cambios»), `doc/analisis/2026-11-28-efectos-y-gpio.md` (RF-1, UAT-1).
- **Riesgos y seguimiento:** RG-3 sigue como riesgo aceptado. Si UAT-1 falla, se registra como limitación conocida y no bloquea la entrega 3. Sin acta del Cuestionador: es decisión del usuario.

---

## 2026-11-29 · RNF-6: solo se compila `esp32dev` mientras los demás entornos sigan comentados; la CI queda en `[esp32dev]` (PQ-6)

- **Decisión:** la arquitectura de efectos y GPIO se ajusta a RNF-6 nuevo. Al cerrar cada entrega y al publicar una versión posterior se exige `pio run -e esp32dev` con 0 errores, y también los entornos de RNF-6 que estén activos en `platformio.ini` en ese momento. Los comentados (`esp32c3supermini`, `esp32s3`, `esp32c3supermini_fastled`, `esp32c3supermini_digital`) no se exigen, y uno reactivado vuelve a exigirse. **DA-12:** el diff de `pio project config --json-output` cubre solo los entornos de placa activos, que hoy son solo `esp32dev`. Si `[env]` pasa a `[esp32_common]`, el `extends = env` de los entornos comentados se cambia igual dentro del comentario. Al reactivar un entorno, se compila, se compara su configuración resuelta con la del último commit en que estuvo activo y se pasa `py -3 tools/version.py --check`. **PQ-6:** la matriz de `.github/workflows/firmware-build-release.yml` queda en `[esp32dev]`, y los releases dejan de publicar los binarios de C3 y S3. La edita `programador-arduino` en una tarea nueva anterior a la primera etiqueta.
- **Motivo:** decisión del usuario del 2026-11-29: dejar activo solo `[env:esp32dev]` en `platformio.ini`, con RNF-6 y RI-25 aceptados en el análisis. Con la matriz anterior, el trabajo `build` fallaría y `release`, que depende de él, no se publicaría.
- **Impacto:** no cambian ni los componentes ni las decisiones. Ajustados en `doc/arquitectura/2026-11-28-efectos-y-gpio.md`: contexto, AC-4, RS-2, RS-3, DA-12, RG-2, RG-5, «Compatibilidad», el párrafo «CI» nuevo, PQ-6 y «Cambios». `platformio.ini` no se toca. Afecta al documento de tareas entero, que ajusta el Faseador:
  - trazabilidad, F0, T-07 y T-11;
  - T-27 y T-42, que dicen que C3 y S3 compilan;
  - los criterios de CHANGELOG de T-22, T-44 y T-67, a los que falta «ni compilados»;
  - todos los criterios que nombran cinco o nueve entornos o cinco `pio run`;
  - una tarea nueva para la matriz de la CI.

  Completa la entrada «2026-11-28 · DA-12», que exigía comparar los nueve entornos de placa; esa entrada no se reescribe.
- **Alternativa descartada:**
  - calcular la matriz de la CI desde `platformio.ini`: unas 20 líneas más de CI para un caso que hoy no existe (AC-3);
  - reactivar los entornos: contradice la decisión del usuario;
  - no tocar la CI: el release queda bloqueado.
- **Acta del Cuestionador (2 rondas):**
  - **Ronda 1:** 4 objeciones importantes y 3 menores, con solución propuesta para cada una. Todas adoptadas:
    - #1 la CI compila entornos comentados y bloquea el release: párrafo «CI» y PQ-6;
    - #2 AC-4 no decía «al publicar una versión posterior»;
    - #3 al reactivar un entorno no se comprobaba su configuración: comparación y `version.py --check` en DA-12 y RG-2;
    - #4 el impacto en las tareas estaba incompleto;
    - #5 contexto y RS-2 decían «único entorno que se compila»;
    - #6 RG-5 endurecía RNF-6;
    - #7 el texto del CHANGELOG.
  - **Ronda 2:** 7/7 resueltas y 0 nuevas bloqueantes. Aplicadas sus tres correcciones de texto:
    - C1 los entornos comentados se nombran en «CI»;
    - C2 `.github/workflows/` no está protegido en `.agentes/politica.json`;
    - C3 la lista de tareas queda completa.
  - Descartadas por falta de solución: ninguna.
  - **Sin verificar:** no se ha ejecutado ni la CI, ni `pio project config`, ni `version.py`. Que el workflow falle con entornos inexistentes está razonado sobre el archivo.
- **Riesgos y seguimiento:**
  - RI-25 del análisis, aceptado: el código propio de C3 y S3, el backend FastLED y la selección del digital pueden dejar de compilar sin que se detecte.
  - RI-14 se mantiene: el CHANGELOG dirá que C3 y S3 no están probados en placa ni compilados.
  - El `push` a `main` y los pull request también ejecutan el workflow. La tarea de la CI conviene que vaya antes del primer commit de `platformio.ini` o junto a él.

---

## 2026-12-01 · Implementación de F0 de efectos y GPIO (T-01 a T-08 y T-74) y verificación de cierre

- **Decisión:** F0 queda implementada como la decidieron DA-2, DA-12 y PQ-6:
  - **T-07 (DA-12):** `[platformio] lib_dir = firmware/lib` y `[env:native]` con `platform = native`, `test_framework = unity`, `build_flags = -std=gnu++11` (el de la placa) y `framework`/`lib_deps` vacíos para anular lo heredado de `[env]`. Se eligió sobrescribir en el propio entorno y **no** mover `[env]` a `[esp32_common]`: bastó, y la configuración resuelta de `env:esp32dev` salió idéntica (diff vacío de `pio project config --json-output`). Librería `firmware/lib/dux_logic/` con `library.json` y `dux_logic.h`.
  - **T-08 (DA-2):** `firmware/lib/dux_logic/src/PixelOps.h/.cpp` (namespace `duxlogic`: `addPixel`, `clear`, `fadeToBlackBy`, `blur`, `reactiveGain`, `scaleColor`, `scaleColorFloat`), copia del comportamiento de hoy con sus errores (200 + 100 = 44, blur asimétrico, límites `min(minGain,0.20)`/`max(maxGain,2.40)`), fijado por las pruebas de caracterización de `firmware/test/test_pixel_ops/`. `EffectCanvas1D.cpp` y `EffectEngine.cpp` delegan en ella; `EffectEngine.h` no cambió. Se corregirá en T-09, T-10 y T-11.
  - **T-74 (PQ-6):** la matriz del job `build` de `.github/workflows/firmware-build-release.yml` queda en `esp32dev`, con comentario de reposición de C3 y S3. Los releases dejan de publicar binarios de C3 y S3.
  - **T-01 a T-05:** documentación histórica fusionada en esta memoria y en `docs/baseline/MEDIDAS-CORE-FULL-F0.md`, los tres documentos originales borrados, documentación obsoleta corregida y `docs/RELEASE_CHECKLIST.md` al estándar de `tools/version.py`. **T-06:** baseline de ESP32 DevKit en `docs/baseline/BASELINE_v1.0.0-beta1_2026-11-29.md`.
  - **Cierre (objeción #4 del acta):** CHANGELOG `[Unreleased]` con el entorno `native`, `dux_logic`, los releases sin C3 ni S3 y los documentos movidos; nota «temporalmente desactivados» en `README.md` y `docs/wiki/Home.md`, cuyas órdenes de compilación quedan en `esp32dev` y `pio test -e native`; comentario de `dux_logic.h` corregido (expone `PixelOps.h`; versión 0.1.1).
- **Motivo:** probar la lógica de píxel sin placa antes de corregirla (DA-2), sin cambiar la configuración de la placa (DA-12), y que la CI no pida entornos comentados (PQ-6).
- **Impacto:** `pio test -e native` pasa 42 casos (39 de `test_pixel_ops`); `pio run -e esp32dev` compila con 0 errores (RAM 18,3 %, flash 43,8 %). Sin cambio de comportamiento del firmware.
- **Desviación sobre DA-12 (objeción #2, abierta):** DA-12 fija `native` 1.2.1 y Unity 2.7.0. `platformio.ini` dice `platform = native` sin versión y no fija Unity; PlatformIO instaló `native` 1.2.1 y **Unity 2.6.1**. Esta entrada no sustituye a DA-12: deja escrita la diferencia hasta que el usuario elija entre registrarla como decisión (A) o fijar las versiones en `[env:native]` y repetir las pruebas de T-07 y T-08 (B).
- **Alternativa descartada:** mover `[env]` a `[esp32_common]` con `extends` (más cambio en `platformio.ini`, innecesario porque la sobrescritura bastó); corregir el comportamiento durante la extracción (contradice DA-2: primero caracterizar, después corregir); que `dux_logic.h` incluya `PixelOps.h` (no pedido; cada grupo se incluye por su cabecera).
- **Documentación afectada:** `CHANGELOG.md` (`[Unreleased]`), `README.md` (hardware soportado e inicio rápido), `docs/wiki/Home.md` (inicio rápido), `firmware/lib/dux_logic/src/dux_logic.h`, documento de tareas (campos «Ejecución»).
- **Acta del Cuestionador · 2026-12-01 · Verificación de cierre de F0 (T-01 a T-08 y T-74)** (copia de `.agentes/registro/actas/2026-12-01-101847-cuestionador-tecnico.md`):
  - Decisión cuestionada: lo implementado en F0 es lo decidido, en especial T-07 (entorno native y dux_logic, DA-2 y DA-12) y T-74 (matriz de la CI en esp32dev, PQ-6 y DT-16).
  - Problema que resuelve: probar la lógica de píxel sin placa antes de corregirla, y que la CI no pida entornos comentados.
  - Mejor argumento a favor: extracción sin cambio de comportamiento fijada por pruebas antes de corregir, entorno de host separado de la placa y cambio de CI limitado a la matriz.
  - Porqués: equivalencia de T-08 (razonado: lectura frente a la transcripción del Probador); rojo y verde de T-07 y T-08 (documentado: doc/pruebas/unitarias); compilación de esp32dev y pio test en verde (documentado: «Ejecución», no repetido); el release se bloqueaba con la matriz anterior (razonado).
  - Alternativas: A, cerrar F0 tal cual (rápido; deja 38 errores del validador y documentación atrasada) · B, cerrar con las condiciones de este acta (pocas líneas; documentos y commit coherentes) · C, reabrir T-07 para fijar versiones (reproducible; repite su verificación) · no cerrar F0 (sin coste hoy; F1 sigue sin base cerrada).
  - Intentos de refutación: 1) Cambio de comportamiento en T-08: comparado PixelOps.cpp función a función con pruebas/funcionales/t08-caracterizacion/lib/pixelops_referencia; addPixel, blur, fade, reactiveGain (min y max), scaleColor y scaleColorFloat dan la misma aritmética; resiste, con el límite de que la referencia es una transcripción y no el código de HEAD. 2) Delegación incompleta: las cuatro operaciones del lienzo y las tres del motor llaman a la librería, clamp01 es igual y las firmas no cambian; resiste. 3) native hereda la placa: platformio.ini anula framework y lib_deps, la prueba de humo comprueba que ARDUINO y ESP_PLATFORM no están definidos y default_envs sigue en esp32dev; resiste. 4) lib_dir deja fuera librerías: no hay lib/ en la raíz; resiste. 5) T-74: matriz con solo esp32dev, comentario de reposición, único entorno de placa activo, sin native; resiste en estático. 6) Pruebas alteradas entre rojo y verde: T-07.json y T-08.json constan con pruebas intactas; resiste (huella no recalculada). 7) Restos de T-03, T-04 y T-05: los tres documentos no aparecen, la búsqueda solo deja menciones históricas y el checklist nombra los tres sitios de .agentes/version.json; resiste.

  | # | Gravedad | Criterio | Objeción | Solución propuesta (coste · gana · pierde) | Qué la resolvería | Réplica | Estado | Decisión sobre la solución |
  |---|---|---|---|---|---|---|---|---|
  | 1 | Importante | Prácticas declaradas (proceso común 7); consistencia (17) | La práctica «Pruebas: placa» (DT-3, PA-3) ya no está en arduino.instructions.md y tools/check_tareas.py no acepta «placa:»; ambas siguen en los .antes. El documento tiene 38 fichas con «placa:» y doc/ESTADO.md declara 38 errores. Que lo causara una reinstalación del equipo de agentes es deducido. | El usuario restaura las dos líneas desde los .antes y revisa los demás .antes · coste: dos líneas y una revisión · gana: 0 errores y DT-3 vigente · pierde: nada. | `py -3 tools/check_tareas.py doc/tareas/2026-11-28-efectos-y-gpio.md` con 0 errores | — | abierta | Pendiente del usuario (zona protegida). |
  | 2 | Importante | Dependencias (15); DA-12 | DA-12 fija native 1.2.1 y Unity 2.7.0; platformio.ini dice `platform = native` sin versión, Unity no se fija y el instalado es 2.6.1. «Ejecución» de T-07 cita 2.6.1 sin declararlo desviación. | A: entrada que sustituya esa parte de DA-12 · coste: una entrada · gana: lo escrito es cierto · pierde: reproducibilidad. B: `platform = native@1.2.1` y, si PlatformIO lo admite (sin verificar), Unity 2.7.0 en lib_deps de native · coste: dos líneas y repetir pruebas de T-07 y T-08 · gana: reproducible · pierde: actualización automática. | Versiones que muestra `pio test -e native` iguales a las escritas | — | abierta | Desviación escrita en esta entrada; elegir A o B es del usuario. |
  | 3 | Importante | Reversibilidad y entrega (14); DT-16 | firmware/lib/, firmware/test/test_pixel_ops/ y docs/baseline/MEDIDAS-CORE-FULL-F0.md sin seguimiento y los tres borrados preparados: un commit -a deja fuera la librería y esp32dev no compila en la CI; un commit solo de lo preparado borra los originales sin su relevo. | Un único commit de F0 con git add explícito de lo nuevo, platformio.ini y el workflow juntos (DT-16); excluir __pycache__; subir versión y fecha según el estándar · coste: minutos · gana: commit compilable y completo · pierde: nada. | git status sin entradas sin seguimiento salvo lo excluido; `version.py --check` correcto | — | abierta | Se cumple al hacer el commit (Orquestador y usuario). |
  | 4 | Importante | Mantenibilidad (16); documentación de cambio relevante | CHANGELOG [Unreleased] vacío; README.md y docs/wiki/Home.md mandan compilar entornos comentados; dux_logic.h dice que la librería no expone API; falta la entrada de implementación en la memoria. | Entrada en [Unreleased], nota «temporalmente desactivados» en README y Home, corregir el comentario de dux_logic.h (con versión y cabecera) y copiar este acta a la memoria · coste: unas 15 líneas · gana: estado vigente correcto · pierde: una nota que retirar al reactivar. | Grep de esas cuatro rutas y de la memoria | — | resuelta | Adoptada: aplicada el 2026-12-01 por programador-arduino (esta entrada). |
  | 5 | Menor | Duplicación (5) | Los límites 0,30 y 1,30 están en EffectEngine.h y en PixelOps.cpp; tras T-11 podrían divergir, y T-11 no lista EffectEngine.h. | Constantes en PixelOps.h usadas por EffectEngine.h, dentro de T-11 añadiendo ese archivo · coste: tres líneas · gana: un solo origen · pierde: nada. | Un solo literal por límite al cerrar T-11 | — | aplazada | A T-11. |
  | 6 | Menor | Errores (7); anterior a T-74, sin verificar | En pull_request GITHUB_REF_NAME es «<n>/merge»; el workflow lo mete en el nombre del zip y la barra apunta a un directorio inexistente. | Tarea nueva: `VERSION="${GITHUB_REF_NAME//\//-}"` · coste: una línea · gana: pull request en verde · pierde: nada. | Un pull request con el job build en verde | — | aplazada | A una tarea nueva. |

  - Descartadas por falta de solución: ninguna.
  - Veredicto: se sostiene con condiciones. Antes de declarar F0 cerrada: #1 restaurada o riesgo aceptado, #2 registrada o corregida, #4 aplicada, #3 cumplida al hacer el commit, y pruebas de fase (PF-01 a PF-05, PF-116 y regresión) con resultado. #5 y #6 se aplazan a T-11 y a una tarea nueva.
  - Sin verificar: git diff HEAD -- firmware/src/effects (equivalencia de T-08 con el original) y git diff del workflow (criterio 4 de T-74); pio run -e esp32dev y pio test -e native no repetidos; la referencia (pio test -d pruebas/funcionales/t08-caracterizacion) sin resultado registrado; la prueba Python de T-07 tras T-08 (usa el pio del PATH, declarado roto); PF-01 a PF-05 y PF-116 sin informe; GitHub Actions hasta el push; el diff de pio project config de T-07 no adjunto; fidelidad literal de T-01 y T-02 y cifras de T-06; nada probado en placa ni medido el rendimiento de la llamada añadida (T-21).
  - Verificación de cierre: conforme en lo implementado, salvo la versión de Unity (#2); el cierre de la fase queda sujeto a las condiciones del veredicto.
- **Riesgos y seguimiento:**
  - Abiertas para cerrar F0: #1 (usuario), #2 (usuario: A o B), #3 (en el commit, con subida de versión y fecha).
  - RI-25 aceptado: C3, S3 y sus variantes pueden dejar de compilar sin detectarse mientras estén desactivados; al reactivarlos, retirar las notas de README, Home y CHANGELOG.
  - Hardware: ningún pin, tensión ni protocolo cambia. Nada probado en placa en F0 salvo el baseline de T-06.
  - Grafo: `graphify update .` ejecutado el 2026-12-01 (2774 nodos, 5607 aristas); el extractor no saca símbolos de `PixelOps.h` ni de `dux_logic.h`.

---

## 2026-12-01 · DA-12 · `native` y Unity sin versión fijada: vale la que resuelve PlatformIO (sustituye a las versiones de DA-12)

- **Decisión:** el entorno `[env:native]` no fija la versión de la plataforma `native` ni la de Unity; se usa la que resuelve PlatformIO con `platform = native` y `test_framework = unity` (el 2026-12-01: `native` 1.2.1 y **Unity 2.6.1**). Sustituye, solo en las versiones, a la entrada «2026-11-28 · DA-12», que proponía `native` 1.2.1 y Unity 2.7.0; el resto de DA-12 sigue vigente. Elegida por el usuario el 2026-12-01 (opción A, «Aceptar 2.6.1», de la objeción #2 del acta de cierre de F0).
- **Motivo:** lo escrito pasa a coincidir con lo instalado y probado en T-07 y T-08 (42 casos en verde con Unity 2.6.1), sin tocar `platformio.ini` ni repetir esas pruebas.
- **Impacto:** cierra la desviación anotada en la entrada «Implementación de F0», que queda resuelta (objeción #2). `platformio.ini` no cambia. En `doc/arquitectura/2026-11-28-efectos-y-gpio.md` se ajustan «Plataformas y versiones», DA-12 y «Cambios»; el documento sigue `aprobado`.
- **Alternativa descartada:** opción B, fijar `platform = native@1.2.1` y Unity 2.7.0 en `[env:native]` (dos líneas, repetir las pruebas de T-07 y T-08 y comprobar si PlatformIO admite fijar Unity, sin verificar): reproducible, pero el usuario la descarta.
- **Documentación afectada:** arquitectura (Plataformas y versiones, DA-12, Cambios) y esta memoria. Ni README ni CHANGELOG: no cambia lo que se instala ni cómo se usa.
- **Riesgos y seguimiento:** se pierde reproducibilidad (riesgo aceptado por el usuario): una actualización de PlatformIO puede cambiar `native` o Unity sin aviso; si una prueba de `native` cambia de resultado tras actualizar, lo primero es mirar la versión que muestra `pio test -e native`. Reversibilidad: fácil (fijar las versiones es la opción B). Grafo: sin cambio. Acta: la del cierre de F0 (objeción #2), copiada en la entrada «Implementación de F0»; esta entrada recoge la decisión del usuario sobre su solución y no abre otra ronda del Cuestionador.

---

## 2026-11-28 · Histórico: memoria técnica anterior (`docs/MEMORIA_PROYECTO.md`, hasta 2026-11-08)

- **Origen:** `docs/MEMORIA_PROYECTO.md`, fusionado aquí por T-01 de `doc/tareas/2026-11-28-efectos-y-gpio.md` para poder borrarlo en T-03. El texto se copia sin reescribir; solo baja un nivel cada encabezado para que quede dentro de esta entrada. Las secciones generales no llevaban fecha; cada hito conserva la suya original. Es histórico: lo vigente es lo que digan las entradas posteriores de esta memoria.

### Memoria del Proyecto - Firmware

#### Objetivo

Controlador LED modular para ESP32 con efectos visuales/audio, API REST/Serial y UI embebida.

#### Stack tecnico

- ESP32 + Arduino
- FreeRTOS (tareas separadas control/render)
- LittleFS para configuracion y UI
- PlatformIO para build y despliegue

#### Pilares de arquitectura

- `CoreState`: estado central de runtime.
- `StorageService`: persistencia en LittleFS.
- `PersistenceSchedulerService`: guardado diferido y agrupado.
- `EffectManager`: seleccion y render de efectos.
- `SyncService`: sincronizacion entre nodos/controladores.
- `ApiService`: API HTTP (`/api/v1`) y puente de comandos.

#### Decisiones clave

- Repositorio firmware separado para acelerar iteracion y CI.
- Meta-repo original se conserva solo para historial/documentacion.
- UI principal en archivos LittleFS (`data/ui`) con fallback embebido.

#### Flujo recomendado de trabajo

1. Crear rama por feature/bugfix.
2. Compilar perfil objetivo en PlatformIO.
3. Probar endpoints API criticos y render en hardware.
4. Validar persistencia de configuracion.
5. Merge a `main` tras validacion funcional.

#### Riesgos conocidos

- Limites de memoria en endpoints de payload grande.
- Dependencia de hardware para validacion final de timing/render.
- Diferencias por perfil de placa (C3/ESP32/S3).

#### Prioridades inmediatas

- Estabilidad de pipeline de audio y sincronizacion.
- Robustez de configuracion/perfiles/paletas.
- Cobertura de pruebas de regresion API y arranque.

#### Hitos recientes

##### F1 - Contrato API completo (2026-09-18)

- OpenAPI embebido ampliado para las rutas de estado, configuracion, efectos,
	paletas, perfiles, diagnostico, metricas y configuracion completa.
- Respuestas HTTP de mutacion normalizadas con `ok`, `updated` y codigos de
	error previsibles, manteniendo campos legacy para compatibilidad.
- `CoreState` valida tipos, rangos, catalogos de efectos/paletas, estilos de
	transicion y colores antes de modificar el estado.
- Guia API y ejemplos para clientes externos publicados en la wiki del proyecto.
- Coleccion Postman completa en `docs/postman/DUXMAN-LED-API-F1.postman_collection.json`,
  con cobertura de todas las rutas API v1, aliases de mutacion y validacion de
  errores. La guia de uso esta en `docs/postman/README.md`.
- Validacion de compilacion confirmada para `esp32dev` con PlatformIO.

El siguiente trabajo funcional es F2: pruebas de paridad entre las acciones de
`home` y la API, incluyendo efectos, paletas, secuencias y persistencia.

##### F2 - Pruebas de paridad con `home` completadas (2026-11-07)

- Resultado: Paridad 100% verificada en placa real (`esp32dev`).
- Casos probados y confirmados:
  - Descubrimiento (`release`, `hardware`, `openapi.json`).
  - Control de brillo (`brightness: 80`).
  - Cambio de efecto y velocidad (`lava_flow`, velocidad 50).
  - Aplicación de paleta (`ocean_neon`).
  - Validación de errores HTTP 400 (`brightness: 500` rechazado con `invalid_parameter`).
  - Persistencia de arranque en LittleFS (`effects/startup/save`).
  - Gestión de secuencia (`sequence/add` y `sequence/delete`).
  - Control de energía (`power: false` / `power: true`).
  - Configuración complementaria (`sectionCount: 2`, transición 500 ms, colores RGB manuales y fondo).
  - Reinicio por API (`system/restart`) y recuperación del efecto de arranque guardado tras boot.
- Estado: F2 cerrada. Siguiente paso: F3 (separación de filesystem para perfiles `core` y `full`).

##### Diagnostico provisional de pila OpenAPI (2026-11-07)

- Decision: aumentar la pila de `controlTask` de 4096 a 8192 bytes como prueba,
	sin modificar el contrato ni el generador OpenAPI.
- Motivo: se observo un desbordamiento de `dux-control` al solicitar
	`/api/v1/openapi.json`. La causa exacta y el tamano necesario no estan medidos;
	modificar el generador se pospone hasta disponer de esa evidencia.
- Impacto: la tarea solicita 4096 bytes adicionales de memoria; no cambia el
	hardware, el pinout ni el protocolo.
- Documentacion: `README.md`, `CHANGELOG.md` y esta memoria; la actualizacion
	de Graphify queda sujeta al resultado de la herramienta.
- Riesgos y seguimiento: comprobar compilacion, heap y margen de pila, y repetir
	la peticion en hardware. Si persiste el reinicio o falta memoria, investigar
	el generador antes de ajustar de nuevo la pila. No se ha validado en placa.

La prueba en `esp32dev` siguio provocando un desbordamiento con 8192 bytes. El
desensamblado del firmware anterior mostro un marco de 14128 bytes en
`buildOpenApiJson()`. Se separo la construccion de esquemas y rutas en bloques
sin modificar intencionadamente el contrato; se mantiene la pila de 8192 bytes
para la siguiente prueba. Quedan pendientes la confirmacion de compilacion, la
medicion de las nuevas funciones, la comparacion del JSON y la prueba en placa.

Seguimiento en `esp32dev`: el usuario compilo y subio el firmware, y OpenAPI
respondio en tres solicitudes sin reinicio observado. Tras reiniciar metricas,
se registraron 62 FPS y un minimo de heap muestreado de 154528 bytes. El
desensamblado muestra marcos de 352 bytes para el generador y de 432, 752, 976
y 1664 bytes para sus bloques. Estos valores no incluyen toda la cadena de
llamadas ni miden el margen real de `dux-control`.

##### Preparacion de Release v0.6.7-beta y F3 pospuesto (2026-11-07)

- **Decision tomada:** Publicar la version `0.6.7-beta` con las mejoras acumuladas (F1, F2 y correccion de OpenAPI), posponiendo la separacion de filesystem F3 (`core`/`full`) como tarea pendiente (TODO) en evaluacion.
- **Motivo:** F1 y F2 estan 100% verificadas en hardware real. Mantener dos arboles de UI independientes (`data/core` y `data/full`) introduce complejidad de sincronizacion y mantenimiento que no esta justificada mientras no se demuestre una ganancia critica de espacio flash (LittleFS actual ocupa ~215 KB de 960 KB asignados).
- **Impacto:**
  - Version incrementada a `0.6.7-beta` en `platformio.ini`, `README.md`, `CHANGELOG.md` y `firmware/config/release-info.json` (versionCode 24).
  - Tareas F3 marcadas explicitamente como TODO en `docs/CORE_FULL_BUILD_PLAN.md`.
  - Preparado el changelog para la generacion automatica de notas de release en GitHub Actions.
- **Documentacion actualizada:** `README.md`, `CHANGELOG.md`, `platformio.ini`, `release-info.json`, `docs/CORE_FULL_BUILD_PLAN.md` y esta memoria.
- **Riesgos y seguimiento:** Si en el futuro se retoma F3, medir primero con `pio run -t buildfs` la comparativa real de bytes antes de duplicar archivos.

##### Calibración DSP de Audio y Eliminación de Pedestal DC (2026-11-07)

- **Decisión tomada:** 
  1. Aislar el canal físico del micrófono en `AudioService::calculateRMS()` procesando exclusivamente las muestras pares (`i = 0, 2, 4...`).
  2. Sustraer la media DC del canal real para obtener la energía acústica alterna pura (AC RMS).
  3. Calibrar la escala perceptual del divisor acústico (`kAudioScaleRef = 24.0f`, correspondiente a un rango AC acústico de ~15..600 RMS para voz/música normal) y unificar el piso de ruido a escala natural (`noiseFloorPercent * 1U`).
- **Motivo del hallazgo en hardware:** Las muestras impresas en el log (`s0=260 s1=-16384 s2=260 s3=-16384` ... `s1=-32768`) demostraron que el micrófono I2S de la Gledopto GL-C-017WL es mono y transmite únicamente en el canal izquierdo (muestras pares `s0, s2`). El canal derecho (muestras impares `s1, s3`) flotaba en el bus I2S inyectando saltos espurios gigantescos ($\pm 16384$, $\pm 32768$). Al aislar el canal real, la señal acústica pura de voz y ambiente se mueve en el rango de 30 a 500 RMS. La escala anterior requería 23.000 RMS para llegar al 100%, por lo que la voz solo generaba un 2% de nivel y solo un golpe mecánico directo alcanzaba los 3.000 RMS necesarios para encender los LEDs.
- **Impacto:**
  - En silencio el nivel cae a 0/255.
  - Al hablar normal o con música ambiente, la señal escala limpiamente a niveles de 40 a 160/255.
  - Golpes o picos fuertes alcanzan 200..255/255 con detección de beat.
- **Documentación actualizada:** `firmware/src/services/AudioService.cpp`, `CHANGELOG.md`, y esta memoria.

##### Regla declarada: Versionado y fecha obligatorios por commit (2026-11-07)

- **Decisión tomada:** Cada vez que se prepare un commit o release, se debe incrementar obligatoriamente una microversión/patch o actualizar la fecha y versionCode (`platformio.ini`, `release-info.json`, `README.md`, `CHANGELOG.md`).
- **Motivo:** Evitar que commits sucesivos compartan el mismo número o marcador de versión, impidiendo la trazabilidad del firmware flasheado en hardware físico.
- **Impacto:** No se generará ningún commit sin antes sincronizar e incrementar la versión o fecha en todos los descriptores del proyecto.
- **Documentación actualizada:** `.github/instructions/arduino.instructions.md`, memoria del usuario y esta memoria.

##### Compatibilidad DDP para streaming en tiempo real desde LedFx (2026-11-07)

- **Decisión tomada:** 
  1. Habilitar compatibilidad con los tipos de datos DDP estándar de LedFx: `kDdpDatatypeDefault (0x00)` y `kDdpDatatypeRgb24 (0x01)` además del legacy `0x0B`.
  2. Eliminar el descarte estricto de paquetes cuando la cantidad de píxeles transmitida por LedFx no coincide exactamente con el número de LEDs de la tira (`copyLength != dataLength`), truncando suavemente al tamaño del buffer disponible.
- **Motivo:** LedFx transmite tramas DDP con `dataType = 0x01` (o `0x00`) y con la longitud de píxeles configurada en su perfil de dispositivo. El parser de `SyncService.cpp` solo admitía `0x0B` y descartaba el paquete completo si la longitud no era idéntica, provocando que el 100% de los paquetes fueran descartados (`packetsDropped = 803`, `packetsReceived = 0`).
- **Impacto:** Las tramas UDP de LedFx se decodifican y aplican inmediatamente a la tira LED sin caídas de paquetes.
- **Validación en hardware (2026-11-07):** Confirmada recepción y renderizado continuo de 7.494 paquetes DDP desde LedFx (`192.168.0.115`), con 0 paquetes descartados (`packetsDropped = 0`), tasa de entrada de 68.7 FPS y reproducción visual en tiempo real en la tira de LEDs.
- **Versión:** Bump a `v0.6.8-beta` (versionCode 25).
- **Documentación actualizada:** `firmware/src/services/SyncService.h`, `firmware/src/services/SyncService.cpp`, `platformio.ini`, `release-info.json`, `README.md`, `CHANGELOG.md`, y esta memoria.

##### Release v1.0.0-beta1: Aislamiento de Audio en Sincronización Cliente, Endpoint de Marcas Serial y Suite de Pruebas Automatizada (2026-11-08)

- **Decisión tomada:**
  1. **Aislamiento de entrada y render en modo cliente:** Cuando el nodo opera como cliente activo de sincronización (`role == "client"` y `sourceAlive == true`), se suspende automáticamente el servicio de captura I2S local (`AudioService::setSuspended(true)`) y se desvía el renderizado para que `EffectManager` no ejecute efectos locales sobre el streaming recibido de LedFx o del nodo maestro. En modo servidor/master (`role == "server"`), el micrófono y los efectos programados continúan activos al 100%.
  2. **Endpoint de depuración serial (`/api/v1/marcalog` y `/api/v1/debug/log`):** Inyección de marcas y mensajes arbitrarios directos a la consola serial vía HTTP `POST` (JSON/texto) o `GET` (`?msg=`), facilitando la correlación en vivo entre clientes externos y el monitor del microcontrolador.
  3. **Telemetría de rendimiento en latido (Heartbeat):** Emisión en el monitor serie de memoria heap libre, FPS medidos en Core 1 y microsegundos promedio por fotograma cuando `debugEnabled` está activo.
  4. **Filtro de monitor serie persistente en `log/`:** Implementación del filtro `monitor/filter_log2file.py` integrado en `platformio.ini` para archivar automáticamente la sesión del monitor serie en `log/device-monitor-*.log`.
  5. **Suite de pruebas de integración completa y documentada:** Implementación de `tools/test-api.py` y `tools/test-api.ps1` con pausas interactivas para el usuario (Web UI y LedFx), exportación de logs detallados y 38 pruebas de contrato de API v1.
  6. **Eliminación de advertencias de compilación:** Exclusión de la librería `I2S` de Arduino en `platformio.ini` y actualización a la constante `I2S_COMM_FORMAT_STAND_I2S`.
- **Motivo:** Evitar que el sonido ambiente de la sala distorsione o interfiera con el streaming de música de LedFx cuando el dispositivo actúa como receptor esclavo; dotar al proyecto de un mecanismo reproducible para validar en hardware todo el firmware antes de cada release.
- **Impacto:** Sistema completamente verificable, libre de warnings de compilación, con pruebas automatizadas e interactivas integradas, y rendimiento verificado a 62 FPS estables en hardware real.
- **Validación en hardware (2026-11-08):** Ejecución en placa física ESP32 DevKit (`esp32dev`) con 37/38 pruebas superadas en el primer ciclo y 38/38 tras calibrar el validador de `chipModel`. Cero fugas de memoria (`heapFreeBytes` estable en ~152 KB) y rendimiento confirmado en `log/test-api-latest.log` y `logs/device-monitor-261108-183711.log`.
- **Versión:** Bump a `v1.0.0-beta1` (versionCode 26).
- **Documentación actualizada:** `platformio.ini`, `firmware/config/release-info.json`, `README.md`, `CHANGELOG.md`, `docs/wiki/Sync-Compatibility.md`, `docs/wiki/API-v1.md`, `web/index.html`, `tools/README.md` y esta memoria.

---

## 2026-11-28 · Separación del monorepo: el firmware es el repositorio principal (histórico)

- **Origen:** `docs/CONTEXT_TRANSFER_FROM_MONOREPO.md`, fusionado aquí por T-01 de `doc/tareas/2026-11-28-efectos-y-gpio.md` para poder borrarlo en T-03. El documento no llevaba fecha; las decisiones son anteriores a la entrada F1 de la memoria técnica histórica (2026-09-18). Texto sin reescribir.
- **Decisión** (sección «Decisiones tomadas» del original):
  - El antiguo monorepo se dividió en repos especializados por dominio.
  - El firmware de ESP32 es el repositorio principal y prioritario.
  - El repositorio original queda como histórico/deprecado y archivado.
- **Repositorios resultantes:**
  - Firmware: https://github.com/duxman/DUXMAN-LED-FIRMWARE-PLATFORMIO
  - Android: https://github.com/duxman/DUXMAN-LED-ANDROID-APP
  - Mockup Python: https://github.com/duxman/DUXMAN-LED-MOCKUP-PYTHON
  - Histórico/deprecado: https://github.com/duxman/DUXMAN-LED-NEXT
- **Método de separación validado:**
  1. Ejecutar split por carpeta con git subtree split.
  2. Clonar cada rama split en carpeta nueva con single-branch.
  3. Renombrar rama activa a main en cada repo nuevo.
  4. Crear repos remotos dedicados y subir main.
  5. Limpiar ramas split locales del repositorio histórico.
- **Lecciones importantes:**
  - Al archivar un repo en GitHub, queda en solo lectura.
  - Si hay que aplicar una nota final (por ejemplo deprecación), hay que desarchivar temporalmente, publicar cambios y volver a archivar.
  - Conviene mantener enlaces cruzados en README para guiar a contribuidores al repo correcto.
- **Convenciones de mantenimiento en firmware:**
  - Todo cambio funcional entra por ramas de feature o fix y merge a main.
  - Mantener actualizada la memoria técnica en docs/MEMORIA_PROYECTO.md.
  - Mantener este documento si hay cambios de estructura de repos o de ownership.

  Nota de la fusión: las dos últimas convenciones nombran documentos que se borran en T-03; desde esta entrada, la memoria técnica y el contexto de la separación viven en este archivo (`doc/decisiones-arquitectura.md`).
- **Prioridades de continuidad:**
  - Estabilidad de pipeline audio y sincronización.
  - Robustez de configuración, perfiles y paletas.
  - Pruebas de regresión para API v1 y flujo de arranque.

---

## 2026-11-28 · Pendientes heredados de la memoria técnica histórica

- **Decisión:** los dos pendientes abiertos de `docs/MEMORIA_PROYECTO.md` quedan registrados aquí como decisión vigente y riesgo, para que no se pierdan al borrar el original (T-03).
  1. **F3 `core`/`full` sigue pospuesta.** La separación de filesystem en dos árboles de UI (`data/core` y `data/full`) no se hace mientras no se demuestre una ganancia crítica de espacio flash (entrada histórica «Preparacion de Release v0.6.7-beta y F3 pospuesto», 2026-11-07). Si se retoma, antes se mide con `pio run -t buildfs` la comparativa real de bytes.
  2. **Margen de pila de `controlTask` con OpenAPI, sin medir (riesgo abierto).** La pila quedó en 8192 bytes y `buildOpenApiJson()` se partió en bloques; en `esp32dev` respondió tres veces sin reinicio, pero los marcos medidos no incluyen toda la cadena de llamadas ni el margen real de `dux-control` (entrada histórica «Diagnostico provisional de pila OpenAPI», 2026-11-07).
- **Motivo:** son los únicos puntos de la memoria histórica que seguían abiertos; los demás hitos están cerrados.
- **Impacto:** ninguno en código. No cambia `doc/ESTADO.md`.
- **Alternativa descartada:** dejarlos solo dentro del texto histórico copiado: quedarían como seguimiento de una entrada cerrada y no como pendiente visible.
- **Riesgos y seguimiento:** medir el margen real de la pila (`uxTaskGetStackHighWaterMark` de `dux-control` tras pedir `/api/v1/openapi.json`) cuando una tarea toque `controlTask` o el generador OpenAPI; retomar F3 solo con la medida de `buildfs`.
