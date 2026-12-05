/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/effects/EffectFixed.cpp
 * Last commit: 2c35a63 - 2026-04-28
 * Version: 1.0.0
 * Ultima modificacion: 2026-12-05 19:14 +01:00
 * Funcion: efecto Fixed; dibuja en el buffer las secciones de color fijo.
 * Ultimo cambio: T-15 (RF-8) sin show(); lo llama EffectManager una vez por ciclo.
 */

#include "effects/visual-only/EffectFixed.h"

#include "effects/EffectCanvas1D.h"

bool EffectFixed::supports(uint8_t effectId) const {
  return effectId == EffectRegistry::kEffectFixed;
}

void EffectFixed::renderFrame() {
  CoreState &currentState = state();
  LedDriver &ledDriver = driver();
  const uint32_t scaledBackground = scaleColor(currentState.backgroundColor, currentState.brightness);

  for (uint8_t outputIndex = 0; outputIndex < ledDriver.outputCount(); ++outputIndex) {
    const LedDriverOutputConfig &output = ledDriver.outputConfig(outputIndex);
    if (!output.enabled) {
      continue;
    }

    if (!ledDriver.supportsPerPixelColor(outputIndex) || output.ledCount <= 1) {
      ledDriver.setOutputColor(outputIndex,
                               scaleColor(currentState.primaryColors[outputIndex % 3],
                                          currentState.brightness));
      continue;
    }

    EffectCanvas1D canvas;
    canvas.allocate(output.ledCount);
    canvas.clear(scaledBackground);

    const uint16_t sectionSize = resolveSectionSize(output.ledCount, currentState.sectionCount);
    for (uint16_t pixelIndex = 0; pixelIndex < output.ledCount; ++pixelIndex) {
      uint32_t color = scaledBackground;
      const uint16_t sectionIndex = pixelIndex / sectionSize;
      if (sectionIndex < currentState.sectionCount) {
        color = scaleColor(currentState.primaryColors[sectionIndex % 3], currentState.brightness);
      }
      canvas.setPixel(pixelIndex, color);
    }
    canvas.flushToDriver(ledDriver, outputIndex);
  }
}