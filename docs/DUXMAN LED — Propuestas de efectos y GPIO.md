# DUXMAN LED — Propuestas de efectos y GPIO

Nov 24, 2026 · @Duxman

Hay 20 propuestas para el motor de efectos, el driver LED y la configuración de GPIO, todas pendientes de decisión. Marca cada una como Sí o No en la columna Decisión; nada se implementa sin tu visto bueno. Todo sale de leer el código de `main` (commit `e41677b`), sin pruebas en placa.

## Efectos: fallos visuales

Ocho fallos cambian lo que se ve en la tira; E1 y E4 son los que más se notan.

| # | Propuesta | Qué se gana | Esfuerzo | Decisión |
| --- | --- | --- | --- | --- |
| E1 | Canvas persistente por salida: crearlo una vez y no en cada frame (13 efectos) | Vuelven las estelas: hoy `fadeToBlackBy` y `blur` actúan sobre un canvas vacío y solo atenúan | Medio (½–1 día) | Pendiente |
| E2 | Corregir `EffectCanvas1D::addPixel`: limitar a 255 antes de convertir a 8 bits | Donde se cruzan dos luces el píxel deja de oscurecerse (200 + 100 da hoy 44); afecta a Gradient Meteor y Scanning Pulse | Bajo (< 2 h) | Pendiente |
| E3 | Blur simétrico de 3 puntos en `EffectCanvas1D::blur` | La luz deja de desplazarse hacia la derecha al difuminar | Bajo (< 2 h) | Pendiente |
| E4 | Aplicar la corrección gamma, que existe (`applyGamma`) pero no se llama | Colores menos lavados y brillo bajo sin saltos bruscos | Bajo (< 2 h) | Pendiente |
| E5 | `reactiveGain` respeta sus parámetros y nunca supera el brillo elegido | Con música fuerte la tira deja de subir al 100 % cuando el brillo está bajo | Bajo (< 2 h) | Pendiente |
| E6 | Extraer el blanco en tiras RGBW (W = mínimo de R, G, B) | El LED blanco se usa: blancos más limpios y menos consumo | Medio (½–1 día) | Pendiente |
| E7 | Transiciones: guardar el frame sin limitar y un solo `show()` por frame | Sin bajada de brillo durante el cambio de efecto | Medio (½–1 día) | Pendiente |
| E8 | Audio Spectrum con 4 salidas: repartir bandas o repetir en la cuarta | La cuarta salida deja de quedarse apagada | Bajo (< 2 h) | Pendiente |

## Efectos: rendimiento

Cinco cambios reducen el trabajo por píxel; R2 es el que más rinde en el ESP32-C3, que no tiene unidad de coma flotante.

| # | Propuesta | Qué se gana | Esfuerzo | Decisión |
| --- | --- | --- | --- | --- |
| R1 | Un solo camino de píxel: pintar en el buffer persistente y, al hacer `show()`, aplicar una tabla por canal que junte gamma, brillo y límite de potencia | Hoy cada píxel se copia 3 veces, pasa por 3 llamadas virtuales y se limita 2 veces en coma flotante | Alto (> 1 día) | Pendiente |
| R2 | Tablas de seno y aritmética entera en lugar de `sinf`/`powf` por píxel | Lava Flow, Polar Ice, Trig Ribbon y similares, varias veces más rápidos en el C3 | Alto (> 1 día) | Pendiente |
| R3 | Sacar de los bucles los cálculos que no cambian entre píxeles (p. ej. `scaleColorFloat(background)`, que incluye un `powf`) | Menos CPU sin cambiar el resultado visual | Bajo (< 2 h) | Pendiente |
| R4 | Saltar `show()` cuando el frame no ha cambiado (Fijo, Degradado, efectos en pausa) | CPU y RMT libres; menos parpadeo en tiras largas | Medio (½–1 día) | Pendiente |
| R5 | Reservar la memoria al configurar, nunca dentro del render; quitar las comprobaciones de `nullptr` tras `new`, que no sirven en el ESP32 | Sin fragmentación del heap y fallos de memoria detectados al arrancar, no a mitad de un efecto | Medio (½–1 día) | Pendiente |

## GPIO y salidas

Siete propuestas; G1 a G4 evitan configuraciones que hoy se aceptan pero no funcionan o impiden arrancar la placa.

| # | Propuesta | Qué se gana | Esfuerzo | Decisión |
| --- | --- | --- | --- | --- |
| G1 | Validar pines según la placa: rango real, pines de flash (ESP32: 6–11, C3: 12–17, S3: 26–32) y de USB (C3: 18–19, S3: 19–20); en S3 permitir 34–39 como salida | Hoy se acepta −1 a 48 en todas las placas y el S3 rechaza pines válidos | Medio (½–1 día) | Pendiente |
| G2 | Avisar (sin bloquear) de pines de arranque: ESP32 0, 2, 12, 15; C3 2, 8, 9; S3 0, 3, 45, 46 | Evita placas que no arrancan por una tira conectada a un pin de arranque | Bajo (< 2 h) | Pendiente |
| G3 | Detectar choques entre salidas LED, pines I2S del micrófono y sensor de temperatura | Hoy solo se detectan pines repetidos entre salidas LED | Bajo (< 2 h) | Pendiente |
| G4 | Límite de salidas por placa (C3: 2) y presupuesto total de LEDs según la RAM | El C3 deja de aceptar salidas 3 y 4 que no se encienden; sin quedarse sin memoria con 4×1500 LEDs | Medio (½–1 día) | Pendiente |
| G5 | Velocidad por tipo de tira: WS2811 a 400 kHz y método propio para TM1814 | Esas tiras funcionan; hoy todo se envía a 800 kHz | Medio (½–1 día) | Pendiente |
| G6 | Opciones por salida: invertir sentido, desplazamiento de inicio, brillo propio y espejo | Montajes reales (tiras en U, esquinas) sin recablear; base para los segmentos | Alto (> 1 día) | Pendiente |
| G7 | FastLED con varias salidas, o rechazar la configuración con un error claro | Hoy solo pinta la salida cuyo pin coincide con el de compilación, sin avisar | Medio (½–1 día) | Pendiente |

## Dependencias

Algunas propuestas tocan el mismo código; si apruebas una del grupo, conviene hacer el grupo entero de una vez.

- **E1 + R1 + R5:** las tres cambian cómo se guarda y envía el frame. Hechas juntas, E4 (gamma) y E7 (transiciones) salen casi gratis dentro de la tabla de R1.
- **E2 + E3:** dos arreglos pequeños en `EffectCanvas1D.cpp`; se pueden hacer ya, sin esperar al resto.
- **G1 + G2 + G3 + G4:** todas viven en la validación de `Config.cpp`, necesitan una tabla de pines por placa compartida y deberían devolver errores con el mismo formato de la API.
- **G6** se apoya en R1: invertir sentido o desplazar el inicio es trivial cuando todo pasa por un único buffer.
- **R2** es independiente, pero conviene medir antes y después con `/metrics` en un ESP32-C3 para confirmar la ganancia.
