// Version: 1.3.0
// Ultima modificacion: 2026-12-02 14:28 +01:00
// Funcion: pruebas de PixelOps (T-08 a T-11; RF-3, RF-4, RF-6, RF-30; RN-1, RN-2, RN-4; diseno
// C-1 a C-4; Z-1, Z-2, Z-3, Z-7).
//
// reactiveGain y escala (T-11; RF-6, RN-4, PA-16, PA-17; corrige Z-7): con audio reactivo,
// reactiveGain = min + (max - min) * (audio / 255)^0.55 con los limites del llamador (la curva es
// la de hoy; solo dejan de forzarse 0.20 y 2.40). scaleColor y scaleColorFloat usan los limites
// 0.30 y 1.30 y aplican min(B / 255, ganancia pedida * reactiveGain), con el tope al final,
// despues de todos los factores, y truncando cada canal. Sin audio reactivo, nada cambia (tampoco
// se aplica el tope a una ganancia mayor que B / 255). Sustituyen a las de T-08 que fijaban 0.20,
// 2.40 y una ganancia por encima del brillo. Desde T-53 el tope pasa a 1 y habra que sustituirlas.
//
// addPixel (T-09): comprueban la suma saturada de RF-3 y RN-1, canal = min(255, base + anadido),
// con el byte alto a 0. Sustituyen a las de T-08 que fijaban el desbordamiento.
//
// blur (T-10): comprueban el nucleo simetrico de RF-4 y RN-2. Con s = B/2 (truncado) y
// c = 255 - B, canal = (anterior*s + central*c + siguiente*s) / 255, con una sola division
// truncada al final (como EffectEngine::blur1D, al que remite RN-2). En los extremos el vecino
// que falta es el propio pixel; B = 0 no cambia nada; byte alto a 0; en sitio y sin reservar
// memoria. Con count < 3 no se toca nada (como blur1D y como hasta ahora). Sustituyen a las de
// T-08 que fijaban la asimetria.
//
// El resto (clear y fadeToBlackBy) fija el comportamiento ACTUAL de EffectCanvas1D y
// EffectEngine (caracterizacion de T-08).
//
// La reserva de memoria se vigila sustituyendo los operadores new y delete globales de este
// binario de pruebas. Solo ve reservas hechas con new (no malloc ni alloca).
//
// Solo para native: pio test -e native
//
// Interfaz que suponen estas pruebas (cabecera <PixelOps.h>, que compila sin includes previos
// y admite inclusiones repetidas). Colores 0x00RRGGBB.
//
//   namespace duxlogic {
//   uint32_t addPixel(uint32_t base, uint32_t color);
//   void clear(uint32_t *pixels, uint16_t count, uint32_t color);
//   void fadeToBlackBy(uint32_t *pixels, uint16_t count, uint8_t fadeAmount);
//   void blur(uint32_t *pixels, uint16_t count, uint8_t blurAmount);
//   float reactiveGain(bool reactiveToAudio, uint8_t audioLevel, float minGain, float maxGain);
//   uint32_t scaleColor(uint32_t color, uint8_t brightness, bool reactiveToAudio,
//                       uint8_t audioLevel);
//   uint32_t scaleColorFloat(uint32_t color, float gain, uint8_t brightness,
//                            bool reactiveToAudio, uint8_t audioLevel);
//   }
//
// La firma de scaleColorFloat con brightness es una PROPUESTA del Probador para la revision previa
// (la ficha de T-11 deja la firma al programador): sin el brillo elegido no se puede topar en
// B / 255. Solo se usa en el adaptador scaleFloatImpl. Mientras no exista, el adaptador llama a la
// firma actual de 4 parametros, para que el rojo sea de asercion y no de compilacion.
//
// Con pixels == nullptr las funciones sobre arrays no hacen nada (lo que hoy hace el lienzo).

#include <PixelOps.h>
#include <PixelOps.h>

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unity.h>

#include <new>

// ---------------------------------------------------------------------------
// Contador de reservas dinamicas (T-10: el blur no reserva memoria). Solo cuenta
// mientras g_countAllocations esta activo.
// ---------------------------------------------------------------------------

static bool g_countAllocations = false;
static uint32_t g_allocationCount = 0;

static void *countedAllocation(std::size_t size) {
  if (g_countAllocations) {
    ++g_allocationCount;
  }
  return malloc(size == 0 ? 1 : size);
}

void *operator new(std::size_t size) {
  void *memory = countedAllocation(size);
  if (memory == nullptr) {
    abort();
  }
  return memory;
}
void *operator new[](std::size_t size) {
  void *memory = countedAllocation(size);
  if (memory == nullptr) {
    abort();
  }
  return memory;
}
void *operator new(std::size_t size, const std::nothrow_t &) noexcept {
  return countedAllocation(size);
}
void *operator new[](std::size_t size, const std::nothrow_t &) noexcept {
  return countedAllocation(size);
}
void operator delete(void *memory) noexcept { free(memory); }
void operator delete[](void *memory) noexcept { free(memory); }
void operator delete(void *memory, const std::nothrow_t &) noexcept { free(memory); }
void operator delete[](void *memory, const std::nothrow_t &) noexcept { free(memory); }

void setUp(void) {}
void tearDown(void) { g_countAllocations = false; }

namespace {

const uint32_t kCanary = 0xA5C3E1F7UL;
const uint32_t kBaseColor = 0xC86432UL;  // (200, 100, 50): ningun producto cae junto a un entero

uint32_t channel(uint32_t color, int shift) { return (color >> shift) & 0xFFu; }

uint32_t gray(uint32_t value) { return (value << 16) | (value << 8) | value; }

// Generador determinista (xorshift32): misma semilla, mismos datos.
uint32_t nextRandom(uint32_t &state) {
  state ^= state << 13;
  state ^= state >> 17;
  state ^= state << 5;
  return state;
}

// ---------------------------------------------------------------------------
// C-1 · addPixel: suma saturada (T-09; RF-3, RN-1; corrige Z-1)
// ---------------------------------------------------------------------------

// Oraculo de RN-1: min(255, base + anadido), calculado en mas de 8 bits.
uint32_t saturated(uint32_t a, uint32_t b) { return (a + b > 255u) ? 255u : a + b; }

void test_add_200_plus_100_saturates_to_255(void) {
  TEST_ASSERT_EQUAL_HEX32(gray(255), duxlogic::addPixel(gray(200), gray(100)));
}

void test_add_100_plus_100_is_200(void) {
  TEST_ASSERT_EQUAL_HEX32(gray(200), duxlogic::addPixel(gray(100), gray(100)));
}

void test_add_0_plus_255_is_255_in_both_orders(void) {
  TEST_ASSERT_EQUAL_HEX32(gray(255), duxlogic::addPixel(gray(0), gray(255)));
  TEST_ASSERT_EQUAL_HEX32(gray(255), duxlogic::addPixel(gray(255), gray(0)));
}

void test_add_around_the_255_boundary(void) {
  TEST_ASSERT_EQUAL_HEX32(gray(254), duxlogic::addPixel(gray(253), gray(1)));
  TEST_ASSERT_EQUAL_HEX32(gray(255), duxlogic::addPixel(gray(254), gray(1)));
  TEST_ASSERT_EQUAL_HEX32(gray(255), duxlogic::addPixel(gray(254), gray(2)));
  TEST_ASSERT_EQUAL_HEX32(gray(255), duxlogic::addPixel(gray(255), gray(1)));
  TEST_ASSERT_EQUAL_HEX32(gray(255), duxlogic::addPixel(gray(255), gray(255)));
}

void test_add_table_at_limits_0_127_128_255(void) {
  const uint32_t values[4] = {0, 127, 128, 255};
  const uint32_t expected[4][4] = {
      {0, 127, 128, 255},
      {127, 254, 255, 255},
      {128, 255, 255, 255},
      {255, 255, 255, 255},
  };
  char message[48];
  for (int row = 0; row < 4; ++row) {
    for (int col = 0; col < 4; ++col) {
      snprintf(message, sizeof(message), "%u + %u", static_cast<unsigned>(values[row]),
               static_cast<unsigned>(values[col]));
      TEST_ASSERT_EQUAL_HEX32_MESSAGE(gray(expected[row][col]),
                                      duxlogic::addPixel(gray(values[row]), gray(values[col])),
                                      message);
    }
  }
}

void test_add_saturates_each_channel_independently(void) {
  // Solo satura un canal cada vez: (200+100, 1+2, 100+3) y sus rotaciones.
  TEST_ASSERT_EQUAL_HEX32(0xFF0367UL, duxlogic::addPixel(0xC80164UL, 0x640203UL));
  TEST_ASSERT_EQUAL_HEX32(0x67FF03UL, duxlogic::addPixel(0x64C801UL, 0x036402UL));
  TEST_ASSERT_EQUAL_HEX32(0x0367FFUL, duxlogic::addPixel(0x0164C8UL, 0x020364UL));
  // r: 127+128=255; g: 128+128=256 -> 255; b: 255+127=382 -> 255
  TEST_ASSERT_EQUAL_HEX32(0xFFFFFFUL, duxlogic::addPixel(0x7F80FFUL, 0x80807FUL));
}

void test_add_has_no_carry_between_channels(void) {
  TEST_ASSERT_EQUAL_HEX32(0x0000FFUL, duxlogic::addPixel(0x0000FFUL, 0x000001UL));
  TEST_ASSERT_EQUAL_HEX32(0x00FF00UL, duxlogic::addPixel(0x00FF00UL, 0x000100UL));
  TEST_ASSERT_EQUAL_HEX32(0xFF0000UL, duxlogic::addPixel(0xFF0000UL, 0x010000UL));
}

void test_add_clears_high_byte(void) {
  TEST_ASSERT_EQUAL_HEX32(0x020406UL, duxlogic::addPixel(0xFF010203UL, 0xAB010203UL));
  TEST_ASSERT_EQUAL_HEX32(0x000000UL, duxlogic::addPixel(0xFF000000UL, 0xFF000000UL));
  TEST_ASSERT_EQUAL_HEX32(0x000000UL, duxlogic::addPixel(0xFF000000UL, 0x00000000UL));
  TEST_ASSERT_EQUAL_HEX32(0x000000UL, duxlogic::addPixel(0x00000000UL, 0xFF000000UL));
  TEST_ASSERT_EQUAL_HEX32(0x00FFFFFFUL, duxlogic::addPixel(0xFFFFFFFFUL, 0xFFFFFFFFUL));
}

void test_add_every_pair_of_channel_values_saturates(void) {
  // Cada canal recorre una pareja distinta y el byte alto de las entradas va sucio.
  for (uint32_t a = 0; a <= 255; ++a) {
    for (uint32_t b = 0; b <= 255; ++b) {
      const uint32_t base = 0xA5000000UL | (a << 16) | ((255u - a) << 8) | a;
      const uint32_t color = 0x5A000000UL | (b << 16) | (b << 8) | (255u - b);
      const uint32_t expected = (saturated(a, b) << 16) | (saturated(255u - a, b) << 8) |
                                saturated(a, 255u - b);
      const uint32_t result = duxlogic::addPixel(base, color);
      if (result != expected) {
        char message[48];
        snprintf(message, sizeof(message), "a %u, b %u", static_cast<unsigned>(a),
                 static_cast<unsigned>(b));
        TEST_ASSERT_EQUAL_HEX32_MESSAGE(expected, result, message);
      }
    }
  }
}

void test_add_repeated_accumulation_never_darkens_and_stays_at_255(void) {
  // UAT-3: donde se acumulan luces, el pixel nunca queda mas oscuro.
  uint32_t pixel = 0;
  for (int iteration = 0; iteration < 1000; ++iteration) {
    const uint32_t result = duxlogic::addPixel(pixel, 0x640103UL);
    for (int shift = 0; shift <= 16; shift += 8) {
      if (channel(result, shift) < channel(pixel, shift)) {
        char message[48];
        snprintf(message, sizeof(message), "iteracion %d, desplazamiento %d", iteration, shift);
        TEST_FAIL_MESSAGE(message);
      }
    }
    pixel = result;
  }
  TEST_ASSERT_EQUAL_HEX32(0xFFFFFFUL, pixel);
}

void test_add_random_pairs_saturate_and_commute(void) {
  uint32_t random = 0x20261209UL;  // semilla
  for (int iteration = 0; iteration < 100000; ++iteration) {
    const uint32_t base = nextRandom(random);
    const uint32_t color = nextRandom(random);
    uint32_t expected = 0;
    for (int shift = 0; shift <= 16; shift += 8) {
      expected |= saturated(channel(base, shift), channel(color, shift)) << shift;
    }
    const uint32_t result = duxlogic::addPixel(base, color);
    const uint32_t swapped = duxlogic::addPixel(color, base);
    if (result != expected || swapped != expected) {
      char message[64];
      snprintf(message, sizeof(message), "iteracion %d: %08lX + %08lX", iteration,
               static_cast<unsigned long>(base), static_cast<unsigned long>(color));
      TEST_ASSERT_EQUAL_HEX32_MESSAGE(expected, result, message);
      TEST_ASSERT_EQUAL_HEX32_MESSAGE(expected, swapped, message);
    }
  }
}

// ---------------------------------------------------------------------------
// C-3 · clear (Z-3)
// ---------------------------------------------------------------------------

void test_clear_writes_exact_color_and_only_count_pixels(void) {
  uint32_t buffer[6] = {kCanary, 1, 2, 3, 4, kCanary};
  duxlogic::clear(buffer + 1, 3, 0x123456UL);
  const uint32_t expected[6] = {kCanary, 0x123456UL, 0x123456UL, 0x123456UL, 4, kCanary};
  TEST_ASSERT_EQUAL_HEX32_ARRAY(expected, buffer, 6);
}

void test_clear_stores_color_as_received_including_high_byte(void) {
  // Comportamiento actual: clear no enmascara el color.
  uint32_t buffer[2] = {0, 0};
  duxlogic::clear(buffer, 2, 0xFF123456UL);
  TEST_ASSERT_EQUAL_HEX32(0xFF123456UL, buffer[0]);
  TEST_ASSERT_EQUAL_HEX32(0xFF123456UL, buffer[1]);
}

void test_clear_with_zero_count_or_null_does_nothing(void) {
  uint32_t buffer[2] = {kCanary, kCanary};
  duxlogic::clear(buffer, 0, 0xFFFFFFUL);
  duxlogic::clear(nullptr, 0, 0xFFFFFFUL);
  duxlogic::clear(nullptr, 65535, 0xFFFFFFUL);
  TEST_ASSERT_EQUAL_HEX32(kCanary, buffer[0]);
  TEST_ASSERT_EQUAL_HEX32(kCanary, buffer[1]);
}

// ---------------------------------------------------------------------------
// C-3 · fadeToBlackBy (Z-3)
// ---------------------------------------------------------------------------

void test_fade_table_of_amounts(void) {
  const uint8_t amounts[7] = {0, 1, 24, 127, 128, 254, 255};
  const uint32_t expected[7] = {0xFF8001UL, 0xFE7F00UL, 0xE77300UL, 0x804000UL,
                                0x7F3F00UL, 0x010000UL, 0x000000UL};
  char message[32];
  for (int i = 0; i < 7; ++i) {
    uint32_t pixel = 0xFF8001UL;
    duxlogic::fadeToBlackBy(&pixel, 1, amounts[i]);
    snprintf(message, sizeof(message), "fade %u", static_cast<unsigned>(amounts[i]));
    TEST_ASSERT_EQUAL_HEX32_MESSAGE(expected[i], pixel, message);
  }
}

void test_fade_treats_each_pixel_independently_and_respects_count(void) {
  uint32_t buffer[6] = {kCanary, 0xFFFFFFUL, 0x000000UL, 0xFF8001UL, 0xFFFFFFUL, kCanary};
  duxlogic::fadeToBlackBy(buffer + 1, 3, 128);
  const uint32_t expected[6] = {kCanary, 0x7F7F7FUL, 0x000000UL, 0x7F3F00UL, 0xFFFFFFUL, kCanary};
  TEST_ASSERT_EQUAL_HEX32_ARRAY(expected, buffer, 6);
}

void test_fade_clears_high_byte_even_with_amount_zero(void) {
  uint32_t pixel = 0xABFF8001UL;
  duxlogic::fadeToBlackBy(&pixel, 1, 0);
  TEST_ASSERT_EQUAL_HEX32(0x00FF8001UL, pixel);
}

void test_fade_every_value_and_amount_truncates(void) {
  for (uint32_t value = 0; value <= 255; ++value) {
    for (uint32_t amount = 0; amount <= 255; ++amount) {
      uint32_t pixel = gray(value);
      duxlogic::fadeToBlackBy(&pixel, 1, static_cast<uint8_t>(amount));
      const uint32_t expected = gray(value * (255u - amount) / 255u);
      if (pixel != expected) {
        char message[48];
        snprintf(message, sizeof(message), "valor %u fade %u", static_cast<unsigned>(value),
                 static_cast<unsigned>(amount));
        TEST_ASSERT_EQUAL_HEX32_MESSAGE(expected, pixel, message);
      }
    }
  }
}

void test_fade_with_zero_count_or_null_does_nothing(void) {
  uint32_t pixel = kCanary;
  duxlogic::fadeToBlackBy(&pixel, 0, 255);
  duxlogic::fadeToBlackBy(nullptr, 0, 255);
  duxlogic::fadeToBlackBy(nullptr, 65535, 255);
  TEST_ASSERT_EQUAL_HEX32(kCanary, pixel);
}

// ---------------------------------------------------------------------------
// C-2 · blur del lienzo: nucleo simetrico de 3 puntos (T-10; RF-4, RN-2; corrige Z-2)
// ---------------------------------------------------------------------------

// Oraculo de RN-2 para un canal: peso lateral B/2 truncado, central 255 - B, divisor 255,
// calculado en 32 bits y con una sola division al final.
uint32_t blurred(uint32_t prev, uint32_t center, uint32_t next, uint32_t amount) {
  const uint32_t side = amount / 2u;
  return (prev * side + center * (255u - amount) + next * side) / 255u;
}

// Resultado esperado de RN-2 para el pixel i de una tira de count >= 3 y amount > 0. En los
// extremos el vecino que falta es el propio pixel.
uint32_t expectedBlurPixel(const uint32_t *original, uint32_t count, uint32_t i,
                           uint32_t amount) {
  const uint32_t prev = original[i == 0 ? 0 : i - 1];
  const uint32_t next = original[i + 1 < count ? i + 1 : count - 1];
  uint32_t color = 0;
  for (int shift = 0; shift <= 16; shift += 8) {
    color |= blurred(channel(prev, shift), channel(original[i], shift), channel(next, shift),
                     amount)
             << shift;
  }
  return color;
}

struct BlurCase {
  uint8_t amount;
  uint32_t expected[5];
};

void runIsolatedPixel(int position, const BlurCase *cases, int caseCount) {
  char message[32];
  for (int i = 0; i < caseCount; ++i) {
    uint32_t buffer[7] = {kCanary, 0, 0, 0, 0, 0, kCanary};
    buffer[1 + position] = 0xFF8040UL;  // (255, 128, 64)
    duxlogic::blur(buffer + 1, 5, cases[i].amount);
    snprintf(message, sizeof(message), "blur %u", static_cast<unsigned>(cases[i].amount));
    TEST_ASSERT_EQUAL_HEX32_ARRAY_MESSAGE(cases[i].expected, buffer + 1, 5, message);
    TEST_ASSERT_EQUAL_HEX32_MESSAGE(kCanary, buffer[0], message);
    TEST_ASSERT_EQUAL_HEX32_MESSAGE(kCanary, buffer[6], message);
  }
}

void test_blur_isolated_pixel_in_center(void) {
  // Los dos vecinos reciben lo mismo (UAT-4).
  const BlurCase cases[4] = {
      {8, {0, 0x040201UL, 0xF77B3DUL, 0x040201UL, 0}},
      {32, {0, 0x100804UL, 0xDF6F37UL, 0x100804UL, 0}},
      {128, {0, 0x402010UL, 0x7F3F1FUL, 0x402010UL, 0}},
      {255, {0, 0x7F3F1FUL, 0, 0x7F3F1FUL, 0}},
  };
  runIsolatedPixel(2, cases, 4);
}

void test_blur_isolated_pixel_at_first_index(void) {
  // El vecino que falta es el propio pixel: central + lateral (RN-2).
  const BlurCase cases[4] = {
      {8, {0xFB7D3EUL, 0x040201UL, 0, 0, 0}},
      {32, {0xEF773BUL, 0x100804UL, 0, 0, 0}},
      {128, {0xBF5F2FUL, 0x402010UL, 0, 0, 0}},
      {255, {0x7F3F1FUL, 0x7F3F1FUL, 0, 0, 0}},
  };
  runIsolatedPixel(0, cases, 4);
}

void test_blur_isolated_pixel_at_last_index(void) {
  // Espejo exacto del primer indice.
  const BlurCase cases[4] = {
      {8, {0, 0, 0, 0x040201UL, 0xFB7D3EUL}},
      {32, {0, 0, 0, 0x100804UL, 0xEF773BUL}},
      {128, {0, 0, 0, 0x402010UL, 0xBF5F2FUL}},
      {255, {0, 0, 0, 0x7F3F1FUL, 0x7F3F1FUL}},
  };
  runIsolatedPixel(4, cases, 4);
}

void test_blur_isolated_pixel_neighbours_match_for_every_value_and_amount(void) {
  // 5, 6, 7, 8 y 33 pixeles, pixel fuera de los extremos (incluidos los pegados a ellos).
  const uint16_t counts[5] = {5, 6, 7, 8, 33};
  for (int c = 0; c < 5; ++c) {
    const uint16_t count = counts[c];
    for (uint16_t position = 1; position + 1 < count; ++position) {
      for (uint32_t amount = 0; amount <= 255; ++amount) {
        for (uint32_t value = 0; value <= 255; value += 15) {  // incluye 0 y 255
          uint32_t buffer[33] = {0};
          buffer[position] = gray(value);
          duxlogic::blur(buffer, count, static_cast<uint8_t>(amount));

          const uint32_t side = gray(blurred(value, 0, 0, amount));
          const uint32_t center = gray(blurred(0, value, 0, amount));
          if (buffer[position - 1] != side || buffer[position + 1] != side ||
              buffer[position] != center) {
            char message[80];
            snprintf(message, sizeof(message), "n %u, posicion %u, blur %u, valor %u",
                     static_cast<unsigned>(count), static_cast<unsigned>(position),
                     static_cast<unsigned>(amount), static_cast<unsigned>(value));
            TEST_ASSERT_EQUAL_HEX32_MESSAGE(side, buffer[position - 1], message);
            TEST_ASSERT_EQUAL_HEX32_MESSAGE(side, buffer[position + 1], message);
            TEST_ASSERT_EQUAL_HEX32_MESSAGE(center, buffer[position], message);
          }
          for (uint16_t i = 0; i < count; ++i) {
            if (i + 1 < position || i > position + 1) {
              TEST_ASSERT_EQUAL_HEX32(0u, buffer[i]);
            }
          }
        }
      }
    }
  }
}

void test_blur_reads_original_neighbours_not_already_blurred_ones(void) {
  uint32_t buffer[4] = {0xC80000UL, 0x006400UL, 0x000032UL, 0xFFFFFFUL};
  duxlogic::blur(buffer, 4, 128);
  const uint32_t expected[4] = {0x951900UL, 0x32310CUL, 0x405958UL, 0xBFBFCBUL};
  TEST_ASSERT_EQUAL_HEX32_ARRAY(expected, buffer, 4);
}

void test_blur_minimum_size_of_three_pixels_is_applied(void) {
  uint32_t buffer[3] = {0, 0xFFFFFFUL, 0};
  duxlogic::blur(buffer, 3, 128);
  const uint32_t expected[3] = {0x404040UL, 0x7F7F7FUL, 0x404040UL};
  TEST_ASSERT_EQUAL_HEX32_ARRAY(expected, buffer, 3);
}

void test_blur_uniform_strip_keeps_value_with_even_amount_and_uses_254_with_odd(void) {
  // RN-2: los pesos suman 255 con B par y 254 con B impar. Divisor 255 en ambos casos.
  for (uint32_t amount = 0; amount <= 255; ++amount) {
    for (uint32_t value = 0; value <= 255; ++value) {
      uint32_t buffer[5] = {gray(value), gray(value), gray(value), gray(value), gray(value)};
      duxlogic::blur(buffer, 5, static_cast<uint8_t>(amount));
      const uint32_t expected =
          gray((amount % 2u == 0u) ? value : value * 254u / 255u);
      for (int i = 0; i < 5; ++i) {
        if (buffer[i] != expected) {
          char message[64];
          snprintf(message, sizeof(message), "blur %u, valor %u, indice %d",
                   static_cast<unsigned>(amount), static_cast<unsigned>(value), i);
          TEST_ASSERT_EQUAL_HEX32_MESSAGE(expected, buffer[i], message);
        }
      }
    }
  }
}

void test_blur_mirrored_strip_gives_mirrored_result(void) {
  // Sin arrastre hacia ningun lado: blur(espejo(x)) == espejo(blur(x)).
  uint32_t random = 0x20261210UL;  // semilla
  for (int iteration = 0; iteration < 2000; ++iteration) {
    const uint16_t count = static_cast<uint16_t>(3u + nextRandom(random) % 30u);
    const uint8_t amount = static_cast<uint8_t>(1u + nextRandom(random) % 255u);
    uint32_t forward[32];
    uint32_t mirrored[32];
    for (uint16_t i = 0; i < count; ++i) {
      forward[i] = nextRandom(random);
      mirrored[count - 1 - i] = forward[i];
    }

    duxlogic::blur(forward, count, amount);
    duxlogic::blur(mirrored, count, amount);

    for (uint16_t i = 0; i < count; ++i) {
      if (forward[i] != mirrored[count - 1 - i]) {
        char message[64];
        snprintf(message, sizeof(message), "iteracion %d, n %u, blur %u, indice %u", iteration,
                 static_cast<unsigned>(count), static_cast<unsigned>(amount),
                 static_cast<unsigned>(i));
        TEST_ASSERT_EQUAL_HEX32_MESSAGE(forward[i], mirrored[count - 1 - i], message);
      }
    }
  }
}

void test_blur_does_not_allocate_memory(void) {
  static uint32_t buffer[65535];

  // Control: el contador ve una reserva hecha a proposito.
  g_allocationCount = 0;
  g_countAllocations = true;
  void *control = ::operator new[](16);
  g_countAllocations = false;
  ::operator delete[](control);
  TEST_ASSERT_EQUAL_UINT32(1u, g_allocationCount);

  const uint16_t counts[4] = {3, 5, 1024, 65535};
  const uint8_t amounts[4] = {1, 8, 128, 255};
  for (int c = 0; c < 4; ++c) {
    for (int a = 0; a < 4; ++a) {
      g_allocationCount = 0;
      g_countAllocations = true;
      duxlogic::blur(buffer, counts[c], amounts[a]);
      g_countAllocations = false;
      char message[48];
      snprintf(message, sizeof(message), "n %u, blur %u", static_cast<unsigned>(counts[c]),
               static_cast<unsigned>(amounts[a]));
      TEST_ASSERT_EQUAL_UINT32_MESSAGE(0u, g_allocationCount, message);
    }
  }
}

void test_blur_with_fewer_than_three_pixels_changes_nothing(void) {
  for (uint16_t count = 0; count < 3; ++count) {
    uint32_t buffer[3] = {0xFFFF8040UL, 0xAB000000UL, kCanary};
    duxlogic::blur(buffer, count, 128);
    TEST_ASSERT_EQUAL_HEX32(0xFFFF8040UL, buffer[0]);
    TEST_ASSERT_EQUAL_HEX32(0xAB000000UL, buffer[1]);
    TEST_ASSERT_EQUAL_HEX32(kCanary, buffer[2]);
  }
}

void test_blur_amount_zero_changes_nothing(void) {
  uint32_t buffer[3] = {0xFFFF8040UL, 0xAB000000UL, 0x010203UL};
  duxlogic::blur(buffer, 3, 0);
  const uint32_t expected[3] = {0xFFFF8040UL, 0xAB000000UL, 0x010203UL};
  TEST_ASSERT_EQUAL_HEX32_ARRAY(expected, buffer, 3);
}

void test_blur_amount_one_scales_by_254_and_clears_high_byte(void) {
  // B = 1: lateral 0, central 254, divisor 255.
  uint32_t buffer[3] = {0xFFFF8040UL, 0xAB000000UL, 0x010203UL};
  duxlogic::blur(buffer, 3, 1);
  const uint32_t expected[3] = {0x00FE7F3FUL, 0x000000UL, 0x000102UL};
  TEST_ASSERT_EQUAL_HEX32_ARRAY(expected, buffer, 3);
}

void test_blur_clears_high_byte_of_every_resulting_pixel(void) {
  const uint8_t amounts[6] = {1, 2, 8, 128, 254, 255};
  char message[32];
  for (int a = 0; a < 6; ++a) {
    uint32_t buffer[5] = {0xFF000000UL, 0xFFFFFFFFUL, 0xAB000000UL, 0x80123456UL, 0x01000000UL};
    duxlogic::blur(buffer, 5, amounts[a]);
    snprintf(message, sizeof(message), "blur %u", static_cast<unsigned>(amounts[a]));
    for (int i = 0; i < 5; ++i) {
      TEST_ASSERT_EQUAL_HEX32_MESSAGE(0u, buffer[i] >> 24, message);
    }
  }
}

void test_blur_with_null_does_nothing(void) {
  duxlogic::blur(nullptr, 0, 128);
  duxlogic::blur(nullptr, 5, 128);
  duxlogic::blur(nullptr, 65535, 255);
  TEST_PASS();
}

void test_blur_largest_strip_stays_uniform_and_in_bounds(void) {
  static uint32_t buffer[65537];
  const uint8_t amounts[2] = {128, 129};
  const uint32_t expected[2] = {0xFFFFFFUL, 0xFEFEFEUL};  // suma de pesos 255 y 254
  for (int a = 0; a < 2; ++a) {
    for (uint32_t i = 0; i < 65535u; ++i) {
      buffer[i] = 0xFFFFFFUL;
    }
    buffer[65535] = kCanary;
    buffer[65536] = kCanary;
    duxlogic::blur(buffer, 65535, amounts[a]);
    for (uint32_t i = 0; i < 65535u; ++i) {
      if (buffer[i] != expected[a]) {
        TEST_ASSERT_EQUAL_HEX32(expected[a], buffer[i]);
      }
    }
    TEST_ASSERT_EQUAL_HEX32(kCanary, buffer[65535]);
    TEST_ASSERT_EQUAL_HEX32(kCanary, buffer[65536]);
  }
}

void test_blur_random_strips_match_rn2_and_stay_in_bounds(void) {
  uint32_t random = 0x20261201UL;  // semilla
  for (int iteration = 0; iteration < 4000; ++iteration) {
    const uint16_t count = static_cast<uint16_t>(nextRandom(random) % 33u);
    const uint8_t amount = static_cast<uint8_t>(nextRandom(random) & 0xFFu);
    uint32_t original[32];
    uint32_t buffer[34];
    buffer[0] = kCanary;
    for (uint16_t i = 0; i < count; ++i) {
      original[i] = nextRandom(random);
      buffer[1 + i] = original[i];
    }
    buffer[1 + count] = kCanary;

    duxlogic::blur(buffer + 1, count, amount);

    char message[64];
    snprintf(message, sizeof(message), "iteracion %d, n %u, blur %u", iteration,
             static_cast<unsigned>(count), static_cast<unsigned>(amount));
    TEST_ASSERT_EQUAL_HEX32_MESSAGE(kCanary, buffer[0], message);
    TEST_ASSERT_EQUAL_HEX32_MESSAGE(kCanary, buffer[1 + count], message);
    for (uint16_t i = 0; i < count; ++i) {
      if (count < 3 || amount == 0) {
        TEST_ASSERT_EQUAL_HEX32_MESSAGE(original[i], buffer[1 + i], message);
        continue;
      }
      TEST_ASSERT_EQUAL_HEX32_MESSAGE(expectedBlurPixel(original, count, i, amount),
                                      buffer[1 + i], message);
    }
  }
}

// ---------------------------------------------------------------------------
// C-4 · ganancia reactiva (T-11; RF-6, RN-4; corrige Z-7)
// ---------------------------------------------------------------------------

struct GainLimits {
  float minGain;
  float maxGain;
};

// Limites validos (min <= max): los de la firma, estrechos, iguales, anchos y los antiguos.
const GainLimits kGainLimits[10] = {
    {0.30f, 1.30f}, {1.00f, 1.00f}, {0.50f, 0.90f}, {0.00f, 1.00f},  {0.00f, 0.00f},
    {0.05f, 3.00f}, {0.20f, 2.40f}, {0.25f, 1.00f}, {1.31f, 2.00f}, {0.00f, 100.0f},
};

void test_gain_is_one_when_not_reactive(void) {
  const uint8_t levels[4] = {0, 64, 128, 255};
  for (int i = 0; i < 4; ++i) {
    for (int l = 0; l < 10; ++l) {
      TEST_ASSERT_FLOAT_WITHIN(
          0.000001f, 1.0f,
          duxlogic::reactiveGain(false, levels[i], kGainLimits[l].minGain,
                                 kGainLimits[l].maxGain));
    }
  }
}

void test_gain_default_limits_go_from_030_to_130(void) {
  const uint8_t levels[6] = {0, 1, 64, 128, 254, 255};
  const float expected[6] = {0.30f, 0.347468f, 0.767522f, 0.984492f, 1.297841f, 1.30f};
  char message[32];
  for (int i = 0; i < 6; ++i) {
    snprintf(message, sizeof(message), "audio %u", static_cast<unsigned>(levels[i]));
    TEST_ASSERT_FLOAT_WITHIN_MESSAGE(0.0001f, expected[i],
                                     duxlogic::reactiveGain(true, levels[i], 0.30f, 1.30f),
                                     message);
  }
}

void test_gain_is_caller_min_in_silence_and_caller_max_at_full_audio(void) {
  char message[48];
  for (int l = 0; l < 10; ++l) {
    const GainLimits &limits = kGainLimits[l];
    snprintf(message, sizeof(message), "limites %d", l);
    TEST_ASSERT_FLOAT_WITHIN_MESSAGE(
        0.00001f, limits.minGain,
        duxlogic::reactiveGain(true, 0, limits.minGain, limits.maxGain), message);
    TEST_ASSERT_FLOAT_WITHIN_MESSAGE(
        0.0001f, limits.maxGain,
        duxlogic::reactiveGain(true, 255, limits.minGain, limits.maxGain), message);
  }
}

void test_gain_keeps_the_curve_between_narrow_limits(void) {
  TEST_ASSERT_FLOAT_WITHIN(0.0001f, 0.687009f, duxlogic::reactiveGain(true, 64, 0.50f, 0.90f));
  TEST_ASSERT_FLOAT_WITHIN(0.0001f, 0.773797f, duxlogic::reactiveGain(true, 128, 0.50f, 0.90f));
}

void test_gain_keeps_the_curve_between_wide_limits(void) {
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 1.429189f, duxlogic::reactiveGain(true, 64, 0.05f, 3.00f));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 2.069252f, duxlogic::reactiveGain(true, 128, 0.05f, 3.00f));
}

void test_gain_stays_within_caller_limits_and_never_decreases(void) {
  for (int l = 0; l < 10; ++l) {
    const GainLimits &limits = kGainLimits[l];
    const float tolerance = 0.00001f * (1.0f + limits.maxGain);
    float previous = limits.minGain - tolerance;
    for (int level = 0; level <= 255; ++level) {
      const float gain = duxlogic::reactiveGain(true, static_cast<uint8_t>(level),
                                                limits.minGain, limits.maxGain);
      if (!(gain >= limits.minGain - tolerance && gain <= limits.maxGain + tolerance &&
            gain >= previous - tolerance)) {
        char message[80];
        snprintf(message, sizeof(message), "limites %d, audio %d, ganancia %ld/1000000", l,
                 level, static_cast<long>(gain * 1000000.0f));
        TEST_FAIL_MESSAGE(message);
      }
      previous = gain;
    }
  }
}

void test_gain_random_limits_stay_within_range(void) {
  uint32_t random = 0x20261211UL;  // semilla
  for (int iteration = 0; iteration < 100000; ++iteration) {
    const float a = static_cast<float>(nextRandom(random) % 5001u) / 1000.0f;
    const float b = static_cast<float>(nextRandom(random) % 5001u) / 1000.0f;
    const float minGain = (a < b) ? a : b;
    const float maxGain = (a < b) ? b : a;
    const uint8_t audio = static_cast<uint8_t>(nextRandom(random) & 0xFFu);
    const float gain = duxlogic::reactiveGain(true, audio, minGain, maxGain);
    if (!(gain >= minGain - 0.00005f && gain <= maxGain + 0.00005f)) {
      char message[80];
      snprintf(message, sizeof(message), "iteracion %d: min %ld, max %ld (milesimas), audio %u",
               iteration, static_cast<long>(minGain * 1000.0f),
               static_cast<long>(maxGain * 1000.0f), static_cast<unsigned>(audio));
      TEST_FAIL_MESSAGE(message);
    }
  }
}

void test_gain_with_inverted_limits_stays_finite(void) {
  // La especificacion no dice que hacer con min > max (R1): solo se exige un numero finito.
  for (int level = 0; level <= 255; ++level) {
    TEST_ASSERT_TRUE(isfinite(
        duxlogic::reactiveGain(true, static_cast<uint8_t>(level), 1.30f, 0.30f)));
  }
}

// ---------------------------------------------------------------------------
// C-4 · escala con tope en el brillo elegido (T-11; RF-6, RN-4, PA-16, PA-17)
// ---------------------------------------------------------------------------

// Adaptador unico a duxlogic::scaleColorFloat (ver la cabecera). La primera plantilla usa la
// firma con el brillo elegido; si no existe, la segunda llama a la de hoy, sin tope.
template <typename Color>
auto scaleFloatImpl(Color color, float gain, uint8_t brightness, bool reactive, uint8_t audio, int)
    -> decltype(duxlogic::scaleColorFloat(color, gain, brightness, reactive, audio)) {
  return duxlogic::scaleColorFloat(color, gain, brightness, reactive, audio);
}

template <typename Color>
uint32_t scaleFloatImpl(Color color, float gain, uint8_t, bool reactive, uint8_t audio, long) {
  return duxlogic::scaleColorFloat(color, gain, reactive, audio);
}

uint32_t scaleFloat(uint32_t color, float gain, uint8_t brightness, bool reactive, uint8_t audio) {
  return scaleFloatImpl(color, gain, brightness, reactive, audio, 0);
}

// Falla si algun canal pasa de floor(canal * brillo / 255), calculado en enteros, o si el byte
// alto no es 0: la ganancia total aplicada nunca supera B / 255.
void assertUnderCap(uint32_t color, uint32_t result, uint32_t brightness, const char *context,
                    int first, int second) {
  bool ok = (result >> 24) == 0;
  for (int shift = 0; shift <= 16; shift += 8) {
    ok = ok && channel(result, shift) <= channel(color, shift) * brightness / 255u;
  }
  if (!ok) {
    char message[128];
    snprintf(message, sizeof(message), "%s %d / %d: color %06lX, brillo %u, sale %08lX", context,
             first, second, static_cast<unsigned long>(color & 0xFFFFFFu),
             static_cast<unsigned>(brightness), static_cast<unsigned long>(result));
    TEST_FAIL_MESSAGE(message);
  }
}

struct ScaleRow {
  bool reactive;
  uint8_t audio;
  uint32_t expected[4];  // brillo 30, 50, 128, 255
};

const uint8_t kBrightness[4] = {30, 50, 128, 255};

// Reactivo: B/255 * min(1, ganancia reactiva con 0,30 y 1,30). Sin reactivo: como siempre.
const ScaleRow kScaleTable[8] = {
    {false, 0, {0x170B05UL, 0x271309UL, 0x643219UL, 0xC86432UL}},
    {false, 64, {0x170B05UL, 0x271309UL, 0x643219UL, 0xC86432UL}},
    {false, 128, {0x170B05UL, 0x271309UL, 0x643219UL, 0xC86432UL}},
    {false, 255, {0x170B05UL, 0x271309UL, 0x643219UL, 0xC86432UL}},
    {true, 0, {0x070301UL, 0x0B0502UL, 0x1E0F07UL, 0x3C1E0FUL}},
    {true, 64, {0x120904UL, 0x1E0F07UL, 0x4D2613UL, 0x994C26UL}},
    {true, 128, {0x170B05UL, 0x261309UL, 0x623118UL, 0xC46231UL}},
    {true, 255, {0x170B05UL, 0x271309UL, 0x643219UL, 0xC86432UL}},
};

void test_scale_color_table(void) {
  char message[64];
  for (int row = 0; row < 8; ++row) {
    const ScaleRow &r = kScaleTable[row];
    for (int col = 0; col < 4; ++col) {
      snprintf(message, sizeof(message), "reactivo %d, audio %u, brillo %u", r.reactive ? 1 : 0,
               static_cast<unsigned>(r.audio), static_cast<unsigned>(kBrightness[col]));
      TEST_ASSERT_EQUAL_HEX32_MESSAGE(
          r.expected[col],
          duxlogic::scaleColor(kBaseColor, kBrightness[col], r.reactive, r.audio), message);
    }
  }
}

void test_scale_color_float_table(void) {
  char message[64];
  for (int row = 0; row < 8; ++row) {
    const ScaleRow &r = kScaleTable[row];
    for (int col = 0; col < 4; ++col) {
      const float gain = static_cast<float>(kBrightness[col]) / 255.0f;
      snprintf(message, sizeof(message), "reactivo %d, audio %u, brillo %u", r.reactive ? 1 : 0,
               static_cast<unsigned>(r.audio), static_cast<unsigned>(kBrightness[col]));
      TEST_ASSERT_EQUAL_HEX32_MESSAGE(
          r.expected[col],
          scaleFloat(kBaseColor, gain, kBrightness[col], r.reactive, r.audio), message);
    }
  }
}

void test_scale_color_audio_neighbours_of_limits(void) {
  TEST_ASSERT_EQUAL_HEX32(0x452211UL, duxlogic::scaleColor(kBaseColor, 255, true, 1));
  TEST_ASSERT_EQUAL_HEX32(0x271309UL, duxlogic::scaleColor(kBaseColor, 50, true, 254));
}

void test_scale_color_never_exceeds_chosen_brightness(void) {
  // Todos los brillos y niveles de audio (incluye B en {30, 50, 255}); byte alto de entrada sucio.
  const uint32_t colors[3] = {0xFFFFFFFFUL, 0xABC86432UL, 0xFF8040FFUL};
  for (int c = 0; c < 3; ++c) {
    for (int brightness = 0; brightness <= 255; ++brightness) {
      for (int audio = 0; audio <= 255; ++audio) {
        const uint32_t result =
            duxlogic::scaleColor(colors[c], static_cast<uint8_t>(brightness), true,
                                 static_cast<uint8_t>(audio));
        assertUnderCap(colors[c], result, static_cast<uint32_t>(brightness),
                       "scaleColor, color / audio", c, audio);
      }
    }
  }
}

void test_scale_color_and_float_reach_the_cap_at_full_audio(void) {
  // El tope no oscurece de mas: con audio 255 sale el brillo elegido (como mucho un paso menos
  // por el truncado en coma flotante).
  for (int brightness = 0; brightness <= 255; ++brightness) {
    const uint8_t b = static_cast<uint8_t>(brightness);
    const uint32_t fromByte = duxlogic::scaleColor(0xFFFFFFUL, b, true, 255);
    const uint32_t fromFloat =
        scaleFloat(0xFFFFFFUL, static_cast<float>(brightness) / 255.0f, b, true, 255);
    for (int shift = 0; shift <= 16; shift += 8) {
      const uint32_t values[2] = {channel(fromByte, shift), channel(fromFloat, shift)};
      for (int v = 0; v < 2; ++v) {
        if (values[v] > static_cast<uint32_t>(brightness) ||
            values[v] + 1u < static_cast<uint32_t>(brightness)) {
          char message[64];
          snprintf(message, sizeof(message), "%s, brillo %d, sale %u",
                   v == 0 ? "scaleColor" : "scaleColorFloat", brightness,
                   static_cast<unsigned>(values[v]));
          TEST_FAIL_MESSAGE(message);
        }
      }
    }
  }
}

void test_scale_float_stellar_twinkle_at_brightness_50(void) {
  // Prueba pedida por RF-6: factor 1,35 de Stellar Twinkle a B = 50.
  const float gain = 1.35f * (50.0f / 255.0f);
  TEST_ASSERT_EQUAL_HEX32(0x271309UL, scaleFloat(kBaseColor, gain, 50, true, 255));
  TEST_ASSERT_EQUAL_HEX32(0x271309UL, scaleFloat(kBaseColor, gain, 50, true, 64));
  // 1,35 x 0,619 = 0,836 del brillo: por debajo del tope no se recorta el factor por separado.
  TEST_ASSERT_EQUAL_HEX32(0x201008UL, scaleFloat(kBaseColor, gain, 50, true, 32));
  // 1,35 x 0,30 = 0,405 del brillo.
  TEST_ASSERT_EQUAL_HEX32(0x0F0703UL, scaleFloat(kBaseColor, gain, 50, true, 0));
}

void test_scale_float_stellar_twinkle_formulas_never_exceed_brightness_50(void) {
  // Las tres ganancias que calcula EffectStellarTwinkle::renderFrame, con todo el audio.
  const float levels[3] = {0.0f, 0.5f, 1.0f};
  const float gain = 50.0f / 255.0f;
  for (int audio = 0; audio <= 255; ++audio) {
    const float audio01 = static_cast<float>(audio) / 255.0f;
    for (int l = 0; l < 3; ++l) {
      const float level = levels[l];
      const float flash = 0.65f + 0.35f * level + 0.35f * audio01;
      const float sparkle = 0.45f + 0.55f * level;
      const float gains[3] = {
          flash * gain,
          gain * (0.10f + 0.16f * (1.0f - level) + 0.08f),
          sparkle * gain * (1.0f + 0.35f * audio01),
      };
      for (int g = 0; g < 3; ++g) {
        const uint32_t result =
            scaleFloat(0xFFFFFFUL, gains[g], 50, true, static_cast<uint8_t>(audio));
        assertUnderCap(0xFFFFFFUL, result, 50u, "Stellar Twinkle, ganancia / audio", g, audio);
      }
    }
  }
}

void test_scale_float_never_exceeds_chosen_brightness_for_any_factor(void) {
  // Factores de los efectos (hasta 1,35) y valores hostiles por encima.
  const float factors[11] = {0.08f,  0.5f,  0.999f,  1.0f,    1.001f, 1.35f,
                             2.0f,   10.0f, 255.0f,  1.0e30f, INFINITY};
  const uint8_t brightness[8] = {0, 1, 30, 50, 128, 254, 255, 77};
  const uint32_t colors[2] = {0xFFFFFFFFUL, 0xABC86432UL};
  for (int c = 0; c < 2; ++c) {
    for (int b = 0; b < 8; ++b) {
      for (int f = 0; f < 11; ++f) {
        // B = 0 por infinito es NaN: no es una ganancia que la especificacion defina.
        if (brightness[b] == 0 && isinf(factors[f])) {
          continue;
        }
        const float gain = factors[f] * (static_cast<float>(brightness[b]) / 255.0f);
        for (int audio = 0; audio <= 255; ++audio) {
          const uint32_t result = scaleFloat(colors[c], gain, brightness[b], true,
                                             static_cast<uint8_t>(audio));
          assertUnderCap(colors[c], result, brightness[b], "factor / audio", f, audio);
        }
      }
    }
  }
}

void test_scale_float_caps_when_gain_does_not_match_brightness(void) {
  // El tope sale del brillo elegido, no de la ganancia que pide el llamador.
  const uint8_t brightness[4] = {0, 30, 50, 254};
  for (int b = 0; b < 4; ++b) {
    for (int audio = 0; audio <= 255; ++audio) {
      const uint32_t result =
          scaleFloat(0xFFFFFFUL, 1.0f, brightness[b], true, static_cast<uint8_t>(audio));
      assertUnderCap(0xFFFFFFUL, result, brightness[b], "ganancia 1, indice / audio", b, audio);
    }
  }
}

void test_scale_float_applies_the_cap_after_the_reactive_gain(void) {
  // 2,0 x 0,30 = 0,60 del brillo. Recortar el factor antes daria 0,30 (0x0B0502).
  const float gain = 2.0f * (50.0f / 255.0f);
  TEST_ASSERT_EQUAL_HEX32(0x170B05UL, scaleFloat(kBaseColor, gain, 50, true, 0));
}

void test_scale_float_music_can_raise_a_pixel_up_to_the_cap(void) {
  // PA-17: factor 0,5 a B = 50. Sin audio reactivo 0,50; con audio 255, 0,65 del brillo.
  const float gain = 0.5f * (50.0f / 255.0f);
  TEST_ASSERT_EQUAL_HEX32(0x130904UL, scaleFloat(kBaseColor, gain, 50, false, 255));
  TEST_ASSERT_EQUAL_HEX32(0x190C06UL, scaleFloat(kBaseColor, gain, 50, true, 255));
  // PA-16: en silencio, 0,5 x 0,30 = 0,15 del brillo.
  TEST_ASSERT_EQUAL_HEX32(0x050201UL, scaleFloat(kBaseColor, gain, 50, true, 0));
}

void test_scale_float_never_decreases_with_audio_level(void) {
  const float gain = 1.35f * (50.0f / 255.0f);
  uint32_t previous = 0;
  for (int audio = 0; audio <= 255; ++audio) {
    const uint32_t result =
        scaleFloat(0xFFFFFFUL, gain, 50, true, static_cast<uint8_t>(audio));
    TEST_ASSERT_TRUE(channel(result, 0) >= previous);
    previous = channel(result, 0);
  }
  TEST_ASSERT_TRUE(previous >= 49u && previous <= 50u);
}

void test_scale_float_random_inputs_match_rn4(void) {
  // Oraculo en doble precision: min(B/255, max(0, ganancia * reactiva)), canal truncado. Un paso
  // de margen por la coma flotante; el tope se exige sin margen.
  uint32_t random = 0x20261212UL;  // semilla
  for (int iteration = 0; iteration < 200000; ++iteration) {
    const uint32_t color = nextRandom(random);
    const float gain =
        static_cast<float>(static_cast<int>(nextRandom(random) % 4001u) - 1000) / 1000.0f;
    const uint8_t brightness = static_cast<uint8_t>(nextRandom(random) & 0xFFu);
    const uint8_t audio = static_cast<uint8_t>(nextRandom(random) & 0xFFu);

    double applied = static_cast<double>(gain) * (0.30 + pow(audio / 255.0, 0.55));
    const double cap = brightness / 255.0;
    applied = applied < 0.0 ? 0.0 : (applied > cap ? cap : applied);

    const uint32_t result = scaleFloat(color, gain, brightness, true, audio);
    assertUnderCap(color, result, brightness, "azar, iteracion / audio", iteration, audio);
    for (int shift = 0; shift <= 16; shift += 8) {
      const int expected = static_cast<int>(channel(color, shift) * applied);
      const int actual = static_cast<int>(channel(result, shift));
      if (actual < expected - 1 || actual > expected + 1) {
        char message[96];
        snprintf(message, sizeof(message),
                 "iteracion %d: ganancia %ld/1000, brillo %u, audio %u, canal %d y no %d",
                 iteration, static_cast<long>(gain * 1000.0f),
                 static_cast<unsigned>(brightness), static_cast<unsigned>(audio), actual,
                 expected);
        TEST_FAIL_MESSAGE(message);
      }
    }
  }
}

void test_scale_float_without_reactive_audio_ignores_the_cap(void) {
  // "Con reactiveToAudio apagado el resultado no cambia": ni tope ni ganancia reactiva.
  const uint8_t levels[3] = {0, 128, 255};
  for (int i = 0; i < 3; ++i) {
    TEST_ASSERT_EQUAL_HEX32(
        0x341A0DUL, scaleFloat(kBaseColor, 1.35f * (50.0f / 255.0f), 50, false, levels[i]));
    TEST_ASSERT_EQUAL_HEX32(0xC86432UL, scaleFloat(kBaseColor, 1.0f, 30, false, levels[i]));
    TEST_ASSERT_EQUAL_HEX32(0xC86432UL, scaleFloat(kBaseColor, 2.0f, 0, false, levels[i]));
    TEST_ASSERT_EQUAL_HEX32(0x643219UL, scaleFloat(kBaseColor, 0.5f, 0, false, levels[i]));
  }
}

void test_scale_color_without_reactive_audio_keeps_brightness_scale(void) {
  // canal * B / 255 truncado; un paso menos solo si el valor exacto es entero (coma flotante).
  for (uint32_t value = 0; value <= 255; ++value) {
    for (uint32_t brightness = 0; brightness <= 255; ++brightness) {
      const uint32_t result = duxlogic::scaleColor(
          gray(value), static_cast<uint8_t>(brightness), false,
          static_cast<uint8_t>((value + brightness) & 0xFFu));
      const uint32_t exact = value * brightness / 255u;
      const bool integral = (value * brightness) % 255u == 0u;
      const uint32_t actual = channel(result, 0);
      if (result != gray(actual) ||
          !(actual == exact || (integral && actual + 1u == exact))) {
        char message[64];
        snprintf(message, sizeof(message), "valor %u, brillo %u, sale %08lX",
                 static_cast<unsigned>(value), static_cast<unsigned>(brightness),
                 static_cast<unsigned long>(result));
        TEST_FAIL_MESSAGE(message);
      }
    }
  }
}

void test_scale_float_clamps_out_of_range_gains(void) {
  const float zeroOrLess[4] = {0.0f, -0.5f, -1000.0f, -INFINITY};
  const float oneOrMore[4] = {1.0f, 1.35f, 1.0e30f, INFINITY};
  const uint8_t levels[3] = {0, 128, 255};
  for (int i = 0; i < 4; ++i) {
    for (int l = 0; l < 3; ++l) {
      TEST_ASSERT_EQUAL_HEX32(0u, scaleFloat(0xFFFFFFUL, zeroOrLess[i], 50, false, levels[l]));
      TEST_ASSERT_EQUAL_HEX32(0u, scaleFloat(0xFFFFFFUL, zeroOrLess[i], 50, true, levels[l]));
      TEST_ASSERT_EQUAL_HEX32(0xFFFFFFUL,
                              scaleFloat(0xFFFFFFUL, oneOrMore[i], 50, false, levels[l]));
      TEST_ASSERT_EQUAL_HEX32(0x271309UL,
                              scaleFloat(kBaseColor, oneOrMore[i] * 4.0f, 50, true, levels[l]));
    }
  }
}

void test_scale_extremes_and_high_byte(void) {
  TEST_ASSERT_EQUAL_HEX32(0u, duxlogic::scaleColor(0xFFFFFFUL, 0, false, 255));
  TEST_ASSERT_EQUAL_HEX32(0u, duxlogic::scaleColor(0xFFFFFFUL, 0, true, 255));
  TEST_ASSERT_EQUAL_HEX32(0u, duxlogic::scaleColor(0u, 255, true, 255));
  TEST_ASSERT_EQUAL_HEX32(0xFFFFFFUL, duxlogic::scaleColor(0xFFFFFFUL, 255, false, 0));
  TEST_ASSERT_EQUAL_HEX32(0x00FFFFFFUL, duxlogic::scaleColor(0xFFFFFFFFUL, 255, false, 0));
  TEST_ASSERT_EQUAL_HEX32(0x00FFFFFFUL, duxlogic::scaleColor(0xFFFFFFFFUL, 255, true, 255));
  TEST_ASSERT_EQUAL_HEX32(0x00FFFFFFUL, scaleFloat(0xFFFFFFFFUL, 1.0f, 255, false, 0));
  TEST_ASSERT_EQUAL_HEX32(0x00FFFFFFUL, scaleFloat(0xFFFFFFFFUL, 1.0f, 255, true, 255));
  TEST_ASSERT_EQUAL_HEX32(0u, scaleFloat(0xFFFFFFFFUL, 1.0f, 0, true, 255));
}

}  // namespace

int main(int, char **) {
  UNITY_BEGIN();

  RUN_TEST(test_add_200_plus_100_saturates_to_255);
  RUN_TEST(test_add_100_plus_100_is_200);
  RUN_TEST(test_add_0_plus_255_is_255_in_both_orders);
  RUN_TEST(test_add_around_the_255_boundary);
  RUN_TEST(test_add_table_at_limits_0_127_128_255);
  RUN_TEST(test_add_saturates_each_channel_independently);
  RUN_TEST(test_add_has_no_carry_between_channels);
  RUN_TEST(test_add_clears_high_byte);
  RUN_TEST(test_add_every_pair_of_channel_values_saturates);
  RUN_TEST(test_add_repeated_accumulation_never_darkens_and_stays_at_255);
  RUN_TEST(test_add_random_pairs_saturate_and_commute);

  RUN_TEST(test_clear_writes_exact_color_and_only_count_pixels);
  RUN_TEST(test_clear_stores_color_as_received_including_high_byte);
  RUN_TEST(test_clear_with_zero_count_or_null_does_nothing);

  RUN_TEST(test_fade_table_of_amounts);
  RUN_TEST(test_fade_treats_each_pixel_independently_and_respects_count);
  RUN_TEST(test_fade_clears_high_byte_even_with_amount_zero);
  RUN_TEST(test_fade_every_value_and_amount_truncates);
  RUN_TEST(test_fade_with_zero_count_or_null_does_nothing);

  RUN_TEST(test_blur_isolated_pixel_in_center);
  RUN_TEST(test_blur_isolated_pixel_at_first_index);
  RUN_TEST(test_blur_isolated_pixel_at_last_index);
  RUN_TEST(test_blur_isolated_pixel_neighbours_match_for_every_value_and_amount);
  RUN_TEST(test_blur_reads_original_neighbours_not_already_blurred_ones);
  RUN_TEST(test_blur_minimum_size_of_three_pixels_is_applied);
  RUN_TEST(test_blur_uniform_strip_keeps_value_with_even_amount_and_uses_254_with_odd);
  RUN_TEST(test_blur_mirrored_strip_gives_mirrored_result);
  RUN_TEST(test_blur_does_not_allocate_memory);
  RUN_TEST(test_blur_with_fewer_than_three_pixels_changes_nothing);
  RUN_TEST(test_blur_amount_zero_changes_nothing);
  RUN_TEST(test_blur_amount_one_scales_by_254_and_clears_high_byte);
  RUN_TEST(test_blur_clears_high_byte_of_every_resulting_pixel);
  RUN_TEST(test_blur_with_null_does_nothing);
  RUN_TEST(test_blur_largest_strip_stays_uniform_and_in_bounds);
  RUN_TEST(test_blur_random_strips_match_rn2_and_stay_in_bounds);

  RUN_TEST(test_gain_is_one_when_not_reactive);
  RUN_TEST(test_gain_default_limits_go_from_030_to_130);
  RUN_TEST(test_gain_is_caller_min_in_silence_and_caller_max_at_full_audio);
  RUN_TEST(test_gain_keeps_the_curve_between_narrow_limits);
  RUN_TEST(test_gain_keeps_the_curve_between_wide_limits);
  RUN_TEST(test_gain_stays_within_caller_limits_and_never_decreases);
  RUN_TEST(test_gain_random_limits_stay_within_range);
  RUN_TEST(test_gain_with_inverted_limits_stays_finite);
  RUN_TEST(test_scale_color_table);
  RUN_TEST(test_scale_color_float_table);
  RUN_TEST(test_scale_color_audio_neighbours_of_limits);
  RUN_TEST(test_scale_color_never_exceeds_chosen_brightness);
  RUN_TEST(test_scale_color_and_float_reach_the_cap_at_full_audio);
  RUN_TEST(test_scale_float_stellar_twinkle_at_brightness_50);
  RUN_TEST(test_scale_float_stellar_twinkle_formulas_never_exceed_brightness_50);
  RUN_TEST(test_scale_float_never_exceeds_chosen_brightness_for_any_factor);
  RUN_TEST(test_scale_float_caps_when_gain_does_not_match_brightness);
  RUN_TEST(test_scale_float_applies_the_cap_after_the_reactive_gain);
  RUN_TEST(test_scale_float_music_can_raise_a_pixel_up_to_the_cap);
  RUN_TEST(test_scale_float_never_decreases_with_audio_level);
  RUN_TEST(test_scale_float_random_inputs_match_rn4);
  RUN_TEST(test_scale_float_without_reactive_audio_ignores_the_cap);
  RUN_TEST(test_scale_color_without_reactive_audio_keeps_brightness_scale);
  RUN_TEST(test_scale_float_clamps_out_of_range_gains);
  RUN_TEST(test_scale_extremes_and_high_byte);

  return UNITY_END();
}
