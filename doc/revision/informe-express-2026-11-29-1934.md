# Informe del modo express · 2026-11-29-1934

- **Desde:** 2026-11-29T19:19:11+01:00 · **Hasta:** 2026-11-29T19:34:01+01:00 · **Rama:** `main` · **Base:** `b906df7422`
- **Fin:** límite de seguridad de 100 paradas evitadas
- **Documento de tareas:** `doc/tareas/2026-11-28-efectos-y-gpio.md`
- **Paradas evitadas:** 100 · **Autorizado sin preguntar:** 2 · **Bloqueos:** 5 · **Preguntas evitadas:** 0

## Tareas

| Tarea | Fase | Elegida | Estado en el documento | Pasos comprobados | Título |
|---|---|---|---|---|---|
| T-01 | F0 | sí | en curso | — | Fusionar los documentos históricos en la memoria de decisiones |
| T-02 | F0 | sí | bloqueada: no iniciada: T-12 está en curso y solo se admite una tarea en curso | — | Mover las medidas de la auditoría F0 a baseline |
| T-03 | F0 | — | bloqueada: desarrollo firmware: escala semanal | — | Borrar los tres documentos ya migrados |
| T-04 | F0 | sí | bloqueada: no iniciada: T-12 está en curso y solo se admite una tarea en curso | — | Corregir la documentación obsoleta de docs/ |
| T-05 | F0 | — | bloqueada: desarrollo firmware: escala semanal | — | Actualizar RELEASE_CHECKLIST al estándar de versión |
| T-06 | F0 | — | hecha | — | Capturar el baseline en ESP32 DevKit |
| T-07 | F0 | sí | bloqueada: rojo sin registrar: el arnés no anota la revisión previa de las pruebas lanzada en segundo plano | — | Crear el entorno native con la librería dux_logic |
| T-08 | F0 | — | bloqueada: desarrollo firmware: escala semanal | — | Extraer las operaciones de píxel a la librería |
| T-74 | F0 | sí | hecha | programador | Dejar la matriz de la CI en esp32dev |
| T-09 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Sumar con saturación en addPixel |
| T-10 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Hacer simétrico el blur del lienzo |
| T-11 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Limitar la ganancia reactiva al brillo elegido |
| T-12 | F1 | sí | hecha | programador → Probador funcional | Contar los show() por salida en el driver |
| T-13 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Exponer showCount en las métricas |
| T-14 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Volcar los píxeles de una salida por Serie |
| T-15 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Llamar a show() una sola vez por ciclo |
| T-16 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Guardar el frame sin límite de potencia |
| T-17 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Dibujar la cuarta salida de Audio Spectrum |
| T-18 | F1 | — | descartada: el usuario decidió el 2026-11-29 no corregir esa carrera y solo documentarla | — | Cerrar la carrera del driver en el streaming |
| T-19 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Proteger los buffers del streaming al redimensionarlos |
| T-20 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Publicar el render externo como booleano atómico |
| T-21 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Medir el rendimiento de la entrega 1 |
| T-22 | F1 | — | bloqueada: desarrollo firmware: escala semanal | — | Preparar la liberación de la entrega 1 |
| T-23 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Guardar como referencia las respuestas actuales de la API |
| T-24 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Crear las reglas de pin de la placa en la librería |
| T-25 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Crear las reglas de validación entre secciones |
| T-26 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Separar el parseo de la validación en GpioConfig |
| T-27 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Validar los pines de salida con la tabla de la placa |
| T-28 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Rechazar más de cuatro salidas en ESP32 |
| T-29 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Mover los picos por salida a la base del driver |
| T-30 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Devolver el resultado de configure con vuelta atrás |
| T-31 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Añadir heapLargestBlockBytes a las métricas |
| T-32 | F2 | — | descartada: unida a T-33 (sin verificación propia) | — | Crear el validador de hardware común |
| T-33 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Aplicar el validador en las rutas PATCH de hardware |
| T-34 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Aplicar el validador en config/all, perfiles e importación |
| T-35 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Contar las configuraciones rechazadas |
| T-36 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Medir el tope de LEDs del DevKit |
| T-37 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Rechazar la configuración que supera el presupuesto |
| T-38 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Ajustar el micrófono a las reglas de ESP32 |
| T-39 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Publicar los avisos de arranque en bootWarnings |
| T-40 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Desactivar al arrancar la salida inválida |
| T-41 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Resolver al arrancar los conflictos de hardware |
| T-42 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Adaptar los perfiles de arranque a ESP32 |
| T-43 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Medir el rendimiento de la entrega 2 |
| T-44 | F2 | — | bloqueada: desarrollo firmware: escala semanal | — | Preparar la liberación de la entrega 2 |
| T-45 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Caracterizar el streaming actual con un frame de rampa |
| T-46 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Crear la bandera de escena determinista |
| T-47 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Hacer persistente el buffer lógico del driver |
| T-48 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Convertir el lienzo en vista del buffer lógico |
| T-49 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Quitar las reservas del render |
| T-50 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Crear la tabla de salida en la librería |
| T-51 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Aplicar la tabla de salida con gamma al enviar |
| T-52 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Mezclar la transición dentro de show() |
| T-53 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Aplicar el brillo global solo en la tabla |
| T-54 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Enviar el streaming por la tabla sin gamma |
| T-55 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Crear el paso de estela por tiempo en la librería |
| T-56 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Dar estela persistente a Gradient Meteor |
| T-57 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Dar estela persistente a Scanning Pulse |
| T-58 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Dar estela persistente a Triple Chase |
| T-59 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Capturar el golden de los 13 efectos |
| T-60 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Sacar de los bucles los cálculos fijos del frame |
| T-61 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Medir la puerta de R2 |
| T-62 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Crear las tablas de R2 en la librería |
| T-63 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Sustituir las llamadas trigonométricas por tablas |
| T-64 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Omitir show() cuando el frame no cambia |
| T-65 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Revisar el streaming contra el criterio de RF-1 |
| T-66 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Medir el rendimiento de la entrega 3 |
| T-67 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Preparar la liberación de la entrega 3 |
| T-73 | F3 | — | bloqueada: desarrollo firmware: escala semanal | — | Retirar de la documentación la promesa de FFT |
| T-68 | F4 | — | bloqueada: desarrollo firmware: escala semanal | — | Crear la correspondencia de G6 en la librería |
| T-69 | F4 | — | bloqueada: desarrollo firmware: escala semanal | — | Admitir las opciones por salida en la configuración |
| T-70 | F4 | — | bloqueada: desarrollo firmware: escala semanal | — | Aplicar la geometría de G6 al enviar |
| T-71 | F4 | — | bloqueada: desarrollo firmware: escala semanal | — | Aplicar el brillo propio de cada salida |
| T-72 | F4 | — | bloqueada: desarrollo firmware: escala semanal | — | Preparar la liberación de G6 |

## Flujo seguido

- **Planificación:** completa
- **Reutilizado de antes (no se repitió):** Analista funcional: doc/analisis/2026-11-28-efectos-y-gpio.md; Cuestionador técnico: doc/analisis/2026-11-28-efectos-y-gpio.md, doc/arquitectura/2026-11-28-efectos-y-gpio.md; voces del comité: doc/comite/2026-11-28-efectos-y-gpio/voz-conservador.md, doc/comite/2026-11-28-efectos-y-gpio/voz-negocio.md; Presidente del comité: doc/comite/2026-11-28-efectos-y-gpio/acta-comite.md; Ingeniero de diseño: doc/arquitectura/2026-11-28-efectos-y-gpio.md; Faseador: doc/tareas/2026-11-28-efectos-y-gpio.md; Probador funcional: doc/pruebas/2026-11-29-efectos-y-gpio/plan.md
- **Cierre de F0 (express):** **no se cerró**
- **Cierre de F1 (express):** **no se cerró**

## Para ti: decisiones, fases y push

- Fases que siguen abiertas en el documento (cerrarlas es tuyo si hay UAT o decisiones): F0, F1
- Queda sin commitear:

```
 M .github/instructions/arduino.instructions.md
 M .github/workflows/firmware-build-release.yml
 M CLAUDE.md.antes
 M doc/ESTADO.md
 M doc/pruebas/2026-11-29-efectos-y-gpio/plan.md
 M doc/tareas/2026-11-28-efectos-y-gpio.md
 M doc/tareas/seleccion-express.md
 M firmware/test/test_native_smoke/test_main.cpp
 M platformio.ini
?? doc/comite/2026-11-28-efectos-y-gpio/acta-comite.md
?? pruebas/funcionales/t07-entorno-native/
```
- Commits por subir a `origin/main`: 0
- Cuando lo revises: `git push`

## Archivos cambiados

| Cambio | Archivo |
|---|---|
| modificado | `.github/instructions/arduino.instructions.md` |
| modificado | `.github/workflows/firmware-build-release.yml` |
| modificado | `CLAUDE.md.antes` |
| modificado | `doc/ESTADO.md` |
| modificado | `doc/pruebas/2026-11-29-efectos-y-gpio/plan.md` |
| modificado | `doc/tareas/2026-11-28-efectos-y-gpio.md` |
| modificado | `doc/tareas/seleccion-express.md` |
| modificado | `firmware/test/test_native_smoke/test_main.cpp` |
| modificado | `platformio.ini` |
| nuevo (sin seguimiento) | `doc/comite/2026-11-28-efectos-y-gpio/acta-comite.md` |
| nuevo (sin seguimiento) | `pruebas/funcionales/t07-entorno-native/test_t07_entorno_native.py` |

```
 .github/instructions/arduino.instructions.md  |   1 -
 .github/workflows/firmware-build-release.yml  |   5 +-
 CLAUDE.md.antes                               |   2 +-
 doc/ESTADO.md                                 |  18 ++--
 doc/pruebas/2026-11-29-efectos-y-gpio/plan.md |   2 +
 doc/tareas/2026-11-28-efectos-y-gpio.md       |  73 ++++++++------
 doc/tareas/seleccion-express.md               |  17 ++--
 firmware/test/test_native_smoke/test_main.cpp |  13 ++-
 platformio.ini                                | 134 +++++++++++++-------------
 9 files changed, 151 insertions(+), 114 deletions(-)
```

> **Aviso:** al empezar ya había cambios sin commitear; también salen arriba:

> ` M doc/ESTADO.md`
> ` M doc/tareas/2026-11-28-efectos-y-gpio.md`
> ` M doc/tareas/seleccion-express.md`
> ` M firmware/test/test_native_smoke/test_main.cpp`
> ` M platformio.ini`
> `?? doc/comite/2026-11-28-efectos-y-gpio/acta-comite.md`
> `?? pruebas/funcionales/t07-entorno-native/`

## Commits

Ninguno.

## Decisiones tomadas por defecto (revísalas)

- T-12 va primero, antes que el orden del documento.
- El Probador corrige solo esas cabeceras ahora, antes de registrar el rojo.

## Bloqueos

- Bash: `py -3 tools/gestor_tareas.py criterio doc/tareas/2026-11-28-efectos-y-gpio.md --tarea T-12 --n 1 && py -3 tools/gestor_t` · [arnés · programador-arduino] BLOQUEADO: esa herramienta exige --rol programador-arduino: el rol declarado debe ser el que llama. No busques otra vía: dilo en tu entrega.
- Bash: `git diff -- .github/instructions/arduino.instructions.md CLAUDE.md.antes .github/workflows/firmware-build-release.yml &&` · [arnés · orquestador] BLOQUEADO: esa herramienta exige --rol orquestador: el rol declarado debe ser el que llama. No busques otra vía: dilo en tu entrega.
- Agent: `` · [arnés · probador-funcional] BLOQUEADO: una llamada directa de «probador-funcional» a «programador-arduino» debe indicar en el ENCARGO «canal» con un canal válido (defecto) y su «referencia». No busqu
- Bash: `py -3 tools/gestor_tareas.py estado doc/tareas/2026-11-28-efectos-y-gpio.md --tarea T-01 --estado "en curso"` · [arnés · programador-arduino] BLOQUEADO: esa herramienta exige --rol programador-arduino: el rol declarado debe ser el que llama. No busques otra vía: dilo en tu entrega.
- Read: `C:\Users\duxma\.claude\projects\f--desarrollo-DUXMAN-LED-FIRMWARE-PLATFORMIO\82d8eab4-a41d-4bec-b63f-fbb9310f95f7\tool-r` · [arnés · orquestador] BLOQUEADO: «C:\Users\duxma\.claude\projects\f--desarrollo-DUXMAN-LED-FIRMWARE-PLATFORMIO\82d8eab4-a41d-4bec-b63f-fbb9310f95f7\tool-results\toolu_01A15pE12bkqj7FVZfFnTYes.txt» est

## Autorizado sin preguntar

- Bash: `~/.platformio/penv/Scripts/pio.exe run -e esp32dev 2>&1 | tail -n 25`
- Bash: `command -v pio; command -v platformio; command -v g++`
