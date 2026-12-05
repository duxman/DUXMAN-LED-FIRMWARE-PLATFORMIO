// Version: 1.0.0
// Ultima modificacion: 2026-12-02 14:28 +01:00
// Funcion: interfaz de la referencia de caracterizacion de T-08 (no es codigo del firmware).

#ifndef PIXELOPS_REFERENCIA_H
#define PIXELOPS_REFERENCIA_H

#include <stdint.h>

namespace duxlogic {
uint32_t addPixel(uint32_t base, uint32_t color);
void clear(uint32_t *pixels, uint16_t count, uint32_t color);
void fadeToBlackBy(uint32_t *pixels, uint16_t count, uint8_t fadeAmount);
void blur(uint32_t *pixels, uint16_t count, uint8_t blurAmount);
float reactiveGain(bool reactiveToAudio, uint8_t audioLevel, float minGain, float maxGain);
uint32_t scaleColor(uint32_t color, uint8_t brightness, bool reactiveToAudio, uint8_t audioLevel);
uint32_t scaleColorFloat(uint32_t color, float gain, bool reactiveToAudio, uint8_t audioLevel);
}  // namespace duxlogic

#endif  // PIXELOPS_REFERENCIA_H
