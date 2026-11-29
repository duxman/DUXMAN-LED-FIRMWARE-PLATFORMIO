# Comité de decisión · Voz optimista de futuro

- **Tema:** Mejoras del motor de efectos, del driver LED y de la configuración GPIO (`doc/analisis/2026-11-28-efectos-y-gpio.md`)
- **Voz:** optimista
- **Fecha:** 2026-11-28

## 1. Postura en una frase

El buffer lógico persistente y la tabla de salida por canal son los cimientos de los próximos dos años (segmentos, nuevos efectos, RGBW, más placas); conviene construirlos de modo que no los cierren, y no gastar el entregable en lo «deseable» que aún nadie usa.

## 2. Supuestos del análisis que cuestiono

| ID | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | G1 a G4 se implementan «solo para ESP32 clásico» con la macro de placa (SP-1, RN-9). | Si la tabla de pines vive en `#if`, cada placa nueva (C3, S3, C6…) obliga a tocar la lógica de validación. El producto ya compila en tres placas y crecerá. |
| S-2 | El buffer lógico es `uint32_t` 0x00RRGGBB (Glosario). | El byte alto libre es la única puerta a RGBW (E6 queda fuera hoy). Si otro código usa ese byte, volver atrás cuesta mucho. |
| S-3 | G6 son cuatro opciones sueltas (`reverse`, `offset`, `brightness`, `mirror`) y «deja la base» a los segmentos (Fuera de alcance). | Cuatro banderas con su propio código no son una base: son cuatro parches que un segmento tendrá que reescribir. |
| S-4 | R4 compara «los bytes ya procesados» con los del último `show()` (RN-7). | Comparar exige guardar una copia por salida: 3 a 4 B por LED más, justo en el presupuesto de memoria (RN-11, RI-5). |
| S-5 | Un solo entregable con una única UAT (RS-9) para 17 propuestas y 31 RF. | Maximiza lo que se junta y lo que puede retrasarse por lo menos importante. |

## 3. Lo que funciona y conviene conservar

- **Una sola fórmula de salida con orden fijo (RN-3):** espejo, invertir, desplazar, gamma, brillo, límite. Es la costura donde enchufar segmentos, paletas o corrección de color después. Evidencia: RN-3 y RF-10 la definen y la validan byte a byte con el volcado de RF-28.
- **Entorno `native` con Unity (RF-30):** hoy no hay pruebas unitarias (RS-7, `firmware/test/README.md` vacío). Es lo que permite crecer sin miedo.
- **Errores con códigos estables y `warnings` aparte (RF-21, RN-13):** la API puede ganar avisos sin romper a ningún cliente.
- **Diagnóstico medible (RF-28):** `showCount`, volcado y reloj congelado hacen verificables los cambios de rendimiento siguientes.
- **Criterios medibles y sin porcentajes inventados (RF-11, RNF-2):** reconoce que el ESP32 tiene FPU.

## 4. Lo que veo

| ID | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Importante | La tabla de pines por placa se escribiría como código condicional (`#if CONFIG_IDF_TARGET_ESP32`) en vez de como dato. Añadir C3 o S3 después obligará a reescribir la validación (S-1). |
| H-2 | Importante | Las cuatro opciones de G6 se aplicarían cada una en su sitio. Segmentos virtuales, el siguiente paso evidente, tendrían que rehacerlas (S-3). |
| H-3 | Menor | Nada impide que algún efecto o el driver use el byte alto de `uint32_t` del buffer lógico, y entonces RGBW no cabría (S-2). |
| H-4 | Importante | R4 duplica la memoria de salida si se guarda copia del frame y puede dejar menos LEDs en el presupuesto de RN-11 (S-4). |
| H-5 | Importante | Riesgo de construir de más: G6 es «deseable» y RF-28 añade bandera de depuración, reloj congelado y semilla. Viajan en el mismo entregable que lo imprescindible (G1 a G4, E5, E7) y pueden retrasar su UAT (S-5). |
| H-6 | Menor | La gamma es una tabla fija sin un único sitio de construcción; si algún día se pide otra calibración, habrá que tocar el driver. Está fuera de alcance hoy, pero el coste de dejar la puerta es casi cero. |

## 5. Lo que propongo

| ID | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1 | La tabla de RN-9 es una `struct BoardPins` con máscaras (válidos, flash, solo entrada, arranque) y una instancia por placa; la validación lee la instancia. C3 y S3 reciben una instancia «como hoy» (−1..48, sin choques). Sin cambio de comportamiento en esas placas. | Bajo: unas 30 líneas más que el `#if` | Añadir una placa es añadir una fila | Un nivel de indirección |
| P-2 | H-2 | Un único `mapIndex(i, n, reverse, offset, mirror)` en el driver aplica las tres transformaciones geométricas de RN-12 en un solo sitio, probado en `native` (RF-30). El brillo propio entra en la tabla de salida (RN-3). | Bajo: es la misma lógica de RF-22/23/25 en una función | Los segmentos futuros reutilizan la función | Nada |
| P-3 | H-3 | Documentar en el encabezado de `EffectCanvas1D` que el byte alto del píxel está reservado (siempre 0) y añadir una comprobación en `native`: tras cada operación de RF-3 y RF-4 el byte alto es 0. | Muy bajo | RGBW sigue siendo posible | Nada |
| P-4 | H-4 | R4 guarda un hash de 32 bits (CRC32) por salida en lugar de una copia del frame; el refresco forzado de RN-7 cubre una colisión improbable. Se descuenta del presupuesto 4 B por salida, no 4 B por LED. | Bajo | Presupuesto de LEDs intacto | Probabilidad ínfima de colisión, acotada a 1000 ms |
| P-5 | H-5 | En la fase de tareas, ordenar G6 y la bandera de depuración de RF-28 (reloj congelado, semilla, `audioLevel`) como últimas, cada una cortable sin tocar lo anterior; el volcado y `showCount` (lo que RF-10 y RF-13 necesitan) van primero. | Ninguno en código; decisión de orden | Lo imprescindible no espera a lo deseable | G6 puede salir en una versión posterior |
| P-6 | H-6 | Construir la tabla gamma en una función `buildGammaLut(exponent)` llamada con la constante 2,2 al arrancar. Sin opción de usuario ni campo de API. | Muy bajo | Cambiar la calibración es una constante | Nada |

Mi propuesta principal: P-2

## 6. Riesgos sin solución

| ID | Gravedad | Riesgo | Por qué no se conoce solución |
|---|---|---|---|
| R-1 | Importante | Los cambios comunes (efectos, driver, G6, micrófono) llegan a C3 y S3 sin prueba en placa (RS-2, RI-14), y G1 a G4 las dejan con comportamientos distintos a los del ESP32. La divergencia entre placas crece con cada versión. | Sin hardware C3 y S3 no hay prueba real; compilar y probar lógica en `native` no detecta fallos de RMT, memoria o pines propios de esas placas. |

## 7. Lo que cambiaría mi voto

- Una medición en ESP32 DevKit que muestre que el buffer lógico más el hash de R4 supera el presupuesto con configuración máxima: pediría recortar el alcance de R1.
- Que el usuario diga que C3 o S3 son placas de producción y no de compilación: pasaría a exigir G1 a G4 también allí.

## 8. Lo que no sé

- No he abierto `firmware/src/` (leí el análisis, no el código): ignoro si ya existe un punto único de mapeo de índices.
- No sé cuántas instalaciones usan C3 o S3, ni si hay planes de segmentos o RGBW. Lo deduzco de «Fuera de alcance» y del documento de origen.
- No he medido la memoria del buffer lógico ni del hash.

## 9. Veredicto

Veredicto: a favor con condiciones. Exijo que la tabla de pines sea un dato por placa (P-1), que la geometría de G6 pase por una sola función (P-2) y que G6 y la depuración extra vayan al final y sean cortables (P-5).
