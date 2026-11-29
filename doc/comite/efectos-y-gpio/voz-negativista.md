# Voz negativista

- **Tema:** efectos-y-gpio (`doc/analisis/2026-11-28-efectos-y-gpio.md`)
- **Voz:** negativista
- **Fecha:** 2026-11-28

## 1. Postura en una frase

Seis meses después ha fracasado porque se cambió a la vez la ruta del píxel de los 22 efectos, la gamma, el brillo y la validación de pines sin red de pruebas visual, y nadie supo qué rompió qué.

## 2. Supuestos del análisis que cuestiono

| ID | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | Un solo entregable con una única UAT al final (RS-9). | 31 UAT en una sesión: un fallo en el grupo E1/R1/R5/E4/E7 se descubre tarde y mezclado con G1–G4. No hay punto de vuelta atrás intermedio. |
| S-2 | La ausencia de regresiones se cubre con RF-30 (native) más baseline (RI-6). | native solo cubre lógica pura. Los efectos, el orden gamma/brillo/límite sobre el bus real y la estela no tienen prueba automática. |
| S-3 | C3 y S3 «solo compilan» y basta (RI-14, RNF-6). | Los cambios comunes (buffer persistente, tabla de salida, perfil neutro del micrófono) pueden cambiar RAM y arranque en C3/S3. Compilar no detecta un reinicio por falta de heap. |
| S-4 | Las causas de los «LEDs fijos» son conocidas (RI-9 dice que no están verificadas, pero RF-2 las da por resueltas con `max(fondo, estela)`). | Con la fórmula `⌊V·(255−fade)/255⌋` un canal con V pequeño y fade bajo puede no bajar nunca (V·(255−fade)/255 con V=1 da 0, pero con redondeos intermedios por blur puede estancarse). Si la causa era otra, se repite el fallo ya visto en Triple Chase. |
| S-5 | El heap ≥ 30000 B se garantiza con un tope fijo en LEDs medido una vez (RN-11). | Se mide con el efecto de menor `heapMinFreeBytes`; WiFi, WebSocket, streaming y fragmentación varían. El tope medido hoy puede no servir mañana. |
| S-6 | Un perfil o sección inválida vuelve a valores por defecto «como hoy» (SP-6). | Hoy pocas validaciones fallan; con G1–G4 mucha configuración ya guardada pasará a ser inválida y se perderá la sección `gpio` entera sin que el usuario lo vea. |

## 3. Lo que funciona y conviene conservar

- Fuera de alcance explícito (G5, G7, E6, G1–G4 en C3/S3): limita el radio de daño (análisis, «Fuera de alcance»).
- Errores sin cambios parciales y formato único `{"ok":false,"error":…}` (RS-4, RF-21): la API sigue siendo predecible.
- Orden de trabajo en RI-1 (baseline y diagnóstico RF-28 antes de tocar código; R3 antes que R2): permite comparar bytes antes y después.
- Criterios de aceptación medibles y trazados RF-UAT (sección «Trazabilidad»).

## 4. Lo que veo

| H | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Crítico | El grupo E1/R1/R5/E4/E7 más brillo en la tabla toca los 22 efectos, el driver, las transiciones y el streaming a la vez (RI-1, RI-11). Un solo fallo de orden gamma/brillo/límite cambia el aspecto de toda la tira y de todos los perfiles guardados (RI-2). |
| H-2 | Crítico | RF-14 exige 0 reservas durante el render, pero el frame de transición, el temporal de `blur` y el buffer lógico dependen de `ledCount` y del máximo histórico (`peakLedCounts_`). Reconfigurar varias veces fragmenta el heap; el rechazo `insufficient_memory` aparece tarde, en producción. |
| H-3 | Importante | La estela de RF-2 se atenúa «por tiempo, 25 ms por paso» (RN-15). Si el render se atrasa o el reloj salta (transiciones, pausa, bandera de RF-28), el número de pasos por frame crece y la cola desaparece o parpadea. |
| H-4 | Importante | La gamma 2,2 pone a 0 los canales de entrada 0..14 (RN-3). Degradados suaves, fades de baja intensidad y efectos de brillo bajo (Breath, Twinkle) escalonan o se apagan antes de tiempo. Se acepta en RI-2, pero no hay criterio visual de que siga siendo usable. |
| H-5 | Importante | R4 (no enviar si no cambia) más refresco cada 1000 ms: una tira sin señal por interferencia queda corrupta hasta un segundo. Con dos salidas por RMT, un `show()` omitido en una y no en otra puede desincronizar visualmente la animación. |
| H-6 | Importante | RF-18 y RI-4: el pin 5 por defecto choca con `ws` del micrófono Gledopto. Con la tabla nueva, la configuración de fábrica puede quedar inválida y, por SP-6, la sección entera vuelve a valores por defecto al arrancar. |
| H-7 | Importante | RF-29: el streaming cambia de redondeo y se le suman límite, G6 y R4. LedFx u otro emisor ya corrige gamma; un frame DDP con (100,100,100) y brillo 128 cambia de aspecto respecto a la versión anterior sin posibilidad de volver atrás. |
| H-8 | Importante | RF-11 (R2) exige que la mediana mejore más que la dispersión en un ESP32 con FPU (RI-13). Es probable que no se cumpla, y el criterio queda como fallo del entregable único por una optimización opcional. |
| H-9 | Menor | RF-28 añade una bandera de depuración que congela reloj y semilla. Si se deja activa por error, congela los efectos en producción. |

## 5. Lo que propongo

| P | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1, S-1 | Partir el entregable en dos cortes con UAT propia: corte 1 = E2, E3, RF-28, RF-30, G1–G4, RF-27 y RF-31 (aislados); corte 2 = buffer persistente, gamma, brillo en tabla y transiciones. Cada corte con su etiqueta git para volver atrás. | Medio: dos UAT, dos entradas de CHANGELOG | Punto de retorno y diagnóstico por separado | Se rompe RS-9 (decisión del usuario) |
| P-2 | H-1 | Antes de mover el brillo, una prueba native que compara la fórmula de RN-3 contra una tabla de referencia de 256×256 valores para B y K, y un volcado byte a byte con RF-28 de los 13 efectos de `visual-only` a brillo 30, 120 y 255, guardado como golden en `firmware/test/`. | Medio: 1-2 días | Detecta cambios de aspecto sin mirar la tira | Mantener los golden al cambiar un efecto |
| P-3 | H-2 | Reservar al configurar el máximo del presupuesto (RN-11) como pool fijo por salida y no por `ledCount`, y probar en el DevKit 50 ciclos de reconfiguración seguidos (1500 → 10 → 1500) con `heapMinFreeBytes` registrado. | Bajo-medio | Sin fragmentación y fallo temprano | Algo más de RAM reservada |
| P-4 | H-3 | Limitar los pasos de atenuación por frame a un máximo (por ejemplo 4) y reiniciar el temporizador de estela al reactivar el efecto, tras transición o con la bandera de RF-28. Añadir el caso a UAT-2. | Bajo | La cola no desaparece con un salto de reloj | Una constante más |
| P-5 | H-4 | Mostrar antes de implementar, en la tira real, tres escenas (degradado a brillo 30, Breath, Twinkle) con LUT y sin ella y obtener la aceptación visual del usuario; si no, sustituir la LUT por una con suelo de 1 para canales >0 (`LUT[i]=max(1,…)` para i≥1). | Bajo | Evita apagar canales débiles | Pierde algo de fidelidad gamma |
| P-6 | H-5 | Que el refresco forzado de RN-7 sea de 250 ms en lugar de 1000 ms y que `showCount` se compare entre salidas en UAT-13. | Bajo | Corrupción dura menos de 250 ms | Más `show()` en escenas fijas |
| P-7 | H-6 | Cambiar el pin 5 por defecto de `esp32dev` a uno sin choque con Gledopto, o mantener el micrófono desactivado por defecto, y añadir a UAT-31 el caso «configuración de fábrica arranca sin avisos». | Bajo | La configuración de fábrica es siempre válida | Cambia un pin por defecto (documentar) |
| P-8 | H-6, S-6 | Al arrancar, en lugar de descartar `gpio` entera por una salida inválida, desactivar solo la salida inválida (pin −1) y avisar por Serie y por un campo `warnings` en `/api/v1/state`. | Medio | Se pierde la salida mala, no las demás | Cambia SP-6 (reapertura) |
| P-9 | H-7 | Opción `streamingGamma` en `ddp`/`e131` con valor por defecto `false` y documentar en el CHANGELOG; sin opción nueva si el usuario prefiere no ampliar: al menos probar con un emisor real (LedFx) UAT-29 con brillo 128. | Bajo | Se detecta el cambio con un emisor real | Un campo de API más |
| P-10 | H-8 | Marcar RF-11 como «sin criterio de aprobado»: se mide y se anota, pero no bloquea el entregable. | Nulo | El fallo de una optimización opcional no bloquea | Pierde exigencia |
| P-11 | H-9 | La bandera de RF-28 solo existe si `DUX_DEBUG` está definido en la compilación y se borra al reiniciar. | Bajo | No hay riesgo en producción | Hay que compilar para depurar |

Mi propuesta principal: P-1

## 6. Riesgos sin solución

| R | Gravedad | Riesgo | Por qué no se conoce solución |
|---|---|---|---|
| R-1 | Importante | C3 y S3 reciben los cambios comunes sin prueba en placa (RI-14): un fallo de RAM o de arranque solo lo vería un usuario con esas placas. | No hay placa disponible ni emulador fiable de RMT/heap para C3 y S3; solo compilar. |
| R-2 | Importante | El presupuesto de LEDs se mide una vez en una placa y una versión de WiFi/streaming; otras versiones de `espressif32` o del propio firmware lo invalidan. | No conozco una forma de calcularlo sin medir cada vez; un margen mayor cuesta LEDs utilizables y es decisión del usuario. |

## 7. Lo que cambiaría mi voto

- Un volcado golden (P-2) que demuestre que los 13 efectos no cambian de aspecto en brillo ≥ 120 y solo cambian como dice RN-3 en brillo bajo.
- La medición de 50 reconfiguraciones sin bajada de `heapMinFreeBytes` (P-3).
- La aceptación del usuario de partir en dos cortes (P-1).

## 8. Lo que no sé

- Si los 13 efectos tienen otros accesos al driver que se salten el canvas (solo revisé el análisis, no el código).
- El comportamiento real del heap con WiFi y streaming activos a la vez en el DevKit.
- Cuántos perfiles guardados reales tienen pin 5 con micrófono Gledopto activo.
- Si LedFx envía datos ya corregidos en gamma (supuesto en SP-7).

## 9. Veredicto

Veredicto: a favor con condiciones. Exijo partir el entregable en dos cortes con su UAT (P-1), el golden de la tabla de salida (P-2) y la prueba de 50 reconfiguraciones (P-3).
