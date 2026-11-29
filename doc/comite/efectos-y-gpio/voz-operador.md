# Voz operador

- **Tema:** Mejoras del motor de efectos, del driver LED y de la configuración GPIO (`doc/analisis/2026-11-28-efectos-y-gpio.md`)
- **Voz:** operador
- **Fecha:** 2026-11-28

## 1. Postura en una frase

El análisis añade mucho diagnóstico para el mantenedor que mide, pero casi nada para quien recibe el fallo un lunes: un choque de pines o una configuración rechazada al arrancar deja la placa sin tira y sin forma de recuperarla que no sea reflashear.

## 2. Supuestos del análisis que cuestiono

| S-n | Supuesto | Por qué lo cuestiono |
|---|---|---|
| S-1 | SP-6 / RN-10: al arrancar, una sección inválida «vuelve a sus valores por defecto con aviso por Serie» es un comportamiento aceptable. | Quien opera una placa montada no tiene la Serie conectada. Con RF-15 a RF-20 más estrictos, una configuración guardada antes puede dejar de validar tras actualizar el firmware (RI-3) y la tira se apaga o cambia de pin sin que nadie lo vea. |
| S-2 | RF-28 (volcado por Serie, bandera de reloj congelado) basta como observabilidad. | Es una herramienta de laboratorio. No hay nada que el operador consulte por red para saber qué se rechazó al arrancar. |
| S-3 | RI-7 / RN-7: el refresco de 1000 ms cubre la corrupción de una tira sin `show()`. | Una tira corrompida se ve durante hasta 1 s en cada ocurrencia, y es frecuente en montajes con ruido. Es un cambio de comportamiento del producto no pedido por quien lo mantiene. |
| S-4 | RS-9: un solo entregable con una única UAT final. | Un cambio que toca los 22 efectos, el driver, la validación de GPIO y el arranque en un único despliegue no tiene vuelta atrás parcial. |

## 3. Lo que funciona y conviene conservar

- El formato de errores `{"ok":false,"error":"<código>"}` con HTTP 400 y sin cambios parciales (RS-4, RF-21): es diagnosticable desde cualquier cliente. Evidencia: `docs/wiki/API-v1.md`.
- `/api/v1/metrics` con `heapMinFreeBytes`, `renderStackWords` y el baseline en `HOW-TO-BASELINE.md`: ya hay un criterio de salud medible (RNF-1, RNF-3, RNF-4). Evidencia: `RenderMetricsService.cpp`.
- Los avisos aparte en `warnings` (SP-5) sin romper el contrato de error.
- El perfil que no valida se rechaza en lugar de aplicarse a medias (fila Arranque del AS-IS).

## 4. Lo que veo

| H-n | Gravedad | Hallazgo |
|---|---|---|
| H-1 | Crítico | Tras actualizar el firmware, una sección `gpio` guardada puede dejar de validar (pin de solo entrada, choque LED/micrófono, presupuesto). Vuelve a valores por defecto sin que lo vea nadie; solo hay aviso por Serie (RN-10, RI-3). Sin Serie, el operador solo ve una tira apagada o en otro pin. |
| H-2 | Crítico | No hay vía de recuperación: en `firmware/src` solo existen dos `ESP.restart()` (`ApiService.cpp:506`, `:1792`) y ningún reinicio de configuración de fábrica ni modo seguro. Un `/config.json` con pines que producen un fallo de arranque o un cuelgue de render solo se arregla reflasheando. |
| H-3 | Importante | Los avisos de arranque (RF-31, RN-10) solo van por Serie. `warnings` (SP-5) solo existe en la respuesta de un PATCH, no en un estado consultable después. |
| H-4 | Importante | RF-28 da `showCount` y el volcado, pero no un contador de configuraciones rechazadas ni de secciones restauradas por defecto al arrancar. Las causas del lunes por la mañana no quedan visibles. |
| H-5 | Importante | Un único despliegue (RS-9) que cambia gamma, brillo, ganancia reactiva y redondeo del streaming a la vez: todas las escenas guardadas cambian de aspecto (RI-2). Si algo sale mal no se distingue qué cambio lo causó. |
| H-6 | Importante | RNF-5 solo mide 10 minutos. Una fuga lenta del buffer lógico o del frame de transición, que ahora se reservan al configurar y se reconfiguran con `ledCount` variable (bus con máximo histórico), aparece a las horas o tras muchos PATCH. |
| H-7 | Menor | RS-5 anota los cambios de comportamiento en el CHANGELOG, pero el operador de una instalación existente no lo lee antes de actualizar. |

## 5. Lo que propongo

| P-n | Resuelve | Propuesta | Coste | Gana | Pierde |
|---|---|---|---|---|---|
| P-1 | H-1, H-3, H-4 | Guardar en memoria los avisos de arranque (sección restaurada, perfil descartado, choque cedido) y devolverlos en `GET /api/v1/status` en un campo `bootWarnings` (lista de códigos RN-13). Además, contador `configRejectedCount` en `/metrics`. | Bajo-medio: una lista corta de strings y dos campos en la respuesta y el OpenAPI. | El operador ve por la red qué se restauró y por qué. | Unos cientos de bytes de RAM. |
| P-2 | H-2 | Recuperación mínima: una orden por Serie y un endpoint `POST /api/v1/gpio/reset` que restauren solo la sección `gpio` a valores por defecto; y si el arranque anterior no llegó a render estable (contador en NVS con el reset reason de watchdog), arrancar con `gpio` por defecto y dejarlo en `bootWarnings`. | Medio: contador en NVS, rama de arranque y un endpoint. Probar en placa con un pin inválido guardado. | Un pin mal guardado no exige reflashear. | Complejidad en `StorageService`; una decisión nueva que el análisis no pedía (ver Lo que no sé). |
| P-3 | H-5, H-7 | Fasear los cambios de salida visibles (gamma y brillo en tabla, ganancia reactiva, redondeo del streaming) en versiones separadas dentro de un mismo análisis, cada una con su entrada de CHANGELOG, y una nota en `bootWarnings` o en `/status` con la versión de esquema de configuración. | Medio: RS-9 se relaja; más ciclos de UAT. | Se aísla qué cambio rompió qué y se puede hacer rollback parcial. | Más trabajo de verificación y calendario. |
| P-4 | H-6 | Añadir al baseline una medición de 60 minutos con 50 ciclos de `PATCH /gpio` cambiando `ledCount` (1500 a 10 a 1500) y exigir `heapMinFreeBytes` estable (±2048 B). | Bajo: es un script de `tools/` y tiempo de placa. | Detecta fugas lentas y fragmentación antes de entregar. | Una hora de banco de pruebas por entregable. |
| P-5 | S-3 | Hacer configurable el refresco de RN-7 (`refreshMs`, por defecto 1000, 0 = cada frame) solo como constante de compilación o clave de `gpio`. | Bajo. | El integrador con ruido eléctrico puede volver al comportamiento de hoy. | Un parámetro más que documentar. |

Mi propuesta principal: P-1

## 6. Riesgos sin solución

| R-n | Gravedad | Riesgo | Por qué no se conoce solución |
|---|---|---|---|
| R-1 | Importante | Una placa remota sin Serie, con `gpio` restaurado a por defecto tras una actualización, enciende un pin que el montaje no usa (por ejemplo 5 en `esp32dev`), y el montaje real no responde hasta que alguien intervenga. | P-1 informa y P-2 permite resetear, pero no sé evitar que la placa arranque con una configuración distinta de la montada; no conozco un modo de preguntar al operador antes del primer render sin red. |
| R-2 | Menor | La corrupción de tira por ruido no se corrige hasta el siguiente refresco de RN-7 (hasta 1 s), y el firmware no puede saber que está corrupta. | El bus NeoPixel es unidireccional, sin lectura de vuelta. |

## 7. Lo que cambiaría mi voto

- Una decisión del usuario de que P-1 y P-2 entran en alcance o de que un reset de `gpio` ya existe por otra vía que no he encontrado: pasaría a «a favor».
- Una medición de P-4 que muestre `heapMinFreeBytes` estable tras 50 reconfiguraciones.

## 8. Lo que no sé

- Si existe otro medio de reinicio de configuración (botón físico, portal) fuera de `firmware/src`: solo busqué `factory`, `reset` y `restart` en el código fuente.
- Cuántas placas hay en campo y si alguna no tiene Serie accesible.
- Qué hace `WatchdogService` hoy ante un cuelgue de render y si puede aprovecharse para P-2.
- Si el `esp_reset_reason` es accesible desde el arranque en este toolchain.

## 9. Veredicto

Veredicto: a favor con condiciones. Exige que se incorporen P-1 (avisos de arranque consultables por red) y una vía de recuperación de `gpio` sin reflashear (P-2) antes de dejar que las validaciones de RF-15 a RF-20 invaliden configuraciones ya guardadas.
