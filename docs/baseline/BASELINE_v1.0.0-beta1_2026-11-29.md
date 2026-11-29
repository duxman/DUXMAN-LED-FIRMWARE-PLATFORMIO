# Baseline de metricas de render — DUXMAN-LED-NEXT

> Captura de la fase F0 (tarea T-06 de `doc/tareas/2026-11-28-efectos-y-gpio.md`), hecha a partir de `BASELINE_CAPTURE_TEMPLATE.md`.
> Es la referencia con la que se comparan las mediciones de las entregas (DT-8). Solo vale para 256 LEDs (decision del usuario, 2026-11-29).
> Datos brutos: `logs/baseline.json` (lecturas pegadas por el usuario; sin la direccion MAC en este documento).

## Informacion del build

| Campo | Valor |
|---|---|
| Version firmware | 1.0.0-beta1 (`DUX_FW_VERSION` de `platformio.ini`) |
| Fecha captura | 2026-11-29 |
| Hardware (placa) | ESP32 DevKit — ESP32-D0WD-V3, revision 3, 2 nucleos, 240 MHz, flash 4 MB a 40 MHz |
| LED count (salida 0) | 256 (GPIO 16) |
| LED type | WS2812B, orden GRB |
| CPU freq (MHz) | 240 |
| Build profile | `esp32dev`, compilacion normal (sin `DUX_DEBUG`) |
| Git commit | `b36faff` (unico cambio sin confirmar: una linea en blanco en `platformio.ini`, sin efecto en el build) |
| Alimentacion | Fuente externa; limite de potencia desactivado (`powerLimitEnabled: false`) |

## Resultado de GET /api/v1/hardware

Sin el campo `mac`.

```json
{
  "chipModel": "ESP32-D0WD-V3",
  "chipRevision": 3,
  "cores": 2,
  "cpuFreqMHz": 240,
  "hasWifi": true,
  "hasBluetoothClassic": true,
  "hasBluetoothLe": true,
  "flashSizeBytes": 4194304,
  "flashSizeMb": 4,
  "flashSpeedHz": 40000000
}
```

## Configuracion GPIO durante la captura

```json
{
  "outputs": [{"id": 0, "pin": 16, "ledCount": 256, "ledType": "ws2812b", "colorOrder": "GRB"}],
  "power": {
    "powerLimitEnabled": false, "maxTotalCurrentmA": 2500, "milliAmpsPerLedBase": 60,
    "voltageSagCorrectionEnabled": false, "cableResistanceOhms": 0.100,
    "supplyVoltageNominal": 5.00, "minAcceptableVoltage": 4.50,
    "thermalThrottlingEnabled": false, "temperatureSensorPin": -1,
    "tempThrottleStartC": 50, "tempThrottleMaxC": 70,
    "smartDimmingEnabled": false, "preserveBlueFrequency": true, "priorityMode": 0
  }
}
```

## Procedimiento

Por cada pasada: `POST /api/v1/metrics/reset`, `PATCH /api/v1/state` con el payload de la escena (`test-scenes.json`), lectura de `GET /api/v1/metrics` a los 10 s (t10) y a los 40 s (t40). Orden de las pasadas: lava_flow x3, polar_ice x3, trig_ribbon x3, triple_chase x1, audio_neon_eq x1 (11 pasadas, 22 lecturas).

Sin reinicios durante la medicion: `uptimeMs` crece en todas las lecturas (de 564334 a 999429).

Limites de referencia: RNF-1 (`fps` >= 40, `frameTimeAvgUs` <= 8000, `frameTimeMaxUs` <= 15000) y RNF-4 (`renderStackWords` >= 128). `heapFreeBytes` >= 30000 es el limite de la plantilla.

---

## Escena 1 — lava_flow (`scenes.smooth`)

**Payload aplicado:** `scenes.smooth` de `test-scenes.json` (brillo 120, 3 secciones, velocidad 24, nivel 3).

| Metrica | P1 t10 | P1 t40 | P2 t10 | P2 t40 | P3 t10 | P3 t40 |
|---|---|---|---|---|---|---|
| fps | 38 | 37 | 38 | 38 | 37 | 38 |
| frameTimeAvgUs | 26428 | 26290 | 26267 | 26255 | 26239 | 26244 |
| frameTimeMinUs | 25590 | 25590 | 25593 | 25586 | 25591 | 25581 |
| frameTimeMaxUs | 88567 | 88567 | 35511 | 35524 | 35186 | 35350 |
| frameCount | 383 | 1527 | 386 | 1531 | 389 | 1533 |
| heapFreeBytes | 151772 | 151548 | 151776 | 154256 | 154028 | 153792 |
| heapMinFreeBytes | 151320 | 151320 | 150588 | 150588 | 154028 | 153792 |
| renderStackWords | 2924 | 2924 | 2924 | 2924 | 2924 | 2924 |
| uptimeMs | 564334 | 594444 | 604679 | 634821 | 645125 | 675235 |

**Comparacion con los limites:** INCUMPLE RNF-1 en las 6 lecturas (`fps` 37-38 < 40; `frameTimeAvgUs` 26239-26428 > 8000; `frameTimeMaxUs` 35186-88567 > 15000). CUMPLE RNF-4 (2924 >= 128). Heap libre >= 30000.

**Observaciones:** el `frameTimeMaxUs` de 88567 us de la pasada 1 es la unica lectura muy por encima de las demas (ver observacion general 3).

---

## Escena 2 — polar_ice (`scenes.polar_ice`, nueva)

**Payload aplicado:** `scenes.polar_ice` de `test-scenes.json` (brillo 120, 3 secciones, velocidad 24, nivel 3, colores #FF4D00 #FFD400 #002BFF, fondo #020202).

| Metrica | P1 t10 | P1 t40 | P2 t10 | P2 t40 | P3 t10 | P3 t40 |
|---|---|---|---|---|---|---|
| fps | 33 | 33 | 33 | 33 | 33 | 33 |
| frameTimeAvgUs | 29620 | 29463 | 29427 | 29413 | 29456 | 29405 |
| frameTimeMinUs | 28620 | 28619 | 28626 | 28623 | 28610 | 28610 |
| frameTimeMaxUs | 97486 | 97486 | 41264 | 41264 | 40088 | 40088 |
| frameCount | 344 | 1366 | 345 | 1367 | 344 | 1367 |
| heapFreeBytes | 153568 | 153792 | 153792 | 153792 | 154016 | 154016 |
| heapMinFreeBytes | 153568 | 153568 | 153792 | 153760 | 153792 | 153344 |
| renderStackWords | 2924 | 2924 | 2924 | 2924 | 2924 | 2924 |
| uptimeMs | 685765 | 715878 | 726120 | 756230 | 766453 | 796572 |

**Comparacion con los limites:** INCUMPLE RNF-1 en las 6 lecturas (`fps` 33 < 40; `frameTimeAvgUs` 29405-29620 > 8000; `frameTimeMaxUs` 40088-97486 > 15000). CUMPLE RNF-4 (2924 >= 128). Heap libre >= 30000.

**Observaciones:** pico de 97486 us solo en la pasada 1 (observacion general 3).

---

## Escena 3 — trig_ribbon (`scenes.trig_ribbon`, nueva)

**Payload aplicado:** `scenes.trig_ribbon` de `test-scenes.json` (brillo 170, 4 secciones, velocidad 56, nivel 6, colores #FF0040 #00FF80 #0040FF, fondo #000000).

| Metrica | P1 t10 | P1 t40 | P2 t10 | P2 t40 | P3 t10 | P3 t40 |
|---|---|---|---|---|---|---|
| fps | 31 | 31 | 31 | 31 | 31 | 31 |
| frameTimeAvgUs | 31952 | 31781 | 31930 | 31914 | 31896 | 31933 |
| frameTimeMinUs | 30877 | 30860 | 31098 | 31098 | 31087 | 31071 |
| frameTimeMaxUs | 100624 | 100624 | 43648 | 43648 | 37544 | 42290 |
| frameCount | 320 | 1267 | 316 | 1258 | 318 | 1259 |
| heapFreeBytes | 154016 | 153792 | 153344 | 152236 | 153128 | 152432 |
| heapMinFreeBytes | 153768 | 153768 | 153344 | 152236 | 152236 | 152236 |
| renderStackWords | 2924 | 2924 | 2924 | 2924 | 2924 | 2924 |
| uptimeMs | 807332 | 837423 | 847574 | 877682 | 887921 | 918031 |

**Comparacion con los limites:** INCUMPLE RNF-1 en las 6 lecturas (`fps` 31 < 40; `frameTimeAvgUs` 31781-31952 > 8000; `frameTimeMaxUs` 37544-100624 > 15000). CUMPLE RNF-4 (2924 >= 128). Heap libre >= 30000.

**Observaciones:** pico de 100624 us solo en la pasada 1 (observacion general 3). `trig_ribbon` es un efecto de audio (categoria AUDIO en `EffectRegistry.cpp`); como en audio_neon_eq, no consta si habia microfono conectado (observacion general 4).

---

## Escena 4 — triple_chase (`scenes.show`)

**Payload aplicado:** `scenes.show` de `test-scenes.json` (brillo 170, 4 secciones, velocidad 56, nivel 6).

| Metrica | P1 t10 | P1 t40 |
|---|---|---|
| fps | 128 | 128 |
| frameTimeAvgUs | 7750 | 7749 |
| frameTimeMinUs | 7555 | 7541 |
| frameTimeMaxUs | 7895 | 7907 |
| frameCount | 1304 | 5169 |
| heapFreeBytes | 153344 | 153568 |
| heapMinFreeBytes | 150796 | 150796 |
| renderStackWords | 2924 | 2924 |
| uptimeMs | 928548 | 958657 |

**Comparacion con los limites:** en cifras CUMPLE RNF-1 (`fps` 128 >= 40; `frameTimeAvgUs` 7749-7750 <= 8000; `frameTimeMaxUs` 7895-7907 <= 15000) y RNF-4 (2924 >= 128). **Estas cifras no son comparables** con las demas escenas ni sirven como referencia de cumplimiento (observacion general 1).

**Observaciones:** ver observacion general 1.

---

## Escena 5 — audio_neon_eq (`scenes.aggressive`)

**Payload aplicado:** `scenes.aggressive` de `test-scenes.json` (brillo 220, 6 secciones, velocidad 86, nivel 9).

| Metrica | P1 t10 | P1 t40 |
|---|---|---|
| fps | 37 | 37 |
| frameTimeAvgUs | 26593 | 26560 |
| frameTimeMinUs | 25664 | 25664 |
| frameTimeMaxUs | 38133 | 38133 |
| frameCount | 379 | 1511 |
| heapFreeBytes | 153564 | 153564 |
| heapMinFreeBytes | 151072 | 151072 |
| renderStackWords | 2892 | 2892 |
| uptimeMs | 969309 | 999429 |

**Comparacion con los limites:** INCUMPLE RNF-1 en las 2 lecturas (`fps` 37 < 40; `frameTimeAvgUs` 26560-26593 > 8000; `frameTimeMaxUs` 38133 > 15000). CUMPLE RNF-4 (2892 >= 128). Heap libre >= 30000.

**Observaciones:** no consta si habia microfono conectado (observacion general 4). Es la unica escena con `renderStackWords` distinto (2892 frente a 2924).

---

## Dispersion a los 40 s (puerta de RF-11)

Tres mediciones de `frameTimeAvgUs` en t40 por efecto; dispersion = maximo menos minimo.

| Efecto | P1 | P2 | P3 | Mediana | Dispersion |
|---|---|---|---|---|---|
| lava_flow | 26290 | 26255 | 26244 | 26255 | 46 |
| polar_ice | 29463 | 29413 | 29405 | 29413 | 58 |
| trig_ribbon | 31781 | 31914 | 31933 | 31914 | 152 |

---

## Resumen comparativo

Valores en t40; en las escenas con tres pasadas, la mediana (fps y avg) y el peor valor (max, heap minimo y pila).

| Metrica | lava_flow | polar_ice | trig_ribbon | triple_chase (*) | audio_neon_eq | Limite aceptable |
|---|---|---|---|---|---|---|
| fps avg | 38 | 33 | 31 | 128 | 37 | >= 40 (RNF-1) |
| frameTimeAvgUs | 26255 | 29413 | 31914 | 7749 | 26560 | <= 8000 (RNF-1) |
| frameTimeMaxUs | 88567 | 97486 | 100624 | 7907 | 38133 | <= 15000 (RNF-1) |
| heapFreeBytes (min. de t40) | 151548 | 153792 | 152236 | 153568 | 153564 | >= 30000 |
| renderStackWords | 2924 | 2924 | 2924 | 2924 | 2892 | >= 128 (RNF-4) |

(*) No comparable: observacion general 1.

Sin contar los picos de la pasada 1 (observacion general 3), el peor `frameTimeMaxUs` de las pasadas 2 y 3 es: lava_flow 35524, polar_ice 41264, trig_ribbon 43648; todos siguen por encima de 15000.

## Observaciones generales

1. **triple_chase (128 fps) no es comparable.** `renderTask` (`firmware/src/main.cpp:116`) usa `vTaskDelayUntil` sin descartar el atraso acumulado: tras escenas lentas, el siguiente efecto dibuja sin pausa hasta recuperar el retraso, y las cifras no reflejan un ritmo normal. Hallazgo nuevo; no se corrige en T-06.
2. **~26 ms por cuadro frente a ~7,7 ms de envio.** El envio de 256 LEDs WS2812B dura unos 7,7 ms; un cuadro de unos 26 ms es coherente con el `show()` repetido que corrige T-15. Hipotesis no comprobada (T-12 contara los `show()` por salida).
3. **Pico de la pasada 1.** El `frameTimeMaxUs` de la primera pasada de lava_flow, polar_ice y trig_ribbon (88567, 97486 y 100624 us) es 2-3 veces el de las pasadas 2 y 3; coincide con el cambio de escena. Hipotesis no comprobada.
4. **Microfono.** No consta si habia microfono conectado durante audio_neon_eq (ni durante trig_ribbon, tambien de audio).
5. **Sin reinicios.** `uptimeMs` siempre creciente en las 22 lecturas.

---

## Criterio de cierre F0

- [x] Las 5 escenas capturadas (lava_flow, polar_ice y trig_ribbon con 3 pasadas; triple_chase y audio_neon_eq con 1), lecturas t10 y t40.
- [ ] fps >= 40 en todas las escenas: **no se cumple** (solo triple_chase, no comparable). Se registra tal cual; es el punto de partida.
- [x] heapFreeBytes >= 30000 en todas las escenas.
- [x] renderStackWords >= 128 en todas las escenas.
- [x] Archivo guardado como `docs/baseline/BASELINE_v1.0.0-beta1_2026-11-29.md`.

---

## Historial de capturas

| Version | Fecha | lava_flow fps | polar_ice fps | trig_ribbon fps | triple_chase fps | audio_neon_eq fps | Notas |
|---|---|---|---|---|---|---|---|
| 1.0.0-beta1 | 2026-11-29 | 38 | 33 | 31 | 128 (*) | 37 | ESP32 DevKit, 256 LEDs, commit `b36faff`. (*) no comparable |
