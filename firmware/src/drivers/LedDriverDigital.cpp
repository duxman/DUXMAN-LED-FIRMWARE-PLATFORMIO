/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/drivers/LedDriverDigital.cpp
 * Last commit: 2c35a63 - 2026-04-28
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

const char *LedDriverDigital::backendName() const {
  return "digital";
}