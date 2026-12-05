# Release Checklist (2 minutos)

Esta checklist minimiza errores al publicar nuevas versiones y garantiza trazabilidad.
Sigue el estandar «Version y fecha del producto» de
`.github/instructions/proceso-comun.instructions.md`: SemVer 2.0.0 y fecha ISO 8601
(`AAAA-MM-DD`), con un unico origen (`.agentes/version.json`) y `tools/version.py`.

## 1) Preparar version

Sitios declarados en `.agentes/version.json` (si el archivo declara otros, manda el archivo):

- `platformio.ini` (`DUX_FW_VERSION` y `DUX_FW_DATE`, tambien las lineas comentadas de C3 y S3)
- `firmware/config/release-info.json` (`version` y `buildDate`)
- `firmware/src/core/BuildProfile.h` (`DUX_FW_VERSION` y `DUX_FW_DATE`)

Ninguno de esos sitios se edita a mano: los cambia `tools/version.py`, en este orden.

- [ ] Simular: `python.exe tools/version.py --nivel patch` (o `minor`/`major`) y revisar el cambio propuesto.
- [ ] Aplicar: `python.exe tools/version.py --nivel patch --write`.
      Si hay desfase previo entre sitios (`--nivel` se niega), usar `--set X.Y.Z`:
      `python.exe tools/version.py --set X.Y.Z` (simular) y `python.exe tools/version.py --set X.Y.Z --write`.
- [ ] Escribir la entrada del CHANGELOG (paso 2): `version.py` no la escribe.
- [ ] Comprobar: `python.exe tools/version.py --check` (falla si los sitios no coinciden o si falta la entrada del CHANGELOG).
- [ ] La version de `README.md` no esta declarada en `.agentes/version.json`: se revisa a mano.
      La insignia (linea 3) escribe cada guion de la version doblado (`1.0.0--beta1`).

## 2) Actualizar changelog

- [ ] Mover cambios relevantes desde `Unreleased` a una nueva seccion versionada.
- [ ] Crear cabecera con formato exacto `## [X.Y.Z] - AAAA-MM-DD`, por ejemplo:

```markdown
## [1.0.0-beta.2] - 2026-12-01
```

- [ ] Incluir al menos: `Added`, `Changed`, `Fixed` (si aplica).
- [ ] Confirmar que la seccion de version coincide con el tag a publicar (sin prefijo `v`).

## 3) Commit y push

- [ ] `git add platformio.ini firmware/config/release-info.json firmware/src/core/BuildProfile.h CHANGELOG.md`
      (y `README.md` solo si cambia).
- [ ] `git commit -m "release: prepare vX.Y.Z"`
- [ ] `git push origin main`: lo hace el usuario (el agente no hace `git push`).
- [ ] Comprobar en verde el job `build` del workflow lanzado por ese `push` a `main` antes de crear la etiqueta.

## 4) Crear tag de release

Lo hace el usuario: la etiqueta, su `push` y el workflow que lanza.

- [ ] `git tag -a vX.Y.Z -m "vX.Y.Z"`
- [ ] `git push origin vX.Y.Z`

## 5) Verificar GitHub Actions

- [ ] Workflow esperado: `.github/workflows/firmware-build-release.yml`
- [ ] Job `build` en verde para `esp32dev` (unico entorno activo de la matriz).
      `esp32c3supermini` y `esp32s3` se reponen en la matriz, y en esta lista, cuando se reactive
      su `[env:...]` en `platformio.ini` (PQ-6, T-74).
- [ ] Job `release` en verde.

## 6) Verificar assets de release

- [ ] Existe 1 zip (`duxman-esp32dev-<version>.zip`) en la release; uno mas por cada entorno que se reactive.
- [ ] Existe `SHA256SUMS.txt`.
- [ ] El cuerpo de la release coincide con la seccion de `CHANGELOG.md`.

## 7) Post-release rapido

- [ ] Crear nueva seccion `Unreleased` para ciclo siguiente (si se vacio).
- [ ] Comunicar version publicada al equipo.
