// Version: 1.0.0
// Ultima modificacion: 2026-12-02 14:28 +01:00
// Funcion: copia literal de la aritmetica actual de EffectCanvas1D.cpp y EffectEngine.cpp,
// sin Arduino, para validar los esperados de firmware/test/test_pixel_ops (T-08). No es
// codigo del firmware.

#include "PixelOps.h"

#include <math.h>

namespace duxlogic {
namespace {

template <typename T>
T minOf(T a, T b) {
  return a < b ? a : b;
}

template <typename T>
T maxOf(T a, T b) {
  return a > b ? a : b;
}

float clamp01(float v) {
  return v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v);
}

uint8_t blendChannel(uint8_t a, uint8_t b, uint16_t weightA, uint16_t weightB) {
  if (weightA + weightB == 0) {
    return a;
  }
  return static_cast<uint8_t>((static_cast<uint16_t>(a) * weightA + static_cast<uint16_t>(b) * weightB) / (weightA + weightB));
}

uint32_t blendColor(uint32_t a, uint32_t b, uint16_t weightA, uint16_t weightB) {
  const uint8_t ar = static_cast<uint8_t>((a >> 16) & 0xFF);
  const uint8_t ag = static_cast<uint8_t>((a >> 8) & 0xFF);
  const uint8_t ab = static_cast<uint8_t>(a & 0xFF);
  const uint8_t br = static_cast<uint8_t>((b >> 16) & 0xFF);
  const uint8_t bg = static_cast<uint8_t>((b >> 8) & 0xFF);
  const uint8_t bb = static_cast<uint8_t>(b & 0xFF);
  const uint8_t r = blendChannel(ar, br, weightA, weightB);
  const uint8_t g = blendChannel(ag, bg, weightA, weightB);
  const uint8_t bl = blendChannel(ab, bb, weightA, weightB);
  return (static_cast<uint32_t>(r) << 16) | (static_cast<uint32_t>(g) << 8) | bl;
}

}  // namespace

uint32_t addPixel(uint32_t base, uint32_t color) {
  const uint8_t br = minOf<uint8_t>(255, static_cast<uint8_t>(((base >> 16) & 0xFF) + ((color >> 16) & 0xFF)));
  const uint8_t bg = minOf<uint8_t>(255, static_cast<uint8_t>(((base >> 8) & 0xFF) + ((color >> 8) & 0xFF)));
  const uint8_t bb = minOf<uint8_t>(255, static_cast<uint8_t>((base & 0xFF) + (color & 0xFF)));
  return (static_cast<uint32_t>(br) << 16) | (static_cast<uint32_t>(bg) << 8) | bb;
}

void clear(uint32_t *pixels, uint16_t count, uint32_t color) {
  if (pixels == nullptr || count == 0) {
    return;
  }
  for (uint16_t i = 0; i < count; ++i) {
    pixels[i] = color;
  }
}

void fadeToBlackBy(uint32_t *pixels, uint16_t count, uint8_t fadeAmount) {
  if (pixels == nullptr || count == 0) {
    return;
  }

  const uint16_t keep = static_cast<uint16_t>(255 - fadeAmount);
  for (uint16_t i = 0; i < count; ++i) {
    const uint32_t color = pixels[i];
    const uint8_t r = static_cast<uint8_t>(((color >> 16) & 0xFF) * keep / 255u);
    const uint8_t g = static_cast<uint8_t>(((color >> 8) & 0xFF) * keep / 255u);
    const uint8_t bl = static_cast<uint8_t>((color & 0xFF) * keep / 255u);
    pixels[i] = (static_cast<uint32_t>(r) << 16) | (static_cast<uint32_t>(g) << 8) | bl;
  }
}

void blur(uint32_t *pixels, uint16_t count, uint8_t blurAmount) {
  if (pixels == nullptr || count < 3 || blurAmount == 0) {
    return;
  }

  uint32_t *snapshot = new uint32_t[count];

  for (uint16_t i = 0; i < count; ++i) {
    snapshot[i] = pixels[i];
  }

  const uint16_t centerWeight = static_cast<uint16_t>(255 - blurAmount);
  const uint16_t sideWeight = static_cast<uint16_t>(blurAmount / 2u);
  for (uint16_t i = 0; i < count; ++i) {
    const uint16_t prev = i == 0 ? 0 : i - 1;
    const uint16_t next = i + 1 < count ? i + 1 : count - 1;
    const uint32_t a = snapshot[prev];
    const uint32_t c = snapshot[i];
    const uint32_t b = snapshot[next];

    pixels[i] = blendColor(blendColor(a, c, sideWeight, centerWeight), b, centerWeight, sideWeight);
  }

  delete[] snapshot;
}

float reactiveGain(bool reactiveToAudio, uint8_t audioLevel, float minGain, float maxGain) {
  if (!reactiveToAudio) {
    return 1.0f;
  }
  const float audio = clamp01(static_cast<float>(audioLevel) / 255.0f);
  const float shaped = powf(audio, 0.55f);
  const float tunedMin = minOf(minGain, 0.20f);
  const float tunedMax = maxOf(maxGain, 2.40f);
  return tunedMin + (tunedMax - tunedMin) * shaped;
}

uint32_t scaleColor(uint32_t color, uint8_t brightness, bool reactiveToAudio, uint8_t audioLevel) {
  const float baseGain = static_cast<float>(brightness) / 255.0f;
  const float gain = clamp01(baseGain * reactiveGain(reactiveToAudio, audioLevel, 0.30f, 1.30f));
  const uint32_t red = static_cast<uint32_t>(((color >> 16) & 0xFF) * gain);
  const uint32_t green = static_cast<uint32_t>(((color >> 8) & 0xFF) * gain);
  const uint32_t blue = static_cast<uint32_t>((color & 0xFF) * gain);
  return (red << 16) | (green << 8) | blue;
}

uint32_t scaleColorFloat(uint32_t color, float gain, bool reactiveToAudio, uint8_t audioLevel) {
  const float g = clamp01(gain * reactiveGain(reactiveToAudio, audioLevel, 0.30f, 1.30f));
  const uint8_t r = static_cast<uint8_t>(((color >> 16) & 0xFF) * g);
  const uint8_t gr = static_cast<uint8_t>(((color >> 8) & 0xFF) * g);
  const uint8_t b = static_cast<uint8_t>((color & 0xFF) * g);
  return (static_cast<uint32_t>(r) << 16) | (static_cast<uint32_t>(gr) << 8) | b;
}

}  // namespace duxlogic
