// Version: 1.1.0
// Ultima modificacion: 2026-12-02 14:28 +01:00
// Funcion: implementacion de las operaciones de pixel puras de dux_logic (ver PixelOps.h).
// Ultimo cambio: T-11 (RF-6, RN-4) reactiveGain con los limites del llamador y tope de la
// ganancia total en el brillo elegido con audio reactivo (corrige Z-7). Antes, T-10 blur
// simetrico (Z-2) y T-09 addPixel con saturacion (Z-1). El resto sigue siendo la copia de T-08.

#include "PixelOps.h"

#include <math.h>
#include <stdint.h>

namespace duxlogic {

namespace {

// Un canal del blur (RN-2): (anterior*s + central*c + siguiente*s) / 255 en 32 bits, con una
// sola division truncada al final. Con s = B/2 y c = 255 - B el resultado nunca pasa de 255.
uint32_t blurChannel(uint32_t prev, uint32_t center, uint32_t next, uint32_t side,
                     uint32_t centerWeight) {
  return (prev * side + center * centerWeight + next * side) / 255u;
}

// Un pixel del blur: aplica blurChannel a R, G y B; el byte alto sale a 0.
uint32_t blurPixel(uint32_t prev, uint32_t center, uint32_t next, uint32_t side,
                   uint32_t centerWeight) {
  uint32_t color = 0;
  for (uint32_t shift = 0; shift <= 16u; shift += 8u) {
    color |= blurChannel((prev >> shift) & 0xFFu, (center >> shift) & 0xFFu,
                         (next >> shift) & 0xFFu, side, centerWeight)
             << shift;
  }
  return color;
}

// Origen: EffectEngine::clamp01.
float clamp01(float v) { return v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v); }

// Ganancia total que se aplica al color (RN-4, T-11). Con audio reactivo se recorta a
// [0, brightness / 255] al final, despues de todos los factores: la musica puede realzar un
// pixel (PA-17) pero nunca por encima del brillo elegido. Sin audio reactivo se recorta a [0, 1]
// como siempre.
float appliedGain(float requested, uint8_t brightness, bool reactiveToAudio) {
  if (!reactiveToAudio) {
    return clamp01(requested);
  }
  const float cap = static_cast<float>(brightness) / 255.0f;
  return requested < 0.0f ? 0.0f : (requested > cap ? cap : requested);
}

// Multiplica cada canal por gain (en [0, 1]) truncando; el byte alto sale a 0.
uint32_t scaleChannels(uint32_t color, float gain) {
  const uint32_t red = static_cast<uint32_t>(((color >> 16) & 0xFFu) * gain);
  const uint32_t green = static_cast<uint32_t>(((color >> 8) & 0xFFu) * gain);
  const uint32_t blue = static_cast<uint32_t>((color & 0xFFu) * gain);
  return (red << 16) | (green << 8) | blue;
}

}  // namespace

// Suma saturada de un canal (RN-1): la suma se hace en 16 bits (maximo 510) y se recorta a 255
// antes de volver a 8 bits. Corrige Z-1 (T-09): el original truncaba a 8 bits antes del min.
static uint8_t addChannelSaturated(uint32_t a, uint32_t b) {
  const uint16_t sum = static_cast<uint16_t>((a & 0xFFu) + (b & 0xFFu));
  return static_cast<uint8_t>(sum > 255u ? 255u : sum);
}

uint32_t addPixel(uint32_t base, uint32_t color) {
  const uint8_t br = addChannelSaturated(base >> 16, color >> 16);
  const uint8_t bg = addChannelSaturated(base >> 8, color >> 8);
  const uint8_t bb = addChannelSaturated(base, color);
  // Byte alto a 0: solo se componen los tres canales RGB.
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

  // Nucleo simetrico de 3 puntos (RF-4, RN-2; corrige Z-2, T-10), equivalente a
  // EffectEngine::blur1D. En sitio y sin reservar memoria: el anterior original se guarda en
  // una variable antes de sobrescribirlo; el siguiente aun no se ha escrito.
  const uint32_t centerWeight = 255u - blurAmount;
  const uint32_t sideWeight = blurAmount / 2u;
  uint32_t previous = pixels[0];  // en el extremo, el vecino que falta es el propio pixel
  for (uint32_t i = 0; i < count; ++i) {
    const uint32_t current = pixels[i];
    const uint32_t next = (i + 1u < count) ? pixels[i + 1u] : current;
    pixels[i] = blurPixel(previous, current, next, sideWeight, centerWeight);
    previous = current;
  }
}

float reactiveGain(bool reactiveToAudio, uint8_t audioLevel, float minGain, float maxGain) {
  if (!reactiveToAudio) {
    return 1.0f;
  }
  const float audio = clamp01(static_cast<float>(audioLevel) / 255.0f);
  // Curva agresiva: hace mas visibles las variaciones en niveles bajos y medios.
  const float shaped = powf(audio, 0.55f);
  // Limites del llamador tal cual (RN-4; corrige Z-7, T-11: antes se forzaban 0.20 y 2.40).
  return minGain + (maxGain - minGain) * shaped;
}

uint32_t scaleColor(uint32_t color, uint8_t brightness, bool reactiveToAudio, uint8_t audioLevel) {
  const float baseGain = static_cast<float>(brightness) / 255.0f;
  const float requested = baseGain * reactiveGain(reactiveToAudio, audioLevel,
                                                  kReactiveGainDefaultMin, kReactiveGainDefaultMax);
  return scaleChannels(color, appliedGain(requested, brightness, reactiveToAudio));
}

uint32_t scaleColorFloat(uint32_t color, float gain, uint8_t brightness, bool reactiveToAudio,
                         uint8_t audioLevel) {
  const float requested = gain * reactiveGain(reactiveToAudio, audioLevel,
                                              kReactiveGainDefaultMin, kReactiveGainDefaultMax);
  return scaleChannels(color, appliedGain(requested, brightness, reactiveToAudio));
}

}  // namespace duxlogic
