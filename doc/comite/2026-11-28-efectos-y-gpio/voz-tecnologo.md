# Comité de decisión · Voz tecnólogo

- **Tema:** Mejoras del motor de efectos, del driver LED y de la configuración GPIO (`doc/analisis/2026-11-28-efectos-y-gpio.md`)
- **Voz:** tecnólogo
- **Fecha:** 2026-11-28

## 1. Postura en una frase

La arquitectura de salida (buffer lógico persistente, una sola tabla por canal, un `show()` por ciclo) es la correcta y merece hacerse bien, pero el análisis no cierra la concurrencia del buffer con el streaming y la fragmentación del heap, y ahí es donde esto puede fallar en placa.

## 2. Supuestos del análisis que cuestiono

| S-n | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | Reservar el buffer lógico «al configurar» (RF-1, RF-14) es seguro porque ya hay un mutex que protege la reconfiguración. | El streaming (`SyncService::renderExternalFrame`) escribe en el driver bajo `frameMutex_` y no bajo el mutex de CoreState, y llama a `ledDriver.show()` después de soltarlo (`SyncService.cpp:168-223`). La API reconfigura bajo el mutex de CoreState (diseño D-1). Con un buffer persistente que se libera y se reserva de nuevo, ese cruce pasa de «píxeles al azar» a escritura fuera de rango. |
| S-2 | `heapFreeBytes` ≥ 30000 B (RF-20, RNF-3) basta como criterio de memoria. | El fallo real de un buffer de 6 KB en un ESP32 con Wi-Fi y servidor web es no encontrar un bloque contiguo, aunque quede memoria total. Eso lo mide `heap_caps_get_largest_free_block`, que no está en las métricas. |
| S-3 | Gamma 8 bit → 8 bit y brillo después, en 8 bit (RN-3), es una calidad aceptable. | El propio RN-3 admite que las entradas 0..14 dan 0 y que a brillo 30 quedan unos 30 niveles por canal. Es una pérdida de resolución en los tonos oscuros, que es donde un LED se nota más. |
| S-4 | Un solo entregable con una UAT al final (RS-9) es manejable con 17 propuestas. | Técnicamente, RF-1/RF-10/RF-14/RF-5/RF-7 y el brillo de 22 efectos forman un bloque que cambia la ruta del píxel entera. Si se rompe, no hay punto de regreso intermedio comprobado en placa. |

## 3. Lo que funciona y conviene conservar

- **Un solo camino y una tabla por canal (RF-10, RN-3):** hoy el límite se aplica en dos sitios (`LedDriver::setPixelColor` y `LedDriverNeoPixelBus::setPixelColor`, AS-IS «Ruta del píxel»). Juntar gamma, brillo y límite en una LUT por salida es lo correcto: 256 bytes por salida y cero coma flotante por píxel.
- **Separar dos caminos de salida, efectos y streaming (RF-10, RF-29):** evita doble gamma y doble brillo; lo dice con la fórmula exacta.
- **La estela con `max(fondo, estela)` y atenuación por tiempo (RN-15):** quita la dependencia de los fps y es determinista.
- **RF-12 antes de RF-11 y diagnóstico RF-28 primero (RI-1):** medir antes de optimizar. Es el orden técnicamente honesto.
- **No tocar C3 y S3 en G1–G4 (Fuera de alcance):** evita inventar tablas de pines que no se pueden probar.

## 4. Lo que veo

| H-n | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Crítico | Carrera entre el streaming y la reconfiguración: el streaming escribe y hace `show()` sin el mutex de CoreState (`SyncService.cpp:184-223`) y el análisis hace persistente y reasignable el buffer. Una reconfiguración por API o perfil durante un frame DDP puede escribir sobre memoria liberada. |
| H-2 | Importante | RF-14 rechaza con `insufficient_memory` si falla la reserva, pero el criterio de memoria no mide el mayor bloque libre. La reserva puede fallar con 60 KB libres, o peor, pasar y dejar el heap tan fragmentado que falle la siguiente (UAT-20 lo roza, pero solo mira `heapFreeBytes`). |
| H-3 | Importante | R4 (RF-13) exige comparar el frame con el último enviado. Si se guarda una copia, es otro buffer de 4 B/px por salida que RN-11 cuenta solo «si existe», sin decir cuál. El bus (NeoPixelBus) ya retiene el último frame pero tras `show()` es el mismo buffer que se va a sobrescribir. |
| H-4 | Importante | La gamma a 8 bit y el brillo después recortan los tonos oscuros (RN-3: entradas 0..14 salen a 0). Todos los perfiles guardados cambian de aspecto (RI-2) y a brillo bajo habrá bandas visibles en degradados. |
| H-5 | Importante | La tabla por canal depende de brillo global, brillo propio y escala de límite: tres valores que cambian en momentos distintos (API, térmico, audio). Si cada cambio no reconstruye la LUT bajo el mismo mutex del render, un frame sale con una tabla a medias. |
| H-6 | Menor | RF-2 exige «≤ 60 pasos» calculado con fade 24, pero `fade = 24 − 6·levelNorm` baja a 18 con nivel máximo. Con fade 18 la cola de 255 tarda unos 55 pasos por cálculo propio; el margen es estrecho y el criterio de Triple Chase habla de escenas sin fijar el nivel. |
| H-7 | Menor | RF-30 supone que `pio test -e native` compila los efectos y `EffectCanvas1D` en el PC. Si esos archivos incluyen `Arduino.h`, FastLED o NeoPixelBus, no compilan en nativo sin simulación. |

## 5. Lo que propongo

| P-n | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1 | Hacer que el buffer lógico y la tabla pertenezcan al driver y que `renderExternalFrame` y la reconfiguración tomen el mismo mutex del driver (`frameMutex_` o uno nuevo del driver) también para `show()`. La reconfiguración reasigna el buffer solo con ese mutex tomado, y el streaming comprueba un contador de generación de configuración antes de escribir. Añadir en RF-1 el criterio: reconfigurar durante un flujo DDP de 30 s no produce reinicios. | Medio: un mutex y un contador; revisar los dos sitios de `show()` | Cierra la carrera real | Hasta 2 ms más de espera en el streaming al reconfigurar |
| P-2 | H-2 | Añadir `heapLargestBlockBytes` a `/metrics` (por `heap_caps_get_largest_free_block`) y exigir en RF-20 y RNF-3 que sea ≥ el mayor buffer individual más 8 KB tras UAT-20. Reservar los buffers de una salida con capacidad `max(ledCount, pico)` para no reasignar al subir y bajar `ledCount`. | Bajo: una métrica y una condición | Mide el fallo real | Un campo más en la API (RS-6) |
| P-3 | H-3 | Detectar el frame sin cambios con un hash de 32 bits (FNV-1a o CRC32) calculado en la misma pasada que copia al bus, guardando solo el hash por salida. Un choque de hash retrasa un cambio como máximo 1000 ms por el refresco de RN-7. Anotarlo en RN-11 como 0 bytes por píxel. | Bajo | Sin tercer buffer | Falso «sin cambios» con probabilidad ~2⁻³² por frame, acotada por RN-7 |
| P-4 | H-4 | Mantener la decisión PA-5 = A, pero calcular la tabla en 16 bits internos: `LUT16[c]` (0..65535) y `salida = (LUT16[c]·B·K) >> n` con redondeo, de modo que la entrada 8..14 no se pierda a 0 a brillo alto. Dejar el dithering temporal como mejora fuera de este entregable. Medir con un degradado a brillo 30 y 120. | Bajo (misma tabla, valores mayores; 512 B por salida) | Más detalle en oscuros sin dithering | Cambia la fórmula byte a byte de RN-3; el análisis tendría que reabrirla |
| P-5 | H-5 | Una función única `rebuildOutputTable(salida)` que se invoca desde el render al inicio de cada frame cuando cambia una «versión de tabla» (suma de B, K, escala de límite), todo bajo el mutex de CoreState que el render ya tiene. Prohibir reconstruirla desde otras tareas. | Bajo | Una sola ruta, sin tablas a medias | Una comprobación por frame |
| P-6 | H-6, H-7 | Extraer la lógica pura a un archivo sin dependencias del framework (`PixelMath.h`: suma saturada, blur, atenuación de estela, LUT, tabla de pines, choques) y probar en `native` solo eso; probar con un barrido exhaustivo V 0..255 para cada fade de 18 a 24 que la cola llega a 0 en ≤ 60 pasos. Lo que dependa del hardware se queda en UAT en placa. | Medio: separar archivos | Pruebas reales y rápidas; fija H-6 con números | Algo de reorganización de código en `effects/` |

Mi propuesta principal: P-1

## 6. Riesgos sin solución

| R-n | Gravedad | Riesgo | Por qué no se conoce solución |
|---|---|---|---|
| R-1 | Importante | Cambios comunes (E, R, G6, micrófono) en C3 y S3 que solo compilan (RI-14): un fallo de RMT, de RAM o de coma flotante sin FPU en C3 no se vería. | Sin placa no hay prueba posible. Compilar y probar la lógica en native no cubre el comportamiento del periférico. Solo lo resolvería tener una placa C3 o S3, que el usuario descarta. |

## 7. Lo que cambiaría mi voto

- Que `renderExternalFrame` y la reconfiguración ya compartan un mutex que cubra también `show()`: la urgencia de H-1 baja a Menor.
- Que una medición en DevKit con 4 × 1500 LEDs y Wi-Fi activo deje `heapLargestBlockBytes` holgado: H-2 baja a Menor.
- Que el usuario acepte los tonos oscuros tal cual (H-4): P-4 no se hace.

## 8. Lo que no sé

- Si los efectos y `EffectCanvas1D` compilan en nativo sin dependencias de Arduino (no lo comprobé).
- Si el usuario tiene un compilador nativo instalado (`gcc`) para `pio test -e native`.
- Cuánto heap ocupan realmente NeoPixelBus por RMT y el servidor web con 4 salidas; solo se sabe el baseline de ≈ 157 KB.
- Si algún efecto usa `s.brightness` para decisiones además de escalar (por ejemplo umbrales); solo vi las 17 líneas de asignación en `effects/`, no cada uso posterior.
- No leí el código de `LedDriverNeoPixelBus` línea a línea; el recuento de copias del bus sale del análisis.

## 9. Veredicto

Veredicto: a favor con condiciones. Exijo P-1 (carrera con el streaming cerrada con un criterio de aceptación) y P-2 (mayor bloque libre medido) para no estar en contra.
