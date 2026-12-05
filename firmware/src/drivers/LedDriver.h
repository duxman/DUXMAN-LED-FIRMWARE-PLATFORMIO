/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/drivers/LedDriver.h
 * Last commit: 2c35a63 - 2026-04-28
 * Version: 1.0.1
 * Ultima modificacion: 2026-12-05 19:14 +01:00
 * Funcion: interfaz comun de los drivers LED (configuracion de salidas, buffer logico,
 * envio por salida con showCount y lectura del bus para el volcado).
 * Ultimo cambio: T-16 (RF-7) outputPixelColor documentado como color sin limite de potencia.
 */

#pragma once

#include <Arduino.h>

#include "core/Config.h"

enum class LedDriverType : uint8_t {
  Digital,
  Ws2812b,
  Ws2811,
  Ws2813,
  Ws2815,
  Sk6812,
  Tm1814,
  Unknown,
};

enum class LedDriverColorOrder : uint8_t {
  RGB,
  GRB,
  BRG,
  RBG,
  GBR,
  BGR,
  RGBW,
  GRBW,
  R,
  G,
  B,
  W,
  Unknown,
};

struct LedDriverOutputConfig {
  bool enabled = false;
  uint8_t id = 0;
  int8_t pin = -1;
  uint16_t ledCount = 0;
  LedDriverType ledType = LedDriverType::Unknown;
  LedDriverColorOrder colorOrder = LedDriverColorOrder::Unknown;
  bool isDigital = false;
  bool isRgbw = false;
};

class LedDriver {
public:
  virtual ~LedDriver();

  void configure(const GpioConfig &config);
  virtual void begin() = 0;

  // Envia el frame a todas las salidas activas (DA-4, T-12). No es virtual:
  // recorre las salidas con enabled == true, llama a showOutput(i) del
  // backend y suma showCount(i) solo si el backend hizo un envio real.
  void show();

  // Numero de envios reales (showOutput devolvio true) de la salida desde el
  // arranque o desde el ultimo resetShowCounts(). 0 si el indice no existe.
  // Sin sincronizacion propia: quien lo lea desde otra tarea toma el mutex
  // de CoreState (T-13).
  uint32_t showCount(uint8_t outputIndex) const;
  void resetShowCounts();

  virtual const char *backendName() const = 0;
  virtual bool isInitialized() const {
    return true;
  }

  virtual void setAll(uint8_t level);
  virtual void setAllColor(uint32_t color);
  virtual void setOutputLevel(uint8_t outputIndex, uint8_t level);
  virtual void setOutputColor(uint8_t outputIndex, uint32_t color);
  virtual void setPixelColor(uint8_t outputIndex, uint16_t pixelIndex, uint32_t color);
  virtual bool supportsPerPixelColor(uint8_t outputIndex) const;

  virtual void clear() {
    setAllColor(0);
  }

  // Activa un volcado de diagnostico en el proximo show().
  // Solo se dispara una vez; se resetea automaticamente despues.
  void scheduleShowLog() { logNextShow_ = true; }

  uint8_t outputCount() const {
    return outputCount_;
  }

  uint16_t outputLogicalPixelCount(uint8_t outputIndex) const;
  // Color del frame logico SIN limite de potencia (T-16, RF-7). Lo leen la
  // transicion de EffectManager y EffectEngine::getPixel. Lo que va al bus,
  // ya limitado, se lee con readBusPixel().
  uint32_t outputPixelColor(uint8_t outputIndex, uint16_t pixelIndex) const;

  const LedDriverOutputConfig &outputConfig(uint8_t outputIndex) const;

  // Volcado de diagnostico (DA-11, T-14, RF-28). Lee el pixel pixelIndex de la
  // salida outputIndex tal como esta en el buffer del backend, es decir, lo
  // que se envia al bus (con el limite de potencia ya aplicado), en orden
  // logico de color y sin recalcularlo. Lo deja en wrgb como 0xWWRRGGBB
  // (W = 0 si la salida no es RGBW). Devuelve false si el backend no controla
  // esa salida o el pixel esta fuera de su buffer. Sin sincronizacion propia:
  // quien lo llama desde otra tarea toma el mutex de CoreState.
  virtual bool readBusPixel(uint8_t outputIndex, uint16_t pixelIndex, uint32_t &wrgb) const = 0;

protected:
  // Envia la salida outputIndex al hardware. Devuelve true solo si hubo un
  // envio real; false si el backend no controla esa salida (bus no creado,
  // salida que FastLED no gestiona, backend sin inicializar).
  virtual bool showOutput(uint8_t outputIndex) = 0;

  // true durante el show() en el que se pidio scheduleShowLog(); los
  // backends lo consultan en showOutput() para volcar el diagnostico.
  bool logCurrentShow_ = false;

  const LedDriverOutputConfig *outputs() const {
    return outputs_;
  }

  uint8_t outputLevel(uint8_t outputIndex) const;
  static uint8_t colorLevel(uint32_t color);
  static bool isAddressableType(LedDriverType ledType);
  uint32_t applyPowerLimit(uint32_t color) const;

  uint8_t level_ = 0;
  bool logNextShow_ = false;

private:
  void releaseFrameCache();

  LedDriverOutputConfig outputs_[kMaxLedOutputs];
  uint8_t outputLevels_[kMaxLedOutputs] = {0, 0, 0, 0};
  uint16_t outputLogicalCounts_[kMaxLedOutputs] = {0, 0, 0, 0};
  uint32_t outputOffsets_[kMaxLedOutputs] = {0, 0, 0, 0};
  uint32_t showCounts_[kMaxLedOutputs] = {0, 0, 0, 0};
  uint8_t outputCount_ = 0;
  uint32_t logicalPixelCount_ = 0;
  uint32_t *frameColors_ = nullptr;
  float powerLimitScale_ = 1.0f;
};
