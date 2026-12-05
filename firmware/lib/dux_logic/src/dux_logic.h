// Version: 0.1.1
// Ultima modificacion: 2026-12-02 14:28 +01:00
// Funcion: cabecera principal de la libreria local dux_logic (T-07; RF-30, RNF-6; DA-2, DA-12).
// Ultimo cambio: cierre de F0, comentario de la API corregido (acta de verificacion 2026-12-01, #4).
//
// dux_logic reune la logica pura del firmware: calculos sin dependencia de Arduino,
// ESP-IDF, FreeRTOS ni del hardware, para poder compilarla y probarla en el host con
// "pio test -e native" y usarla igual en las placas.
//
// Reglas de la libreria (ficha T-07 de doc/tareas/2026-11-28-efectos-y-gpio.md):
// - Solo incluye <stdint.h>, <stddef.h>, <string.h>, <math.h> y sus propias cabeceras.
// - Compila con el mismo estandar que la placa (-std=gnu++11).
// - Esta cabecera compila sin includes previos y admite inclusiones repetidas.
//
// Esta cabecera no declara API propia ni incluye las demas: cada grupo de operaciones
// tiene su cabecera y se incluye directamente. Hoy expone:
// - PixelOps.h (T-08): suma, borrado, atenuacion, blur, ganancia reactiva y escala de
//   color, en el namespace duxlogic.
// Llegan en tareas posteriores: T-24 reglas de pin, T-50 tabla de salida.

#ifndef DUX_LOGIC_H
#define DUX_LOGIC_H

#include <stddef.h>
#include <stdint.h>

#endif  // DUX_LOGIC_H
