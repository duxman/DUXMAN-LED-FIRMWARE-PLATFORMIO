# Medidas de la fase F0 de core/full

Medidas y pendientes vivos de la auditoría F0 de la iniciativa `core/full` (2026-09-16), migrados sin reescribir desde el documento de auditoría F0 de `docs/` (secciones 7, 8 y 9; borrado en la tarea T-03 y recuperable desde el historial de git) el 2026-11-29 (tarea T-02 de `doc/tareas/2026-11-28-efectos-y-gpio.md`). El resto de aquella auditoría es histórico de una fase ya cerrada y no se conserva aquí.

## Baseline de filesystem actual

Medicion local realizada el 2026-09-16 sobre `data/`:

| Medida | Valor |
|---|---:|
| Archivos totales | 28 |
| Bytes totales | 215885 |
| Archivos HTML | 25 |
| Bytes HTML | 175027 |
| Archivos JavaScript | 1 |
| Bytes JavaScript | 5421 |
| Archivos JSON | 2 |
| Bytes JSON | 35437 |

Estos datos son el baseline del contenido fuente. Todavia no existe una imagen LittleFS `core` con la que compararlo.

## Baseline reproducible de firmware

`esp32dev` se compilo correctamente el 2026-09-16 usando la instalacion local de PlatformIO.

| Entorno | Estado | Flash programa | RAM estatica | Uso flash | Uso RAM |
|---|---|---:|---:|---:|---:|
| `esp32dev` | Success | 1308501 bytes | 59980 bytes | 41.6% de 3145728 | 18.3% de 327680 |
| `esp32c3supermini` | Success | 1287182 bytes | 52780 bytes | 40.9% de 3145728 | 16.1% de 327680 |
| `esp32s3` | Success | 1252528 bytes | Pendiente de salida `size` | Pendiente | Pendiente |

Artefactos reproducibles registrados:

| Artefacto | Bytes |
|---|---:|
| `.pio/build/esp32dev/firmware.bin` | 1315072 |
| `.pio/build/esp32c3supermini/firmware.bin` | 1361360 |
| `.pio/build/esp32s3/firmware.bin` | 1252528 |
| `.pio/build/esp32dev/littlefs.bin` | 917504 |

Pendiente:

- [x] Recompilar `esp32dev` con el entorno actual.
- [x] Compilar `esp32c3supermini`.
- [~] Compilar `esp32s3`.
- [x] Generar `littlefs.bin` actual.
- [~] Registrar uso de flash y RAM de cada entorno.

## Incidencia de entorno

El comando `pio` no estaba disponible directamente en el PATH. Se encontro y utilizo la instalacion local:

```text
C:\Users\duxma\.platformio\penv\Scripts\pio.exe
```

Los comandos inicialmente intentados fueron:

```text
pio run -e esp32dev
pio run -e esp32c3supermini
pio run -e esp32s3
```

El modulo tampoco esta instalado en el Python por defecto:

```text
python -m platformio --version
py -m platformio --version
```

Resultado: `No module named platformio`.

## Pendientes vivos

Del criterio de cierre de F0 y de la tabla anterior quedan abiertos:

- [ ] Obtener baseline reproducible de RAM (criterio de cierre F0 del original: «F0 queda en estado `[~]` hasta completar las mediciones de PlatformIO»).
- [ ] Tamaño de compilación de `esp32s3`: falta la salida `size` (RAM estática, uso de flash y uso de RAM).

## Documentos relacionados

- [Plan general core/full](../CORE_FULL_BUILD_PLAN.md)
- [Cómo tomar un baseline](HOW-TO-BASELINE.md)
