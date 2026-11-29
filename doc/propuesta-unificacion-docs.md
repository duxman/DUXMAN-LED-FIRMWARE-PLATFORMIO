# Propuesta de unificación de `docs/`

- **Autor:** Documentador (inventario de solo lectura, 2026-11-28). Guardado por el Orquestador.
- **Estado:** propuesta, pendiente de la decisión del usuario. No se ha borrado ni movido nada.
- **Base:** firmware 1.0.0-beta1 y el análisis `doc/analisis/2026-11-28-efectos-y-gpio.md`.

## Inventario y propuesta

| Archivo | Vigencia | Referenciado por | Propuesta |
|---|---|---|---|
| `docs/MEMORIA_PROYECTO.md` | Bitácora de decisiones hasta 1.0.0-beta1. Vigente. | README l. 215 | **Unificar** en `doc/decisiones-arquitectura.md`, moviendo las entradas sin reescribirlas, y cambiar el enlace del README. Los pendientes (F3 core/full y la pila OpenAPI) pasan a `doc/ESTADO.md`. |
| `docs/CONTEXT_TRANSFER_FROM_MONOREPO.md` | Histórico. | Nadie | **Unificar** sus decisiones (repositorio de firmware principal, ramas) en `doc/decisiones-arquitectura.md` y después **eliminar**. |
| `docs/CORE_FULL_BUILD_PLAN.md` | F0–F2 cerradas, F3 pospuesta. | MEMORIA, F0_AUDIT | **Conservar** mientras F3 siga pospuesta. La decisión de posponer va a decisiones. Marcar §4.x (formato del error) como no implementado. |
| `docs/CORE_FULL_F0_AUDIT.md` | Medidas de compilación con pendientes (RAM mínima, tamaño de esp32s3). | Plan core/full, diseño | **Unificar** en `docs/baseline/` como registro de medidas y después **eliminar** el original. |
| `docs/IMPLEMENTACION_EFECTOS_WLED_ROADMAP.md` | Métricas reales de F0–F2; F3–F5 pendientes. | CHANGELOG, diseño, análisis | **Conservar**. Es la fuente de las métricas. |
| `docs/baseline/*` | Vivo: lo usan CU-6, RNF-1 y C-10. | Análisis, diseño | **Conservar**. Corregir el ejemplo de la línea 226. |
| `docs/postman/*` | Vigente. | README l. 218 | **Conservar**. Verificar que cubre `/metrics`. |
| `docs/RELEASE_CHECKLIST.md` | Pasos manuales de versión. Choca con `tools/version.py`. | README l. 219 | **Conservar y actualizar** al estándar de versión. |
| `docs/DUXMAN LED — Propuestas de efectos y GPIO.md` | Fuente del análisis aprobado. | Análisis | **Conservar**. Archivar en `doc/analisis/` cuando el análisis cierre. |
| `docs/wiki/*` | Se publica en la wiki de GitHub (`wiki-sync-check.yml`). Versiones obsoletas (v0.6.3-alpha). | README, CHANGELOG | **Conservar**. Corregir las versiones. Reducir `Roadmap.md` a un enlace. Renombrar o borrar un archivo aquí afecta a la wiki pública. |

## Enlaces rotos

- `CHANGELOG.md` enlaza `docs/wiki/Release-History.md` (no existe) y `docs/old/…` (ignorado por git).
- `firmware/config/release-info.json` enlaza `docs/palettes.md` (el archivo es `wiki/Palettes.md`) y `wiki/Development/Sync-Test-Plan.md` (no existe).

## Discrepancias entre la documentación y el código

- `API-v1.md` dice que los valores fuera de rango no producen cambios parciales. Solo se cumple en `/state`: `/config/gpio` los ignora en silencio (`Config.cpp:179-203`).
- `API-v1.md:168` y `FAQ.md:19` dicen que Serial equivale 1:1 a HTTP, pero Serial no devuelve los errores de validación (`ApiService.cpp:267-285`).
- `CORE_FULL_BUILD_PLAN.md:279-290` propone `error:{code,field,message}`, pero se implementó texto plano. RF-21 sigue lo implementado.

## Pendientes fuera del análisis (candidatos a tareas futuras)

- F3 core/full: separación del sistema de archivos, pospuesta por el usuario.
- RAM mínima en el baseline y tamaño de compilación de esp32s3.
- Efectos F3–F5 del roadmap: grouping/spacing, overlays, simulación de audio, presets, reverse/mirror, freeze frame y metadatos por efecto.
- Fases siguientes del roadmap de la wiki: OTA con rollback, segmentos virtuales, editor de presets y sensores.
- Causa y margen reales de la pila en OpenAPI (`dux-control`).
