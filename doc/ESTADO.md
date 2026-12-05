<!-- GENERADO por tools/estado.py el 2026-12-02 14:29. No editar: se regenera desde los documentos. -->

# Estado del proyecto

## Dónde estamos

### Tareas: Efectos, driver LED y validación GPIO (tres entregas)

- **Documento:** `doc/tareas/2026-11-28-efectos-y-gpio.md` · cuestionado
- **Fase actual:** F1 · Entrega 1 · Correcciones visibles, diagnóstico y dos carreras del streaming (la del driver se documenta) (4 de 14 tareas hechas)
- **Próxima entrega (UAT):** al cerrar F1 — es la fase actual
- **En marcha:** T-13 · Exponer showCount en las métricas · por verificar
- **En marcha:** T-14 · Volcar los píxeles de una salida por Serie · por verificar
- **En marcha:** T-75 · Quitar la barra del nombre del zip en la CI · por verificar
- **Bloqueada:** T-15 · desarrollo firmware: escala semanal
- **Bloqueada:** T-16 · desarrollo firmware: escala semanal
- **Bloqueada:** T-17 · desarrollo firmware: escala semanal
- **Bloqueada:** T-19 · desarrollo firmware: escala semanal
- **Bloqueada:** T-20 · desarrollo firmware: escala semanal
- **Bloqueada:** T-21 · desarrollo firmware: escala semanal
- **Bloqueada:** T-22 · desarrollo firmware: escala semanal
- **Bloqueada:** T-23 · desarrollo firmware: escala semanal
- **Bloqueada:** T-24 · desarrollo firmware: escala semanal
- **Bloqueada:** T-25 · desarrollo firmware: escala semanal
- **Bloqueada:** T-26 · desarrollo firmware: escala semanal
- **Bloqueada:** T-27 · desarrollo firmware: escala semanal
- **Bloqueada:** T-28 · desarrollo firmware: escala semanal
- **Bloqueada:** T-29 · desarrollo firmware: escala semanal
- **Bloqueada:** T-30 · desarrollo firmware: escala semanal
- **Bloqueada:** T-31 · desarrollo firmware: escala semanal
- **Bloqueada:** T-33 · desarrollo firmware: escala semanal
- **Bloqueada:** T-34 · desarrollo firmware: escala semanal
- **Bloqueada:** T-35 · desarrollo firmware: escala semanal
- **Bloqueada:** T-36 · desarrollo firmware: escala semanal
- **Bloqueada:** T-37 · desarrollo firmware: escala semanal
- **Bloqueada:** T-38 · desarrollo firmware: escala semanal
- **Bloqueada:** T-39 · desarrollo firmware: escala semanal
- **Bloqueada:** T-40 · desarrollo firmware: escala semanal
- **Bloqueada:** T-41 · desarrollo firmware: escala semanal
- **Bloqueada:** T-42 · desarrollo firmware: escala semanal
- **Bloqueada:** T-43 · desarrollo firmware: escala semanal
- **Bloqueada:** T-44 · desarrollo firmware: escala semanal
- **Bloqueada:** T-45 · desarrollo firmware: escala semanal
- **Bloqueada:** T-46 · desarrollo firmware: escala semanal
- **Bloqueada:** T-47 · desarrollo firmware: escala semanal
- **Bloqueada:** T-48 · desarrollo firmware: escala semanal
- **Bloqueada:** T-49 · desarrollo firmware: escala semanal
- **Bloqueada:** T-50 · desarrollo firmware: escala semanal
- **Bloqueada:** T-51 · desarrollo firmware: escala semanal
- **Bloqueada:** T-52 · desarrollo firmware: escala semanal
- **Bloqueada:** T-53 · desarrollo firmware: escala semanal
- **Bloqueada:** T-54 · desarrollo firmware: escala semanal
- **Bloqueada:** T-55 · desarrollo firmware: escala semanal
- **Bloqueada:** T-56 · desarrollo firmware: escala semanal
- **Bloqueada:** T-57 · desarrollo firmware: escala semanal
- **Bloqueada:** T-58 · desarrollo firmware: escala semanal
- **Bloqueada:** T-59 · desarrollo firmware: escala semanal
- **Bloqueada:** T-60 · desarrollo firmware: escala semanal
- **Bloqueada:** T-61 · desarrollo firmware: escala semanal
- **Bloqueada:** T-62 · desarrollo firmware: escala semanal
- **Bloqueada:** T-63 · desarrollo firmware: escala semanal
- **Bloqueada:** T-64 · desarrollo firmware: escala semanal
- **Bloqueada:** T-65 · desarrollo firmware: escala semanal
- **Bloqueada:** T-66 · desarrollo firmware: escala semanal
- **Bloqueada:** T-67 · desarrollo firmware: escala semanal
- **Bloqueada:** T-73 · desarrollo firmware: escala semanal
- **Bloqueada:** T-68 · desarrollo firmware: escala semanal
- **Bloqueada:** T-69 · desarrollo firmware: escala semanal
- **Bloqueada:** T-70 · desarrollo firmware: escala semanal
- **Bloqueada:** T-71 · desarrollo firmware: escala semanal
- **Bloqueada:** T-72 · desarrollo firmware: escala semanal
- **Último hito:** 2026-11-29 · T-06 medida y bloqueo del cierre → siguiente: cerrar T-06 (decide el usuario cómo) y decidir si se desbloquean las tareas que dependen de ella (T-07, T-12).

| Fase | Objetivo | Tareas hechas | Entregable | Estado |
|---|---|---|---|---|
| F0 | Preparar: unificar `docs/`, medir el baseline en ESP32 DevKit, crear el entorno `native`, extraer la lógica de píxel con su caracterización y dejar la matriz de la CI en `esp32dev` | 9/9 | no | cerrada |
| F1 | Entrega 1 · Correcciones visibles, diagnóstico y dos carreras del streaming (la del driver se documenta) | 4/14 | sí | pendiente |
| F2 | Entrega 2 · Validación del ESP32 | 0/21 | sí | pendiente |
| F3 | Entrega 3 · Render interno | 0/24 | sí | pendiente |
| F4 | G6 · Opciones por salida (cortable) | 0/5 | sí | pendiente |

### Selección express · doc/tareas/2026-11-28-efectos-y-gpio.md

- **Documento:** `doc/tareas/seleccion-express.md` · ?
- **Fase actual:** todas las fases cerradas
- **Atención:** el documento tiene 6 error(es); ejecuta `python tools/check_tareas.py doc/tareas/seleccion-express.md`

| Fase | Objetivo | Tareas hechas | Entregable | Estado |
|---|---|---|---|---|

## Última prueba funcional

Efectos, driver LED y validación GPIO · 2026-12-01T11:26:02 · hasta F0 · nivel fase · **apto** · `doc/pruebas/2026-11-29-efectos-y-gpio/resultados-2026-12-01-112602.json`

## Diseño de código existente

| Documento | Estado | Módulos entendidos | Preguntas sin responder |
|---|---|---|---|
| `doc/diseno/firmware-duxman-led.md` | en curso | 11 de 22 | 5 |
