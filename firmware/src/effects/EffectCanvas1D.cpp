/*
 * duxman-led next
 * Licensed under the Apache License 2.0
 * File: firmware/src/effects/EffectCanvas1D.cpp
 * Version: 1.0.0
 * Ultima modificacion: 2026-12-02 14:28 +01:00
 * Funcion: lienzo 1D de pixeles de un efecto (reserva, lectura y escritura, y volcado al driver).
 * Ultimo cambio: T-08 (RF-30) delega clear, addPixel, fadeToBlackBy y blur en dux_logic
 * (PixelOps), sin cambiar su comportamiento.
 */

#include "effects/EffectCanvas1D.h"

#include <Arduino.h>
#include <PixelOps.h>

EffectCanvas1D::~EffectCanvas1D() {
  delete[] pixels_;
  pixels_ = nullptr;
  pixelCount_ = 0;
}

void EffectCanvas1D::allocate(uint16_t pixelCount) {
  if (pixelCount == pixelCount_ && pixels_ != nullptr) {
    return;
  }

  delete[] pixels_;
  pixels_ = nullptr;
  pixelCount_ = 0;

  if (pixelCount == 0) {
    return;
  }

  pixels_ = new uint32_t[pixelCount];
  if (pixels_ == nullptr) {
    return;
  }
  pixelCount_ = pixelCount;
  clear(0);
}

void EffectCanvas1D::clear(uint32_t color) {
  duxlogic::clear(pixels_, pixelCount_, color);
}

void EffectCanvas1D::setPixel(uint16_t pixelIndex, uint32_t color) {
  if (pixels_ == nullptr || pixelIndex >= pixelCount_) {
    return;
  }
  pixels_[pixelIndex] = color;
}

uint32_t EffectCanvas1D::getPixel(uint16_t pixelIndex) const {
  if (pixels_ == nullptr || pixelIndex >= pixelCount_) {
    return 0;
  }
  return pixels_[pixelIndex];
}

void EffectCanvas1D::addPixel(uint16_t pixelIndex, uint32_t color) {
  if (pixels_ == nullptr || pixelIndex >= pixelCount_) {
    return;
  }

  // Desborda por canal modulo 256 (Z-1); lo corrige T-09 en la libreria.
  pixels_[pixelIndex] = duxlogic::addPixel(pixels_[pixelIndex], color);
}

void EffectCanvas1D::fadeToBlackBy(uint8_t fadeAmount) {
  duxlogic::fadeToBlackBy(pixels_, pixelCount_, fadeAmount);
}

void EffectCanvas1D::blur(uint8_t blurAmount) {
  // Blur asimetrico (Z-2) con copia temporal en el monton; T-10 y T-49 lo cambian.
  duxlogic::blur(pixels_, pixelCount_, blurAmount);
}

void EffectCanvas1D::flushToDriver(LedDriver &driver, uint8_t outputIndex) const {
  if (pixels_ == nullptr || pixelCount_ == 0) {
    return;
  }

  if (!driver.supportsPerPixelColor(outputIndex)) {
    const uint32_t sample = pixels_[pixelCount_ / 2];
    driver.setOutputColor(outputIndex, sample);
    return;
  }

  for (uint16_t i = 0; i < pixelCount_; ++i) {
    driver.setPixelColor(outputIndex, i, pixels_[i]);
  }
}
