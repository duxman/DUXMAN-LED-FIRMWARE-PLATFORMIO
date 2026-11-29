// Prueba de humo del entorno native (T-07; RF-30, RNF-6; DA-12).
// Solo comprueba que [env:native] compila y enlaza la libreria local dux_logic sin el
// framework de la placa. No fija ninguna API de la libreria.
// Es solo para native: pio test -e native

// dux_logic.h va primero (debe compilar sin includes previos) y dos veces (guarda de inclusion).
#include <dux_logic.h>
#include <dux_logic.h>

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

int main(int, char **) {
    UNITY_BEGIN();
    RUN_TEST(test_dux_logic_compiles_and_links_in_native);
    RUN_TEST(test_native_does_not_inherit_board_framework);
    return UNITY_END();
}
