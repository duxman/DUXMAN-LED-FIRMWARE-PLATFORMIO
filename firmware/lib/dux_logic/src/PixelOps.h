// Version: 1.1.0
// Ultima modificacion: 2026-12-02 14:28 +01:00
// Funcion: operaciones de pixel puras de dux_logic (suma, borrado, atenuacion, blur, ganancia
// reactiva y escala de color), compartidas por el firmware y el entorno native de pruebas.
// Ultimo cambio: T-11 (RF-6, RN-4) reactiveGain respeta los limites del llamador, limites por
// defecto como constantes unicas y tope de la ganancia total en el brillo elegido (Z-7).
//
// Colores 0x00RRGGBB. Salvo lo corregido, las funciones reproducen el comportamiento de hoy
// (fijado por las pruebas de firmware/test/test_pixel_ops/):
// - addPixel satura cada canal en 255 (corregido en T-09; antes desbordaba modulo 256, Z-1).
// - blur mezcla cada pixel con sus dos vecinos con el mismo peso (corregido en T-10; antes
//   arrastraba la luz hacia el indice mayor, Z-2).
// - reactiveGain usa los limites del llamador y scaleColor/scaleColorFloat no pasan del brillo
//   elegido con audio reactivo (corregido en T-11; antes forzaba 0.20 y 2.40, Z-7).
// Las funciones sobre arrays no hacen nada con pixels == nullptr o count == 0.
//
// Solo incluye <stdint.h>: sin Arduino, ESP-IDF ni FreeRTOS (reglas de dux_logic, T-07).

#ifndef DUX_LOGIC_PIXEL_OPS_H
#define DUX_LOGIC_PIXEL_OPS_H

#include <stdint.h>

namespace duxlogic {

// Suma canal a canal con saturacion: canal = min(255, base + color), calculado en 16 bits y sin
// acarreo entre canales (RF-3, RN-1). El byte alto sale a 0.
uint32_t addPixel(uint32_t base, uint32_t color);

// Escribe color tal cual (sin enmascarar el byte alto) en los count primeros pixeles.
void clear(uint32_t *pixels, uint16_t count, uint32_t color);

// Multiplica cada canal por (255 - fadeAmount) / 255 truncando; el byte alto sale a 0.
void fadeToBlackBy(uint32_t *pixels, uint16_t count, uint8_t fadeAmount);

// Blur 1D del lienzo, nucleo simetrico de 3 puntos (RF-4, RN-2): por canal,
// (anterior*s + central*c + siguiente*s) / 255 con s = blurAmount/2 truncado y
// c = 255 - blurAmount, sobre los valores originales. Los extremos usan el propio pixel como
// vecino que falta. El byte alto sale a 0. En sitio y sin reservar memoria. No hace nada con
// pixels == nullptr, count < 3 o blurAmount == 0.
void blur(uint32_t *pixels, uint16_t count, uint8_t blurAmount);

// Limites por defecto de la ganancia reactiva. Unico sitio donde se definen: los usan
// scaleColor, scaleColorFloat y los valores por defecto de EffectEngine::reactiveGain.
constexpr float kReactiveGainDefaultMin = 0.30f;
constexpr float kReactiveGainDefaultMax = 1.30f;

// Ganancia reactiva al audio: 1 si no es reactivo; si lo es,
// minGain + (maxGain - minGain) * (audioLevel / 255)^0.55, con los limites del llamador (RN-4):
// minGain en silencio y maxGain con audio 255. Con min > max el resultado es finito, sin mas
// garantia.
float reactiveGain(bool reactiveToAudio, uint8_t audioLevel, float minGain, float maxGain);

// Escala el color por brightness / 255 y truncando cada canal; el byte alto sale a 0.
// Con audio reactivo la ganancia total es min(brightness / 255, max(0, brightness / 255 *
// ganancia reactiva con los limites por defecto)): nunca supera el brillo elegido (RF-6, RN-4).
// Sin audio reactivo, brightness / 255 como siempre.
uint32_t scaleColor(uint32_t color, uint8_t brightness, bool reactiveToAudio, uint8_t audioLevel);

// Como scaleColor con una ganancia en coma flotante pedida por el efecto (que ya incluye el
// brillo y los factores del efecto). Con audio reactivo: min(brightness / 255, max(0, gain *
// ganancia reactiva)), con el tope al final, despues de todos los factores (PA-16, PA-17).
// Sin audio reactivo: gain recortada a [0, 1], sin tope ni uso de brightness (como antes).
// T-11 sustituye la firma anterior de 4 parametros, que no conocia el brillo elegido.
uint32_t scaleColorFloat(uint32_t color, float gain, uint8_t brightness, bool reactiveToAudio,
                         uint8_t audioLevel);

}  // namespace duxlogic

#endif  // DUX_LOGIC_PIXEL_OPS_H
