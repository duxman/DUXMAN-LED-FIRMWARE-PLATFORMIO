# Acta del comité de decisión: efectos-y-gpio

- **Fecha:** 2026-11-28
- **Presidente:** comité-presidente (sintetiza; no opina)

## 1. Tema y fuentes

Se examina el análisis `doc/analisis/2026-11-28-efectos-y-gpio.md` (mejoras del motor de efectos, del driver LED y de la configuración GPIO; 17 propuestas, 31 RF, un solo entregable con una UAT según RS-9).

Fuentes: las seis voces entregaron, aunque quedaron repartidas por error en dos carpetas (no se ha movido ni borrado nada):

- `doc/comite/efectos-y-gpio/`: `voz-negativista.md`, `voz-optimista.md`, `voz-operador.md`.
- `doc/comite/2026-11-28-efectos-y-gpio/`: `voz-conservador.md`, `voz-tecnologo.md`, `voz-negocio.md`.

Esto es un generador de ángulos y compromisos, no un tribunal: que varias voces coincidan no es evidencia.

## 2. Posturas

| Voz | Veredicto | Su propuesta principal |
|---|---|---|
| negativista | a favor con condiciones | negativista:P-1 (partir el entregable en dos cortes con UAT y etiqueta git propias) |
| conservador | a favor con condiciones | conservador:P-1 (entregable A de bajo riesgo ya; entregable B pospuesto hasta tener medidas) |
| optimista | a favor con condiciones | optimista:P-2 (un único `mapIndex` para la geometría de G6, probado en native) |
| tecnologo | a favor con condiciones | tecnologo:P-1 (mutex del driver y contador de generación para cerrar la carrera con el streaming) |
| operador | a favor con condiciones | operador:P-1 (`bootWarnings` en `/status` y `configRejectedCount` en `/metrics`) |
| negocio | a favor con condiciones | negocio:P-1 (partir en tres entregas con versión SemVer y UAT corta cada una) |

Resumen de hecho: a favor 0, con condiciones 6, en contra 0.

## 3. Condiciones y vetos

| Voz | Qué exige para no estar en contra | Cita literal |
|---|---|---|
| negativista | Partir en dos cortes, golden de la tabla de salida y 50 reconfiguraciones (negativista:P-1, P-2, P-3) | «Exijo partir el entregable en dos cortes con su UAT (P-1), el golden de la tabla de salida (P-2) y la prueba de 50 reconfiguraciones (P-3).» |
| conservador | Partir el entregable; lo que cambia la ruta del píxel de los 22 efectos solo entra con medida y UAT propia (conservador:P-1, P-5); sin eso, en contra de la parte B | «Exijo partir el entregable (P-1) y que lo que cambia la ruta del píxel de los 22 efectos (RF-1, RF-10, R2, R4, G6) solo entre con una medida de baseline que lo justifique y con UAT propia» |
| optimista | Tabla de pines como dato por placa, geometría por una sola función, G6 y depuración extra al final y cortables (optimista:P-1, P-2, P-5) | «Exijo que la tabla de pines sea un dato por placa (P-1), que la geometría de G6 pase por una sola función (P-2) y que G6 y la depuración extra vayan al final y sean cortables (P-5).» |
| tecnologo | Cerrar la carrera con el streaming con criterio de aceptación y medir el mayor bloque libre (tecnologo:P-1, P-2) | «Exijo P-1 (carrera con el streaming cerrada con un criterio de aceptación) y P-2 (mayor bloque libre medido) para no estar en contra.» |
| operador | Avisos de arranque consultables por red y vía de recuperación de `gpio` sin reflashear antes de que RF-15 a RF-20 invaliden configuraciones guardadas (operador:P-1, P-2) | «Exige que se incorporen P-1 (avisos de arranque consultables por red)» |
| negocio | Partir la entrega en tramos con valor propio, puerta a R2 y que ninguna tira guardada que hoy funciona pierda su `gpio` al actualizar (negocio:P-1, P-2, P-4) | «Exige partir la entrega en tramos con valor propio (P-1), poner puerta a R2 (P-2)» |

## 4. Acuerdos

- **Romper RS-9 (entregable único con una UAT):** negativista:S-1 y negativista:P-1, conservador:S-1 y conservador:P-1, negocio:S-1 y negocio:P-1, operador:S-4 y operador:P-3, tecnologo:S-4 (lo cuestiona como supuesto), optimista:S-5. Ninguna voz defiende expresamente mantenerlo. El número de tramos y su contenido difieren (ver choques).
- **Una gamma que cambia el aspecto de todos los perfiles guardados necesita comprobación visual o suelo para canales bajos:** negativista:H-4 y negativista:P-5, negocio:H-3 y negocio:P-3, conservador:H-6 y conservador:R-1, tecnologo:H-4, operador:H-5.
- **Una sección `gpio` inválida al arrancar no debería perderse en silencio:** negativista:H-6 y negativista:P-8, negocio:H-4 y negocio:P-4, operador:H-1 y operador:P-1. Las propuestas difieren (ver choques).
- **R4 sin copia completa del frame (hash por salida):** optimista:P-4 y tecnologo:P-3 proponen lo mismo; conservador:H-3 señala el coste del buffer extra; negativista:H-5 señala el riesgo de desincronización.
- **Reservar buffers con capacidad máxima y probar reconfiguraciones repetidas:** negativista:P-3 y tecnologo:P-2.
- **Puerta de medida antes de R2 / RF-11 como criterio de bloqueo:** negativista:P-10, negocio:P-2, conservador:P-5.
- **C3 y S3 reciben cambios comunes sin prueba en placa (riesgo sin solución en cinco voces):** negativista:R-1, conservador:R-2, optimista:R-1, tecnologo:R-1, negocio:R-1. Operador no lo lista como riesgo.
- **Aislar la lógica pura para native y cubrirla con pruebas:** negativista:P-2, conservador:P-4 y conservador:P-6, tecnologo:P-6, optimista:P-3.
- **G6 y la depuración extra al final o fuera:** optimista:P-5, conservador:P-5, negocio:P-1.
- **Lo que funciona y se conserva en todas:** formato de error de la API sin cambio (negativista, conservador, operador, negocio, en sus secciones 3), «Fuera de alcance» y criterios medibles.

## 5. Contradicciones fácticas

Ninguna. Las voces no afirman hechos incompatibles; las diferencias son de propuesta. Hechos que solo una voz afirma y las demás no comprueban, sin contradicción: el cruce entre `renderExternalFrame` y la reconfiguración (tecnologo:H-1) y la ausencia de vía de recuperación en `firmware/src` (operador:H-2). Ambos quedan como preguntas abiertas de verificación (sección 9).

## 6. Choques

| Choque | Lado A | Lado B | Coste de cada lado |
|---|---|---|---|
| **Cuántos tramos y con qué corte** | Dos cortes: negativista:P-1 (corte 1 aislado, corte 2 render) y conservador:P-1 (A ahora, B pospuesto hasta medidas) | Tres entregas por valor: negocio:P-1; fasear salidas visibles en versiones separadas: operador:P-3 | Más UAT y más entradas de CHANGELOG; en conservador, B puede no hacerse nunca |
| **Si el buffer persistente, R4 y G6 entran ahora** | Posponer hasta medida (conservador:P-5) o arreglar la estela dentro de 3 efectos (conservador:P-2) | Construirlos bien como cimientos (optimista:P-2, optimista:P-5, tecnologo:P-1, tecnologo:P-5) | A: las ganancias no demostradas se retrasan y el patrón de estela se repite tres veces; B: cambia la ruta del píxel de los 22 efectos sin red previa (negativista:H-1, conservador:H-1) |
| **Brillo y gamma: dónde y con qué precisión** | Gamma en `show()` sin mover el brillo (conservador:P-3) | Tabla con LUT de 16 bits internos (tecnologo:P-4) o suelo de 1 en canales bajos (negativista:P-5, negocio:P-3) | A: reescribir RN-3 y RF-10; B: reabrir la fórmula byte a byte de RN-3 |
| **Qué hacer con un `gpio` inválido al arrancar** | Desactivar solo la salida inválida (negativista:P-8) | Conservar `gpio` si solo incumple el presupuesto (negocio:P-4); avisos por red y reset de `gpio` (operador:P-1, operador:P-2) | Los tres reabren SP-6; difieren en el alcance y en que operador:P-2 añade contador en NVS y endpoint |
| **Refresco forzado de RN-7** | 250 ms (negativista:P-6) | Configurable, por defecto 1000 ms (operador:P-5) | Más `show()` en escenas fijas frente a un parámetro más |
| **Diagnóstico RF-28** | Recortar a `showCount` y quitar reloj congelado (conservador:P-4) | Mantenerlo y acotarlo a compilación de depuración (negativista:P-11) o al final (optimista:P-5); el golden depende de él (negativista:P-2) | A: R3 se verifica por baseline, no byte a byte; B: infraestructura en el firmware de producción |

Mismo compromiso visto desde dos horizontes (no es choque): partir el entregable según negativista:P-1, conservador:P-1 y negocio:P-1 es la misma condición con distinto corte; reservar buffers con capacidad máxima (negativista:P-3, tecnologo:P-2) comparten la misma reserva, con métrica adicional en tecnologo:P-2.

## 7. Opciones para el usuario

### Opción A · Entregable único reforzado

- **Incluye:** el análisis tal cual (RS-9 se mantiene) más las salvaguardas de las voces técnicas y de operación: tecnologo:P-1, tecnologo:P-2, tecnologo:P-4, tecnologo:P-5, tecnologo:P-6, optimista:P-1, optimista:P-2, optimista:P-3, optimista:P-4, optimista:P-5, optimista:P-6, negativista:P-2, negativista:P-3, negativista:P-4, negativista:P-11, operador:P-1, operador:P-2, operador:P-4.
- **A favor:** tecnologo y optimista (sus propuestas principales y condiciones caben aquí); operador (si entran operador:P-1 y operador:P-2).
- **En contra:** negativista, conservador y negocio, cuyas condiciones exigen partir el entregable (negativista:P-1, conservador:P-1, negocio:P-1).
- **Coste:** el mayor: todo el análisis más las propuestas añadidas, con una sola UAT de 31 escenarios.
- **Riesgo principal:** un fallo en la ruta del píxel bloquea toda la entrega y no hay punto de retorno intermedio (negativista:H-1, tecnologo:S-4).
- **Renuncia a:** valor temprano y aislamiento de fallos.

### Opción B · mínima

- **Incluye:** conservador:P-1 (entregable A: E2, E3, E5, E8, RF-15..RF-21, RF-27, RF-31), conservador:P-4, conservador:P-5, conservador:P-6; la parte B queda pospuesta hasta tener medida de baseline.
- **A favor:** conservador (su propuesta principal).
- **En contra:** optimista, tecnologo y operador no tienen sus condiciones cubiertas por esta opción tal como está (optimista:P-1 y P-2, tecnologo:P-1 y P-2, operador:P-1 y P-2 no están incluidas; podrían añadirse al entregable A). Negativista y negocio piden partir, y esta opción lo hace, pero no incluye su golden, sus pruebas de heap ni su UAT de gamma porque no entra la gamma.
- **Coste:** el menor: cambios dentro de 4 a 5 archivos y una UAT corta.
- **Riesgo principal:** que la parte B no se haga nunca y las estelas, la gamma y el ahorro de CPU queden fuera (conservador:P-1 «Pierde»); y la validación de RF-15..RF-20 invalida configuraciones guardadas sin vía de aviso (operador:H-1) salvo que se añada operador:P-1.
- **Renuncia a:** estelas persistentes, gamma, ahorro de CPU y G6.

### Opción C · Tramos con valor propio y salvaguardas

- **Incluye:** negocio:P-1 (tres entregas: correcciones visibles; validación ESP32; render interno y después G6), negocio:P-2, negocio:P-3, negocio:P-4, negativista:P-1, negativista:P-2, negativista:P-3, operador:P-1, operador:P-2, operador:P-3, operador:P-4, tecnologo:P-1, tecnologo:P-2, optimista:P-1, optimista:P-5.
- **A favor:** negocio, negativista, operador (operador:P-3 es esta partición) y conservador en lo de partir (conservador:P-1). Las condiciones de tecnologo (tecnologo:P-1 y P-2) están incluidas.
- **En contra:** conservador por lo que cambia la ruta del píxel sin medida previa (conservador:P-5). Optimista no se opone a esta opción: pide G6 al final y cortable (optimista:P-5), lo que esta opción hace.
- **Coste:** medio-alto: tres UAT cortas y trabajo de verificación más repartido, más las salvaguardas.
- **Riesgo principal:** más ciclos de UAT y calendario (operador:P-3 «Pierde»); el tramo C sigue cambiando la ruta del píxel de los 22 efectos (conservador:H-1).
- **Renuncia a:** la UAT única de RS-9 y su simplicidad de agenda.

Decide: el usuario.

## 8. Riesgos sin solución

Cada uno es decisión del usuario: aceptar el riesgo por escrito o replantear.

| Riesgo | Gravedad | Descripción | Decisión |
|---|---|---|---|
| negativista:R-1 | Importante | C3 y S3 reciben los cambios comunes sin prueba en placa | aceptar por escrito o replantear |
| negativista:R-2 | Importante | El presupuesto de LEDs se mide una vez y otras versiones de `espressif32` o del firmware lo invalidan | aceptar por escrito o replantear |
| conservador:R-1 | Importante | La gamma 2,2 cambia el aspecto de los perfiles guardados y no hay prueba automática de aspecto aceptable | aceptar por escrito o replantear |
| conservador:R-2 | Importante | C3 y S3 solo se compilan | aceptar por escrito o replantear |
| optimista:R-1 | Importante | Divergencia creciente entre placas por cambios comunes sin prueba en C3 y S3 | aceptar por escrito o replantear |
| tecnologo:R-1 | Importante | Fallo de RMT, de RAM o de coma flotante en C3 sin FPU no se vería sin placa | aceptar por escrito o replantear |
| operador:R-1 | Importante | Una placa remota sin Serie con `gpio` restaurado a por defecto enciende un pin no usado y el montaje no responde | aceptar por escrito o replantear |
| operador:R-2 | Menor | La corrupción de la tira por ruido dura hasta el siguiente refresco (bus unidireccional) | aceptar por escrito o replantear |
| negocio:R-1 | Importante | Usuarios de C3 y S3 reciben gamma, brillo en tabla y G6 sin prueba en placa | aceptar por escrito o replantear |
| negocio:R-2 | Menor | El criterio visual de estelas y degradados depende del ojo del usuario ese día | aceptar por escrito o replantear |

Nota de hecho: negativista:R-1, conservador:R-2, optimista:R-1, tecnologo:R-1 y negocio:R-1 describen el mismo riesgo (C3 y S3 sin prueba en placa).

## 9. Preguntas abiertas

- ¿Cuántas placas y usuarios hay en campo, y si alguno usa C3 o S3 como producción? (optimista:R-1 y su «Lo que cambiaría mi voto»; negocio:R-1; negativista:R-1). Respondida en la sección 11: uso propio, sin usuarios de C3 ni S3.
- ¿Se mantiene RS-9 (UAT única) o se parte, y en cuántos tramos? (sección 6, primer choque). Respondida en la sección 11: se reabre, tres entregas.
- ¿Cuántos perfiles guardados tienen pin 5 con micrófono Gledopto activo, y qué LEDs por salida usa de verdad el usuario? (negativista:H-6; negocio:H-4). Sin respuesta registrada. La decisión mantiene el pin 5 y la validación avisa del choque; no bloquea la decisión.
- ¿Existe otro medio de reinicio de configuración (botón físico, portal) fuera de `firmware/src`? (operador:H-2 y su sección 8). Sin respuesta registrada. La decisión descarta la recuperación sin reflashear (operador:P-2).
- Verificación en código de lo que una sola voz afirma: la carrera entre `renderExternalFrame` y la reconfiguración (tecnologo:H-1) y si los efectos y `EffectCanvas1D` compilan en native sin Arduino (tecnologo:H-7, conservador:H-5). Pendiente de verificar en arquitectura (sección 11).
- ¿Acepta el usuario los tonos oscuros con gamma tal cual, o prefiere suelo de 1, LUT de 16 bits o ninguna gamma por ahora? (tecnologo:H-4, negativista:P-5, negocio:P-3, conservador:P-3). Respondida en la sección 11: gamma 2,2 tal cual.
- ¿Qué cambia el usuario sobre el pin 5 por defecto de `esp32dev`? (negativista:P-7, operador:R-1). Respondida en la sección 11: se mantiene.
- ¿Hay algún usuario de DDP o E1.31 distinto del propio usuario, y LedFx envía datos ya corregidos en gamma? (negativista:H-7, negocio:H-3). Respondida en parte en la sección 11: no hay usuarios externos de DDP ni E1.31; si LedFx envía datos corregidos en gamma sigue sin respuesta registrada.

## 10. Cambios para el análisis

| Cambio | Tipo | Origen |
|---|---|---|
| Partir RS-9 en dos o tres entregas con UAT y versión propias | reapertura | negativista:P-1, conservador:P-1, negocio:P-1, operador:P-3 |
| Criterio en RF-1 de que reconfigurar durante un flujo DDP de 30 s no reinicia; mutex y contador de generación | ampliación | tecnologo:P-1 |
| Métrica `heapLargestBlockBytes` y condición en RF-20 y RNF-3; reserva con capacidad máxima | ampliación | tecnologo:P-2, negativista:P-3 |
| `bootWarnings` en `/status`, `configRejectedCount` en `/metrics` | ampliación | operador:P-1 |
| Recuperación de `gpio` sin reflashear (orden por Serie, endpoint de reset, arranque tras fallo) | ampliación | operador:P-2 |
| SP-6 y RF-31: no perder toda la sección `gpio` al arrancar (desactivar solo la salida inválida o conservarla si solo incumple el presupuesto) | reapertura | negativista:P-8, negocio:P-4 |
| RF-11: puerta de medida para R2; sin criterio de aprobado bloqueante | reapertura | negocio:P-2, negativista:P-10, conservador:P-5 |
| RN-11 y RF-13: R4 con hash de 32 bits por salida en lugar de copia del frame | ampliación | optimista:P-4, tecnologo:P-3 |
| RN-9: tabla de pines como dato por placa (`BoardPins`) | ampliación | optimista:P-1 |
| RN-12: `mapIndex` único para la geometría de G6; byte alto reservado y comprobado | ampliación | optimista:P-2, optimista:P-3 |
| RN-3: tabla de 16 bits internos | reapertura | tecnologo:P-4 |
| RF-5: aceptación visual lado a lado y tabla con suelo de 1 en canales bajos | reapertura | negocio:P-3, negativista:P-5 |
| RN-3 y RF-10: gamma en `show()` sin mover el brillo de los efectos | reapertura | conservador:P-3 |
| RN-7: refresco forzado de 250 ms o configurable | reapertura | negativista:P-6, operador:P-5 |
| RF-28: bandera solo con `DUX_DEBUG`; o recorte a `showCount` | reapertura | negativista:P-11, conservador:P-4 |
| Orden de tareas: G6 y depuración extra al final y cortables | ampliación | optimista:P-5 |
| RF-2: limitar pasos de atenuación por frame y barrido exhaustivo de fade 18 a 24 | ampliación | negativista:P-4, tecnologo:P-6 |
| Pin 5 por defecto de `esp32dev` sin choque con Gledopto | reapertura | negativista:P-7 |
| Opción `streamingGamma` o prueba con emisor real en UAT-29 | ampliación | negativista:P-9 |
| Baseline de 60 minutos con 50 ciclos de reconfiguración | ampliación | operador:P-4, negativista:P-3 |
| Golden de la tabla de salida de los 13 efectos a brillo 30, 120 y 255 | ampliación | negativista:P-2 |

## 11. Decisión

Decide: el usuario.

**Decisión del usuario (2026-11-28), recogida por el Orquestador:**

- **Opción elegida: C · Tramos con valor propio y salvaguardas.** Defendida por negocio, negativista y operador, y por conservador en lo de partir. Con ella se descartan A (tecnologo y optimista) y B (conservador).
- **Ajustes sobre la opción C tal como se presentó:** se descartan negocio:P-3 (gamma con suelo), operador:P-2 (recuperación de `gpio` sin reflashear, porque reflashear es aceptable) y negativista:P-9 (`streamingGamma`, al no haber usuarios externos).
- **RS-9 se reabre:** tres entregas, cada una con su UAT y su versión: (1) correcciones visibles; (2) validación de ESP32; (3) render interno y después G6, que queda al final y se puede cortar (optimista:P-5).
- **Riesgos aceptados por escrito:** C3 y S3 sin prueba en placa (negativista:R-1, conservador:R-2, optimista:R-1, tecnologo:R-1 y negocio:R-1); la gamma 2,2 cambia el aspecto de los perfiles guardados (conservador:R-1); negativista:R-2, operador:R-1, operador:R-2 y negocio:R-2.
- **Gamma:** 2,2 tal cual, sin suelo de 1 ni LUT de 16 bits. Se descartan negocio:P-3, negativista:P-5 y tecnologo:P-4.
- **Recuperación de gpio sin reflashear: no hace falta.** Reflashear es aceptable, así que operador:P-2 se descarta aunque la opción C la incluía.
- **Pin 5 por defecto en esp32dev: se mantiene.** La validación avisa del choque con el micrófono Gledopto. Se descarta negativista:P-7.
- **En campo:** uso propio. No hay usuarios externos de C3 ni S3 ni de DDP o E1.31, así que se descarta negativista:P-9 (`streamingGamma`).
- **Pendiente de verificar en arquitectura:** la carrera entre `renderExternalFrame` y la reconfiguración (tecnologo:H-1) y la compilación native de los efectos (tecnologo:H-7, conservador:H-5).
