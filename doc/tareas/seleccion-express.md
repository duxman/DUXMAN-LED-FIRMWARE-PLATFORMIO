# Selección express · doc/tareas/2026-11-28-efectos-y-gpio.md

Marca con `[x]` lo que quieres que haga express y escribe `/express hacer`, o elige directamente con
`/express hacer T-01 T-03`, `/express hacer todas` o `/express hacer todas menos T-04`.
Lo que quede sin marcar no se toca. Las tareas ya hechas o descartadas no salen.
<!-- Generado por tools/express.py desde doc/tareas/2026-11-28-efectos-y-gpio.md. Cambia solo las casillas. -->


## F0

- [x] T-01 · Fusionar los documentos históricos en la memoria de decisiones · programador-arduino · depende de: —
- [x] T-02 · Mover las medidas de la auditoría F0 a baseline · programador-arduino · depende de: —
- [x] T-03 · Borrar los tres documentos ya migrados · programador-arduino · depende de: T-01, T-02
- [x] T-04 · Corregir la documentación obsoleta de docs/ · programador-arduino · depende de: —
- [x] T-05 · Actualizar RELEASE_CHECKLIST al estándar de versión · programador-arduino · depende de: —
- [x] T-06 · Capturar el baseline en ESP32 DevKit · programador-arduino · depende de: —
- [x] T-07 · Crear el entorno native con la librería dux_logic · programador-arduino · depende de: T-06
- [x] T-08 · Extraer las operaciones de píxel a la librería · programador-arduino · depende de: T-07

## F1

- [x] T-09 · Sumar con saturación en addPixel · programador-arduino · depende de: T-08
- [x] T-10 · Hacer simétrico el blur del lienzo · programador-arduino · depende de: T-09
- [x] T-11 · Limitar la ganancia reactiva al brillo elegido · programador-arduino · depende de: T-10
- [x] T-12 · Contar los show() por salida en el driver · programador-arduino · depende de: T-06
- [x] T-13 · Exponer showCount en las métricas · programador-arduino · depende de: T-12
- [x] T-14 · Volcar los píxeles de una salida por Serie · programador-arduino · depende de: T-12
- [x] T-15 · Llamar a show() una sola vez por ciclo · programador-arduino · depende de: T-12, T-14
- [x] T-16 · Guardar el frame sin límite de potencia · programador-arduino · depende de: T-14, T-15
- [x] T-17 · Dibujar la cuarta salida de Audio Spectrum · programador-arduino · depende de: T-14, T-15
- [x] T-19 · Proteger los buffers del streaming al redimensionarlos · programador-arduino · depende de: T-06
- [x] T-20 · Publicar el render externo como booleano atómico · programador-arduino · depende de: T-19
- [x] T-21 · Medir el rendimiento de la entrega 1 · programador-arduino · depende de: T-11, T-13, T-16, T-17, T-20
- [x] T-22 · Preparar la liberación de la entrega 1 · programador-arduino · depende de: T-21

## F2

- [x] T-23 · Guardar como referencia las respuestas actuales de la API · programador-arduino · depende de: —
- [x] T-24 · Crear las reglas de pin de la placa en la librería · programador-arduino · depende de: T-07
- [x] T-25 · Crear las reglas de validación entre secciones · programador-arduino · depende de: T-24
- [x] T-26 · Separar el parseo de la validación en GpioConfig · programador-arduino · depende de: T-23
- [x] T-27 · Validar los pines de salida con la tabla de la placa · programador-arduino · depende de: T-24, T-25, T-26
- [x] T-28 · Rechazar más de cuatro salidas en ESP32 · programador-arduino · depende de: T-27
- [x] T-29 · Mover los picos por salida a la base del driver · programador-arduino · depende de: —
- [x] T-30 · Devolver el resultado de configure con vuelta atrás · programador-arduino · depende de: T-29
- [x] T-31 · Añadir heapLargestBlockBytes a las métricas · programador-arduino · depende de: —
- [x] T-33 · Aplicar el validador en las rutas PATCH de hardware · programador-arduino · depende de: T-25, T-26, T-27, T-29, T-30
- [x] T-34 · Aplicar el validador en config/all, perfiles e importación · programador-arduino · depende de: T-33
- [x] T-35 · Contar las configuraciones rechazadas · programador-arduino · depende de: T-34
- [x] T-36 · Medir el tope de LEDs del DevKit · programador-arduino · depende de: T-29, T-30, T-31
- [x] T-37 · Rechazar la configuración que supera el presupuesto · programador-arduino · depende de: T-34, T-36
- [x] T-38 · Ajustar el micrófono a las reglas de ESP32 · programador-arduino · depende de: T-24
- [x] T-39 · Publicar los avisos de arranque en bootWarnings · programador-arduino · depende de: T-07
- [x] T-40 · Desactivar al arrancar la salida inválida · programador-arduino · depende de: T-25, T-27, T-28, T-39
- [x] T-41 · Resolver al arrancar los conflictos de hardware · programador-arduino · depende de: T-33, T-37, T-40
- [x] T-42 · Adaptar los perfiles de arranque a ESP32 · programador-arduino · depende de: T-38, T-39
- [x] T-43 · Medir el rendimiento de la entrega 2 · programador-arduino · depende de: T-35, T-37, T-38, T-41, T-42
- [x] T-44 · Preparar la liberación de la entrega 2 · programador-arduino · depende de: T-43

## F3

- [x] T-45 · Caracterizar el streaming actual con un frame de rampa · programador-arduino · depende de: T-14
- [x] T-46 · Crear la bandera de escena determinista · programador-arduino · depende de: T-14
- [x] T-47 · Hacer persistente el buffer lógico del driver · programador-arduino · depende de: T-45
- [x] T-48 · Convertir el lienzo en vista del buffer lógico · programador-arduino · depende de: T-46, T-47
- [x] T-49 · Quitar las reservas del render · programador-arduino · depende de: T-48
- [x] T-50 · Crear la tabla de salida en la librería · programador-arduino · depende de: T-07
- [x] T-51 · Aplicar la tabla de salida con gamma al enviar · programador-arduino · depende de: T-47, T-50
- [x] T-52 · Mezclar la transición dentro de show() · programador-arduino · depende de: T-49, T-51
- [x] T-53 · Aplicar el brillo global solo en la tabla · programador-arduino · depende de: T-52
- [x] T-54 · Enviar el streaming por la tabla sin gamma · programador-arduino · depende de: T-53
- [x] T-55 · Crear el paso de estela por tiempo en la librería · programador-arduino · depende de: T-08
- [x] T-56 · Dar estela persistente a Gradient Meteor · programador-arduino · depende de: T-48, T-52, T-55
- [x] T-57 · Dar estela persistente a Scanning Pulse · programador-arduino · depende de: T-56
- [x] T-58 · Dar estela persistente a Triple Chase · programador-arduino · depende de: T-57
- [x] T-59 · Capturar el golden de los 13 efectos · programador-arduino · depende de: T-46, T-49, T-54, T-58
- [x] T-60 · Sacar de los bucles los cálculos fijos del frame · programador-arduino · depende de: T-59
- [x] T-61 · Medir la puerta de R2 · programador-arduino · depende de: T-60
- [x] T-62 · Crear las tablas de R2 en la librería · programador-arduino · depende de: T-61
- [x] T-63 · Sustituir las llamadas trigonométricas por tablas · programador-arduino · depende de: T-62
- [x] T-64 · Omitir show() cuando el frame no cambia · programador-arduino · depende de: T-51, T-61
- [x] T-65 · Revisar el streaming contra el criterio de RF-1 · programador-arduino · depende de: T-54
- [x] T-66 · Medir el rendimiento de la entrega 3 · programador-arduino · depende de: T-60, T-63, T-64, T-65
- [x] T-67 · Preparar la liberación de la entrega 3 · programador-arduino · depende de: T-66, T-73
- [x] T-73 · Retirar de la documentación la promesa de FFT · programador-arduino · depende de: —

## F4

- [x] T-68 · Crear la correspondencia de G6 en la librería · programador-arduino · depende de: T-50
- [x] T-69 · Admitir las opciones por salida en la configuración · programador-arduino · depende de: —
- [x] T-70 · Aplicar la geometría de G6 al enviar · programador-arduino · depende de: T-68, T-69
- [x] T-71 · Aplicar el brillo propio de cada salida · programador-arduino · depende de: T-69, T-70
- [x] T-72 · Preparar la liberación de G6 · programador-arduino · depende de: T-71
