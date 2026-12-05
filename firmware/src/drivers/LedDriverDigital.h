/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/drivers/LedDriverDigital.h
 * Last commit: 2c35a63 - 2026-04-28
 * Version: 1.0.0
 * Ultima modificacion: 2026-12-02 14:28 +01:00
 * Funcion: declaracion del backend digital (salidas encendido/apagado por GPIO).
 * Ultimo cambio: T-14 (RF-28) readBusPixel override.
 */

#pragma once

#include "drivers/LedDriver.h"

class LedDriverDigital final : public LedDriver {
public:
  void begin() override;
  const char *backendName() const override;
  bool readBusPixel(uint8_t outputIndex, uint16_t pixelIndex, uint32_t &wrgb) const override;

protected:
  bool showOutput(uint8_t outputIndex) override;

private:
  bool initialized_ = false;
};