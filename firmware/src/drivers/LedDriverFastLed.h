/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/drivers/LedDriverFastLed.h
 * Last commit: 2c35a63 - 2026-04-28
 * Version: 1.0.0
 * Ultima modificacion: 2026-12-02 14:28 +01:00
 * Funcion: declaracion del backend FastLED (una sola salida, la del pin DUX_LED_PIN).
 * Ultimo cambio: T-14 (RF-28) readBusPixel override.
 */

#pragma once

#include "drivers/LedDriver.h"

class LedDriverFastLed final : public LedDriver {
public:
  void begin() override;
  const char *backendName() const override;
  void setOutputColor(uint8_t outputIndex, uint32_t color) override;
  void setPixelColor(uint8_t outputIndex, uint16_t pixelIndex, uint32_t color) override;
  bool readBusPixel(uint8_t outputIndex, uint16_t pixelIndex, uint32_t &wrgb) const override;

protected:
  bool showOutput(uint8_t outputIndex) override;

private:
  uint8_t activeOutputIndex_ = 0xFF;
  uint16_t activeLedCount_ = 0;
  bool initialized_ = false;
};