/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/effects/EffectBlinkFixed.cpp
 * Last commit: 2c35a63 - 2026-04-28
 * Version: 1.0.0
 * Ultima modificacion: 2026-12-05 19:14 +01:00
 * Funcion: efecto Blink Fixed; alterna en el buffer las secciones de color fijo y el fondo.
 * Ultimo cambio: T-15 (RF-8) sin los dos show(); lo llama EffectManager una vez por ciclo.
 */

#include "effects/visual-only/EffectBlinkFixed.h"

#include "effects/EffectCanvas1D.h"

bool EffectBlinkFixed::supports(uint8_t effectId) const {
  return effectId == EffectRegistry::kEffectBlinkFixed;
}

void EffectBlinkFixed::renderFrame() {
  const unsigned long now = normalizedTimeMs();
  if (lastToggleAtMs_ == 0) {
    lastToggleAtMs_ = now;
  } else if (now - lastToggleAtMs_ >= effectIntervalMs(state().effectSpeed)) {
    visible_ = !visible_;
    lastToggleAtMs_ = now;
  }

  CoreState &currentState = state();
  LedDriver &ledDriver = driver();
  const uint32_t scaledBackground = scaleColor(currentState.backgroundColor, currentState.brightness);
  if (!visible_) {
    for (uint8_t outputIndex = 0; outputIndex < ledDriver.outputCount(); ++outputIndex) {
      const LedDriverOutputConfig &output = ledDriver.outputConfig(outputIndex);
      if (!output.enabled) {
        continue;
      }

      if (!ledDriver.supportsPerPixelColor(outputIndex) || output.ledCount <= 1) {
        ledDriver.setOutputColor(outputIndex, scaledBackground);
        continue;
      }

      EffectCanvas1D canvas;
      canvas.allocate(output.ledCount);
      canvas.clear(scaledBackground);
      canvas.flushToDriver(ledDriver, outputIndex);
    }
    return;
  }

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
    for (uint8_t sectionIndex = 0; sectionIndex < currentState.sectionCount; ++sectionIndex) {
      const uint16_t sectionStart = static_cast<uint16_t>(sectionIndex) * sectionSize;
      if (sectionStart >= output.ledCount) {
        break;
      }

      const uint16_t sectionEnd = min<uint16_t>(output.ledCount, sectionStart + sectionSize);
      const uint32_t sectionColor = scaleColor(currentState.primaryColors[sectionIndex % 3],
                                               currentState.brightness);
      for (uint16_t pixelIndex = sectionStart; pixelIndex < sectionEnd; ++pixelIndex) {
        canvas.setPixel(pixelIndex, sectionColor);
      }
    }
    canvas.flushToDriver(ledDriver, outputIndex);
  }
}
