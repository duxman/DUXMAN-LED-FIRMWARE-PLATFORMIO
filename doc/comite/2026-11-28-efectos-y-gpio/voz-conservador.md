# Voz del comité: conservador

- **Tema:** Mejoras del motor de efectos, del driver LED y de la configuración GPIO (`doc/analisis/2026-11-28-efectos-y-gpio.md`)
- **Voz:** conservador
- **Fecha:** 2026-11-28

## 1. Postura en una frase

Hay un núcleo pequeño y barato (E2, E3, E5, E8, G1–G4, micrófono) que conviene hacer ya; el resto (buffer persistente, tabla de salida con brillo movido, R2, R4, G6, diagnóstico) cambia la ruta del píxel de los 22 efectos por ganancias no demostradas.

## 2. Supuestos del análisis que cuestiono

| ID | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | Un solo entregable con una sola UAT (RS-9) es manejable para 31 RF, tamaño L. | El grupo E1/R1/R5/E4/E7 toca los 22 efectos, el driver y el streaming a la vez (RI-1, RI-11). Un fallo en cualquiera bloquea toda la entrega, incluidas las correcciones triviales. |
| S-2 | R1/R5 (buffer lógico persistente) hace falta para tener estelas (RF-1, RF-2). | La causa real de los «LEDs fijos» del roadmap no está verificada (RI-9). Se rediseña la ruta del píxel sin haber demostrado que el canvas por frame sea el problema de CPU o de memoria: el baseline de RS-8 ni siquiera dice la placa. |
| S-3 | La gamma 2,2 aplicada a todo es una mejora (RF-5). | Los canales 0..14 salen a 0 y todos los perfiles guardados cambian de aspecto (RI-2). Es un cambio visible para todo usuario existente, sin opción de desactivarlo (SP-3). |
| S-4 | G6 (invertir, desplazar, brillo propio, espejo) cabe en este entregable. | Son cuatro opciones nuevas de API, perfiles y persistencia, marcadas «deseable» y pedidas por nadie con un caso concreto; el propio análisis dice que el usuario quiere «el cambio más pequeño que resuelva entera cada propuesta». |
| S-5 | R2 (tablas de seno en tres efectos) mejorará el tiempo de frame. | El análisis admite que el ESP32 tiene FPU y que la ganancia puede no superar la dispersión (RI-13). Un criterio sin porcentaje puede darse por «cumplido» o por fallido a voluntad. |

## 3. Lo que funciona y conviene conservar

- **El formato de error de la API** (`{"ok":false,"error":"<código>"}`, HTTP 400, sin cambios parciales; RS-4): el análisis lo respeta en RF-21 y no lo cambia. Evidencia: AS-IS «Errores de la API» y `docs/wiki/API-v1.md`.
- **El arranque tolerante** (sección inválida vuelve a valores por defecto con aviso, `StorageService.cpp:152-178`): se mantiene (SP-6, RF-31). No romperlo.
- **`EffectEngine::blur1D` y `applyGamma`** ya existen y son correctos: E3 solo pide igualar `EffectCanvas1D::blur` a un núcleo ya probado (RN-2), reutilización, no invención.
- **El alcance recortado a ESP32 para G1–G4** y la exclusión de G5, G7, E6, C3/S3 reducen superficie de riesgo.
- **El baseline en `HOW-TO-BASELINE.md`** y las 38 pruebas de `tools/test-api.py`: son la red que hay hoy.

## 4. Lo que veo

| ID | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Crítico | Mover el brillo a la tabla de salida (RF-10) obliga a editar 22 efectos (30 apariciones de `s.brightness`) y `SyncService`, y cambia de sitio la gamma respecto al brillo. Es un cambio de comportamiento global sin prueba automática previa (RI-6). |
| H-2 | Importante | RF-1/RF-2/RF-14 (buffer persistente, canvas como vista, sin `new` en render) reescriben el modelo de render. Solo 3 efectos usan estela, y los 3 vacían el canvas cada frame. La necesidad real es arreglar 3 efectos. |
| H-3 | Importante | R4 (no enviar `show()` si el frame no cambió) exige comparar bytes por salida, un buffer extra (RN-11 lo cuenta en el presupuesto) y un refresco forzado a 1000 ms. Añade estado y casos límite para ahorrar un `show()`. |
| H-4 | Importante | RF-28 (contador, volcado por Serie, reloj congelado, semilla fija, `audioLevel` fijo) es infraestructura de pruebas nueva dentro del firmware de producción, tocando el motor de tiempo y los efectos con azar. |
| H-5 | Importante | Dar de alta el entorno `native` con Unity (RF-30) en un proyecto sin pruebas unitarias, con código mezclado con Arduino, puede exigir separar lógica para poder compilarla en host. Ese coste no está estimado. |
| H-6 | Importante | La gamma (RF-5) sin opción rompe el aspecto de perfiles existentes (RI-2). |
| H-7 | Menor | RF-29 cambia el redondeo del streaming de «hacia abajo» a «al más cercano»: cambio visible mínimo pero real, para un caso que hoy funciona. |
| H-8 | Menor | Doble modulación reactiva mantenida (RF-6, PA-16) con solo un tope: se conserva una rareza heredada en vez de simplificarla. Aceptable, pero que se anote. |

## 5. Lo que propongo

| ID | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | S-1, H-1, H-2 | Partir en dos entregables. **Entregable A (bajo riesgo, local):** E2 (`addPixel` saturado, 1 función), E3 (`blur` simétrico, 1 función), E5 (`reactiveGain` respeta `min`/`max` y tope 1 en `scaleColor`/`scaleColorFloat`), E8 (cuarta salida de Audio Spectrum), RF-15..RF-21, RF-27 y RF-31 (validación ESP32, micrófono, perfil Gledopto solo en ESP32). **Entregable B (pospuesto hasta tener medidas):** buffer persistente, tabla de salida, R2, R4, G6. | Bajo para A: cambios dentro de 4–5 archivos (`EffectCanvas1D`, `EffectEngine`, `Config.cpp`, `EffectAudioSpectrum`, `ApiService` para códigos). B queda fuera. | Entrega rápida de las correcciones de bugs y de la validación de pines, que son los únicos «imprescindible» del análisis. Una UAT corta. | Estelas persistentes, gamma, ahorro de CPU y G6 se retrasan. |
| P-2 | H-2 | Arreglar las estelas **dentro de los 3 efectos**: cada uno guarda su propio buffer de estela (reservado en `begin`, tamaño `ledCount`), con la atenuación por tiempo de RN-15 y `max(fondo, estela)`. No se toca el resto de efectos ni el driver. | Medio-bajo: 3 archivos, un array por efecto reservado fuera de `renderFrame`. | Resuelve RF-2 sin cambiar la ruta del píxel de los otros 19 efectos. Cumple RN-15 y la condición de los «píxeles fijos». | El buffer no es compartido; se repite el patrón tres veces. |
| P-3 | H-7, H-6, S-3 | Si hay gamma, aplicarla en `show()` del driver con la tabla existente y **sin tocar el brillo de los efectos** (que siga aplicado por cada efecto y por `scaleRgb`); o bien no activarla hasta tener una comprobación visual en la tira. El criterio de RF-5 se cumple igual. | Bajo: una llamada en la ruta de salida, sin tocar efectos. | Evita H-1. Reversible con una línea. | El brillo queda aplicado antes de la gamma (valores bajos algo distintos a lo previsto en RN-3). Hay que reescribir RN-3 y RF-10. |
| P-4 | H-4, H-5 | Mantener solo `showCount` por salida en `/metrics` (un contador, sin Serie ni semilla) y las pruebas `native` únicamente para lo que ya es función pura (`addPixel`, `blur`, `reactiveGain`, tabla de pines, choques). Dejar fuera la bandera de reloj congelado. | Bajo-medio: un contador y un entorno `native` acotado. | Las pruebas existen sin tocar el motor de tiempo. | RF-12 y RF-28 pierden su criterio «bytes idénticos»; la R3 se verifica por baseline, no byte a byte. |
| P-5 | S-4, S-5, H-3 | Posponer G6, R2 y R4 hasta que el baseline de ESP32 DevKit (RS-8) demuestre que `frameTimeAvgUs` o el número de `show()` es un problema real frente a RNF-1 (≤ 8000 µs). | Cero ahora. | Evita estado y API nuevos sin demanda. | No hay mejora de CPU ni opciones por salida en esta entrega. |
| P-6 | H-8 | Mantener la doble modulación como está (cambio mínimo) y fijarla con una prueba `native` de `scaleColor` y `scaleColorFloat`: con `audioLevel` 0..255 y los factores ×1,35 de Stellar Twinkle, Bouncing Physics y Trig Ribbon, la ganancia total es ≤ 1. Anotar la doble modulación en el CHANGELOG como comportamiento heredado. | Bajo: una prueba de unos 20 casos sobre dos funciones puras. | La rareza queda acotada por un test y no puede volver a superar el brillo elegido. | No se simplifica la doble modulación. |

Mi propuesta principal: P-1

## 6. Riesgos sin solución

| ID | Gravedad | Riesgo | Por qué no se conoce solución |
|---|---|---|---|
| R-1 | Importante | La gamma 2,2 hará que perfiles guardados se vean distintos, y no hay forma de saber cuáles quedan feos hasta verlos en una tira. | No conozco una prueba automática de «aspecto aceptable»; solo la UAT con el usuario. Sin opción de desactivarla (SP-3), no hay vía de retroceso por configuración. |
| R-2 | Importante | C3 y S3 reciben cambios comunes de efectos y driver que solo se compilan (RI-14). | No tengo forma de detectar un fallo específico de esas placas sin hardware. |

## 7. Lo que cambiaría mi voto

- Un baseline en ESP32 DevKit que muestre `frameTimeAvgUs` cerca de 8000 µs, o `heapFreeBytes` cerca de 30000 B, con los efectos actuales: justificaría R1/R2/R4.
- Una prueba de que el canvas por frame causa los «LEDs fijos» o el consumo de heap: justificaría RF-1.
- Una estimación escrita del coste de separar la lógica para `native`.

## 8. Lo que no sé

- Cuánto cuesta realmente el entorno `native` con el código actual (mezclado con Arduino).
- Si el `heapFreeBytes` actual deja margen para el buffer extra de R4 y el frame de transición con 4 × 1500 LEDs.
- Si el comportamiento de tres efectos con estela cambia con RN-15 más allá de lo que el roadmap registró.
- No he abierto el código de los 22 efectos; solo he contado coincidencias de `fadeToBlackBy`, `blur`, `reactiveGain` y `applyGamma` en 7 archivos.

## 9. Veredicto

Veredicto: a favor con condiciones. Exijo partir el entregable (P-1) y que lo que cambia la ruta del píxel de los 22 efectos (RF-1, RF-10, R2, R4, G6) solo entre con una medida de baseline que lo justifique y con UAT propia; sin eso, estoy en contra de la parte B.
