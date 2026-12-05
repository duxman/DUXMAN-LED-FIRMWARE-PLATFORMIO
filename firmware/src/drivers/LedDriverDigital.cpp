/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/drivers/LedDriverDigital.cpp
 * Last commit: 2c35a63 - 2026-04-28
 * Version: 1.0.0
 * Ultima modificacion: 2026-12-02 14:28 +01:00
 * Funcion: backend digital: escribe HIGH o LOW en el GPIO de cada salida digital.
 * Ultimo cambio: T-14 (RF-28) readBusPixel devuelve el nivel enviado (blanco o 0).
 */

#include "drivers/LedDriverDigital.h"

void LedDriverDigital::begin() {
  level_ = 0;
  initialized_ = true;

  for (uint8_t i = 0; i < outputCount(); ++i) {
    const LedDriverOutputConfig &output = outputConfig(i);
    if (!output.enabled || !output.isDigital) {
      continue;
    }

    pinMode(output.pin, OUTPUT);
    digitalWrite(output.pin, LOW);
  }
}

// Escribe el nivel de una salida digital. false si el backend no esta
// inicializado o la salida no es digital (no hay envio real).
bool LedDriverDigital::showOutput(uint8_t outputIndex) {
  if (!initialized_) {
    return false;
  }

  const LedDriverOutputConfig &output = outputConfig(outputIndex);
  if (!output.enabled || !output.isDigital) {
    return false;
  }

  digitalWrite(output.pin, outputLevel(outputIndex) > 0 ? HIGH : LOW);
  return true;
}

// Volcado (T-14): una salida digital tiene un solo "pixel" (indice 0) y el
// bus solo lleva HIGH o LOW; se devuelve lo que showOutput escribe: blanco
// 0xFFFFFF si el nivel es > 0 (HIGH) y 0 si no (LOW). false si el backend no
// esta inicializado, la salida no es digital o pixelIndex != 0.
bool LedDriverDigital::readBusPixel(uint8_t outputIndex, uint16_t pixelIndex,
                                    uint32_t &wrgb) const {
  if (!initialized_ || pixelIndex != 0) {
    return false;
  }

  const LedDriverOutputConfig &output = outputConfig(outputIndex);
  if (!output.enabled || !output.isDigital) {
    return false;
  }

  wrgb = outputLevel(outputIndex) > 0 ? 0x00FFFFFFu : 0u;
  return true;
}

const char *LedDriverDigital::backendName() const {
  return "digital";
}