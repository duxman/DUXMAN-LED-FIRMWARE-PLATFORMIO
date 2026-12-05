# DUXMAN-LED-FIRMWARE-PLATFORMIO

Bienvenido a la documentacion tecnica del firmware ESP32 DUXMAN-LED (v1.0.0-beta1).

## Contenido

- [Arquitectura general](./Architecture)
- [API REST v1](./API-v1)
- [Esquema de configuracion](./Configuration-Schema)
- [Compatibilidad de sincronizacion](./Sync-Compatibility)
- [Roadmap y evolucion](./Roadmap)
- [Perfiles GPIO](./GPIO-Profiles)
- [Paletas de color](./Palettes)
- [Actualizacion OTA](./OTA)
- [Preguntas frecuentes](./FAQ)

## Repositorios

| Proyecto | Repositorio |
|---|---|
| Firmware (este) | https://github.com/duxman/DUXMAN-LED-FIRMWARE-PLATFORMIO |
| Android App | https://github.com/duxman/DUXMAN-LED-ANDROID-APP |
| Mockup Python | https://github.com/duxman/DUXMAN-LED-MOCKUP-PYTHON |
| Monorepo historico | https://github.com/duxman/DUXMAN-LED-NEXT (deprecado) |

## Inicio rapido

```powershell
# Compilar para ESP32 DevKit (unico entorno activo hoy)
pio run -e esp32dev

# Flash
pio run -e esp32dev -t upload

# Pruebas unitarias de la logica sin placa (en el PC)
pio test -e native
```

> **Temporalmente desactivados:** `esp32c3supermini` y `esp32s3` (y sus variantes) estan comentados en `platformio.ini`; los releases no publican binarios de C3 ni S3. Para usarlos hay que reactivar su `[env:...]` (decision RNF-6/PQ-6 en `doc/decisiones-arquitectura.md` del repositorio).

Para detalles de hardware, configuracion y API consulta las secciones de esta wiki.
