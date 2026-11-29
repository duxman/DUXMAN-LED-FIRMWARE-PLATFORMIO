# Voz del comité: Negocio

- **Tema:** Mejoras del motor de efectos, del driver LED y de la configuración GPIO (`doc/analisis/2026-11-28-efectos-y-gpio.md`)
- **Voz:** negocio
- **Fecha:** 2026-11-28

## 1. Postura en una frase

El valor para quien monta y usa la tira está en un tercio del análisis (efectos que se ven bien y pines que no dejan quemar una configuración); el resto es coste interno que no debe retrasar ese valor ni arriesgar tiras que hoy funcionan.

## 2. Supuestos del análisis que cuestiono

| ID | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | RS-9: un solo entregable con una única UAT al final de 31 requisitos. | Ningún usuario ve valor hasta el último requisito; un fallo en R2 o G6 retiene correcciones que ya valen (E2, E3, E5, E7). |
| S-2 | Las 17 propuestas valen lo mismo y se cierran todas. | El análisis marca 6 como imprescindibles, 19 como importantes y 5 como deseables, pero las entrega juntas. |
| S-3 | Aplicar gamma a todos sin opción es una mejora para quien ya tiene perfiles guardados. | RI-2 admite que todos los perfiles cambian de aspecto y los canales 0..14 salen a 0. Para el usuario es un cambio visible que no pidió. |
| S-4 | Que al arrancar una sección inválida vuelva a valores por defecto (SP-6) es aceptable. | Tras actualizar el firmware, una tira que hoy funciona puede quedarse sin su configuración `gpio` entera, por una regla nueva (presupuesto). |

## 3. Lo que funciona y conviene conservar

- Cada RF tiene criterio de aceptación medible y cada UAT dice su «resultado en fallo» (secciones RF y UAT): el usuario puede decir sí o no sin interpretar.
- «Fuera de alcance» deja fuera G5, G7, E6, C3/S3 en G1–G4 y gamma configurable (decisión del 2026-11-28): evita pagar por lo que nadie usa en la placa probada.
- El formato de errores de la API no cambia (RS-4, RF-21): los integradores no tienen que reescribir sus clientes.
- G1–G4 solo en ESP32 clásico limita el riesgo a la placa que se prueba (RS-2).
- RF-16 y RF-18 (pines de solo entrada y choques LED/micrófono) evitan configuraciones que nunca pueden funcionar: es valor real y directo.

## 4. Lo que veo

| ID | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Importante | Una sola entrega y una sola UAT de 31 escenarios (RS-9): el valor llega todo o nada, y la sesión final con el usuario es muy larga. |
| H-2 | Importante | R2 (RF-11, RNF-2) tiene beneficio dudoso: el ESP32 tiene FPU (RI-13), el criterio no fija porcentaje y puede terminar sin mejora medible, tras tocar tres efectos con tolerancia ±2. |
| H-3 | Importante | La gamma (RF-5) hace que todos los perfiles existentes se vean más oscuros en brillo bajo (RI-2), sin opción de volver atrás, y el análisis solo prevé una nota en el CHANGELOG. |
| H-4 | Importante | El presupuesto de LEDs (RF-20) puede rechazar configuraciones que hoy funcionan, y al arrancar con una tira ya guardada (RF-31) se pierde toda la sección `gpio`: el usuario ve la tira apagada tras actualizar. |
| H-5 | Menor | G6 (RF-22..RF-26, «deseable») viaja en el mismo entregable que lo imprescindible y depende de R1; es la parte con menos demanda declarada. |

## 5. Lo que propongo

| ID | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1, H-5 | Partir en tres entregas, cada una con su versión SemVer y una UAT corta: A) correcciones visibles (RF-3, RF-4, RF-6, RF-7, RF-8, RF-9, RF-5) más entorno native y diagnóstico mínimo; B) validación ESP32 (RF-15..RF-21, RF-27, RF-31); C) render interno (RF-1, RF-2, RF-10..RF-14, RF-29) y después G6 (RF-22..RF-26). | Medio: reabre RS-9 y el orden de RI-1; sin trabajo nuevo, solo 3 UAT en lugar de 1 | Valor antes, fallos aislados, G6 sin bloquear nada | Una UAT única más simple de agendar |
| P-2 | H-2 | Puerta para R2: hacer R3 y medir `frameTimeAvgUs`; hacer R2 solo si alguno de los tres efectos supera `frameTimeAvgUs` ≤ 8000 µs (RNF-1) o si R3 mejora menos que la dispersión medida. | Bajo: una medición ya prevista en RF-11 | Evita tocar tres efectos sin ganancia | Puede no hacerse R2 |
| P-3 | H-3 | Antes de cerrar RF-5, comparar en UAT-5, lado a lado, el perfil real del usuario con y sin gamma a brillo 30, 120 y 255. Si no acepta lo que ve, la tabla se sustituye por una con LUT[1]=1 (sin cortar a 0 los canales bajos) manteniendo el exponente 2,2 para el resto. | Bajo: una tabla alternativa de 256 bytes | El usuario decide mirando, no leyendo RI-2 | Una tabla no exacta a 2,2 en el extremo bajo |
| P-4 | H-4 | Medir primero el tope de LEDs (RN-11) y contrastarlo con los `ledCount` reales que el usuario declare. El presupuesto rechaza en PATCH, pero al arrancar con una configuración guardada que solo incumple el presupuesto se conserva la sección `gpio` y se avisa por Serie, sin rechazar. | Bajo-medio: una excepción en la validación de arranque (RN-10, RF-31) | Ninguna tira que hoy funciona queda apagada tras actualizar | Un arranque puede quedar con heap bajo; se vigila con `heapFreeBytes` |

Mi propuesta principal: P-1

## 6. Riesgos sin solución

| ID | Gravedad | Riesgo | Por qué no se conoce solución |
|---|---|---|---|
| R-1 | Importante | Usuarios de ESP32-C3 y ESP32-S3 reciben gamma, brillo en tabla y G6 sin prueba en placa (RI-14, RS-2). | Sin placa para probar no hay forma de comprobar lo que ven; compilar y la prueba native solo cubren lógica. |
| R-2 | Menor | «Se ven como están pensados» es un juicio visual; la UAT depende de la vista del usuario ese día. | No conozco una métrica objetiva que sustituya al ojo para estelas y degradados. |

## 7. Lo que cambiaría mi voto

- Que el usuario confirme que solo él usa el firmware y acepta una UAT única de unas 31 comprobaciones: P-1 pasaría a conveniente, no necesario.
- Que la medición de R3 muestre ya `frameTimeAvgUs` fuera de RNF-1 en los tres efectos: P-2 deja de hacer falta.
- Que el usuario declare que usa tiras de 4 × 1500 LEDs: cambiaría el tope y la gravedad de H-4.

## 8. Lo que no sé

- Cuántas personas usan hoy el firmware y con qué placas (si hay usuarios de C3 o S3).
- Cuántos LEDs por salida usan de verdad.
- Si G6 fue pedido por alguien o es una mejora anticipada.
- Si el streaming DDP/E1.31 lo usa alguien más que el propio usuario (RF-29).

## 9. Veredicto

Veredicto: a favor con condiciones. Exige partir la entrega en tramos con valor propio (P-1), poner puerta a R2 (P-2) y que ninguna tira guardada que hoy funciona quede sin configuración `gpio` al actualizar (P-4).
