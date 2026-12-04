# Actualización OTA

Desde esta versión el firmware y la web (LittleFS) se pueden actualizar por WiFi, sin cable USB, desde la página `/update` o con la API `POST /api/v1/system/update`.

## Tabla de particiones

OTA necesita dos huecos de firmware. La tabla `partitions_ota_4mb.csv` sustituye a `huge_app.csv` en las tres placas (flash de 4 MB):

| Partición | Tipo | Tamaño | Uso |
| --- | --- | --- | --- |
| `nvs` | data/nvs | 20 KB | Ajustes del sistema (WiFi del IDF) |
| `otadata` | data/ota | 8 KB | Qué hueco arranca |
| `app0` | app/ota_0 | 1,625 MB | Firmware (hueco A) |
| `app1` | app/ota_1 | 1,625 MB | Firmware (hueco B) |
| `spiffs` | data/spiffs | 640 KB | LittleFS: web y configuración |
| `coredump` | data/coredump | 64 KB | Volcado tras un fallo |

El firmware ocupa hoy entre 1,25 y 1,36 MB según la placa, un 77–84 % del hueco. La web ocupa unos 290 KB del LittleFS.

## Migración desde una placa con `huge_app` (una sola vez, por USB)

Cambiar la tabla de particiones solo se puede hacer por USB, y **borra LittleFS**: la configuración (red, GPIO, micrófono, sync), los perfiles, las paletas de usuario y el estado guardado.

1. Guarda la configuración: `GET /api/v1/config/all` y guarda la respuesta en un fichero. Si tienes perfiles o paletas propios, guarda también `GET /api/v1/profiles` y `GET /api/v1/palettes`.
2. Graba por USB el firmware y la web:
   ```
   pio run -e esp32dev -t upload
   pio run -e esp32dev -t uploadfs
   ```
   (cambia `esp32dev` por tu placa). `upload` escribe también el bootloader, la tabla nueva y `otadata`.
3. La placa arranca en modo AP (`duxman-led-01-ap`, 192.168.4.1) con la configuración por defecto.
4. Repón la configuración con `POST /api/v1/config/all` y el JSON guardado en el paso 1.

A partir de aquí las actualizaciones ya pueden ser por OTA.

## Actualizar por OTA

Desde el navegador: abre `http://<ip-de-la-placa>/update` (o **Versión → Actualizar firmware (OTA)**), elige qué actualizar y el fichero `.bin`. La placa apaga las tiras mientras escribe y se reinicia sola al terminar.

Con `curl`:

```
curl -F "file=@.pio/build/esp32dev/firmware.bin" "http://192.168.4.1/api/v1/system/update?target=firmware"
curl -F "file=@.pio/build/esp32dev/littlefs.bin" "http://192.168.4.1/api/v1/system/update?target=filesystem"
```

`littlefs.bin` se genera con `pio run -e <placa> -t buildfs`. Las releases de GitHub incluyen `firmware.bin` y `littlefs.bin` de cada placa.

**Orden recomendado:** primero el firmware y después la web, porque la web nueva puede usar rutas de la API que solo tiene el firmware nuevo.

### Qué pasa durante la actualización

- El render se detiene y las tiras se apagan; el audio y las escrituras en flash quedan en pausa.
- **Firmware:** se escribe en el hueco que no está en uso. `Update` comprueba la imagen (cabecera, checksum y SHA-256) antes de cambiar el hueco de arranque; si no es válida, la placa sigue con el firmware actual.
- **Web (filesystem):** se reescribe toda la partición LittleFS. Antes se copian a RAM los ficheros del usuario (`/config.json`, `/state.json`, `/profiles.json`, `/startup-profile.json`, `/effects-persistence.json`, `/user-palettes.json`, hasta 48 KB) y se reponen en la imagen nueva antes de reiniciar.
- Si la subida falla a medias, la placa no se reinicia. Si el filesystem quedó dañado, se formatea, se repone la configuración y la web se sirve desde la copia embebida en el firmware; `/update` sigue disponible para volver a subir `littlefs.bin`.

### Validación y vuelta atrás (rollback)

Una imagen nueva se marca como válida tras **60 segundos** funcionando. Si el bootloader tiene el rollback activado y la placa se reinicia antes (cuelgue o watchdog), vuelve sola al firmware anterior. Mientras la imagen está pendiente de validar no se admite otra actualización de firmware (`pending_verify`).

`GET /api/v1/system/update` indica en `rollbackSupported` si el bootloader de esta compilación lo tiene activado. Con el bootloader de serie de arduino-esp32 puede no estarlo: en ese caso la imagen se verifica igualmente antes de arrancar, pero un firmware que arranque y se cuelgue habría que recuperarlo por USB.

## API

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/system/update` | Estado: `phase` (`idle`, `running`, `success`, `error`), bytes escritos, último error, particiones activa, siguiente y de ficheros, `pendingVerify`, `rollbackSupported` |
| POST | `/api/v1/system/update?target=firmware\|filesystem` | Subida `multipart/form-data`, campo `file`. Responde y reinicia la placa |
| GET | `/update` | Página de actualización embebida en el firmware |

Por puerto serie: `GET /api/v1/system/update`.

Códigos de error:

| Código | HTTP | Significado |
| --- | --- | --- |
| `no_file` | 400 | La petición no traía fichero |
| `invalid_target` | 400 | `target` no es `firmware` ni `filesystem` |
| `invalid_firmware_image` | 400 | El fichero no empieza como una imagen ESP32 (¿has subido `littlefs.bin` como firmware?) |
| `image_too_large` | 400 | El fichero no cabe en el hueco |
| `empty_file` | 400 | Fichero vacío |
| `update_in_progress` | 409 | Ya hay una actualización en curso |
| `pending_verify` | 409 | El firmware actual aún no está validado; espera 60 s |
| `no_update_partition` | 409 | La placa tiene una tabla sin OTA: haz la migración por USB |
| `update_begin_failed`, `update_write_failed`, `update_end_failed`, `update_aborted`, `update_incomplete` | 500 | Fallo al escribir o verificar; `detail` trae el motivo de `Update` |

## Seguridad

La API no tiene autenticación (decisión del 2026-11-24): cualquier equipo de la red de la placa puede subir firmware. Úsalo en una red de confianza.
