// Version: 1.0.0
// Ultima modificacion: 2026-12-02 14:28 +01:00
// Funcion: prueba de humo del entorno native (T-07; RF-30, RNF-6; DA-12).
//
// Solo comprueba que [env:native] compila y enlaza la libreria local dux_logic sin el
// framework de la placa. No fija ninguna API de la libreria.
// Es solo para native: pio test -e native

// dux_logic.h va primero (debe compilar sin includes previos) y dos veces (guarda de inclusion).
#include <dux_logic.h>
#include <dux_logic.h>

#include <stdint.h>
#include <unity.h>

void setUp(void) {}
void tearDown(void) {}

static void test_dux_logic_compiles_and_links_in_native(void) {
    TEST_PASS();
}

static void test_native_does_not_inherit_board_framework(void) {
#if defined(ARDUINO) || defined(ESP_PLATFORM)
    TEST_FAIL_MESSAGE("native hereda el framework o la plataforma de la placa (ARDUINO o ESP_PLATFORM definidos)");
#else
    TEST_PASS();
#endif
}

// DA-12: native fija el mismo -std que la placa (gnu++11), para que lo que no compile
// en la placa falle primero en el host.
static void test_native_uses_board_cpp_standard(void) {
    TEST_ASSERT_EQUAL_INT32(201103L, static_cast<int32_t>(__cplusplus));
}

int main(int, char **) {
    UNITY_BEGIN();
    RUN_TEST(test_dux_logic_compiles_and_links_in_native);
    RUN_TEST(test_native_does_not_inherit_board_framework);
    RUN_TEST(test_native_uses_board_cpp_standard);
    return UNITY_END();
}
