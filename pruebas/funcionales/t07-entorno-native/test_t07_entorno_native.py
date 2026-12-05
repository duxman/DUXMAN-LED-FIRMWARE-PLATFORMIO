"""Pruebas de T-07 (RF-30, RNF-6, DT-15; DA-2, DA-12): entorno native y libreria dux_logic.

Version: 1.0.0
Ultima modificacion: 2026-12-02 14:28 +01:00
Funcion: comprobar los criterios de T-07 sobre platformio.ini, la libreria dux_logic y "pio test -e native".

Cada prueba sale de un criterio de "Hecho cuando" o de las notas de la ficha
(doc/tareas/2026-11-28-efectos-y-gpio.md). Zona del Probador.

    py -3 -m unittest discover -s pruebas/funcionales/t07-entorno-native -v

No cubre aqui (se verifica aparte, como dice la ficha): "pio run -e esp32dev" y el diff de
"pio project config --json-output". La foto de env:esp32dev de abajo es el "antes" tomado de
platformio.ini sin la tarea hecha.
"""
import configparser
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[3]
INI = ROOT / "platformio.ini"
LIB = ROOT / "firmware" / "lib" / "dux_logic"

# -std de la placa (espressif32@6.9.0 + arduino), visto en la compilacion de .pio/build/esp32dev.
BOARD_STD = "-std=gnu++11"

PLATFORMIO_BEFORE = {
    "default_envs": ["esp32dev"],
    "src_dir": ["firmware/src"],
    "include_dir": ["firmware/include"],
    "test_dir": ["firmware/test"],
    "monitor_dir": ["monitor"],
}

BOARD_LIB_DEPS = [
    "bblanchon/ArduinoJson @ ^7.0.4",
    "fastled/FastLED @ ^3.9.13",
    "makuna/NeoPixelBus @ ^2.8.3",
]

# Version y fecha se normalizan: las sube tools/version.py y no son de esta tarea.
ESP32DEV_BEFORE = {
    "platform": ["espressif32@6.9.0"],
    "framework": ["arduino"],
    "monitor_speed": ["115200"],
    "board_build.partitions": ["huge_app.csv"],
    "board_build.filesystem": ["littlefs"],
    "lib_deps": BOARD_LIB_DEPS,
    "upload_port": ["COM4"],
    "monitor_port": ["COM4"],
    "monitor_filters": ["time, log2file"],
    "board": ["esp32dev"],
    "lib_ignore": ["FastLED", "I2S"],
    "build_flags": [
        "-D DUX_LED_BACKEND=1",
        '-D DUX_PROFILE_NAME=\\"esp32dev\\"',
        "-D DUX_LED_PIN=5",
        "-D DUX_LED_COUNT=60",
        "-D DUX_FW_VERSION=*",
        "-D DUX_FW_DATE=*",
        '-D DUX_FW_BRANCH=\\"main\\"',
    ],
}

COMMENTED_ENVS = {
    "env:esp32c3supermini",
    "env:esp32s3",
    "env:esp32c3supermini_neopixelbus",
    "env:esp32c3supermini_fastled",
    "env:esp32c3supermini_digital",
    "env:upload_esp32c3supermini",
    "env:upload_esp32dev",
    "env:upload_esp32s3",
}

ALLOWED_SYSTEM_INCLUDES = {"stdint.h", "stddef.h", "string.h", "math.h"}


def read_ini():
    parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
    parser.read_string(INI.read_text(encoding="utf-8-sig"))
    return parser


def as_list(value):
    return [line.strip() for line in value.splitlines() if line.strip()]


def resolve(parser, section):
    """Opciones efectivas: la seccion, despues sus "extends" y, por debajo de todo, [env]."""

    def chain(name, seen):
        if name in seen or not parser.has_section(name):
            raise AssertionError(f"extends roto o circular en [{name}] de platformio.ini")
        own = dict(parser.items(name))
        merged = {}
        parents = [p.strip() for p in own.pop("extends", "").replace("\n", ",").split(",") if p.strip()]
        for parent in parents:
            merged.update(chain(parent, seen | {name}))
        merged.update(own)
        return merged

    options = {}
    if section.startswith("env:") and parser.has_section("env"):
        options.update(chain("env", set()))
    options.update(chain(section, set()))

    def expand(value, depth=0):
        def replace(match):
            source, option = match.group(1), match.group(2)
            if depth > 10 or not parser.has_option(source, option):
                raise AssertionError(f"interpolacion no resoluble: {match.group(0)}")
            return expand(parser.get(source, option), depth + 1)

        return re.sub(r"\$\{([^}]+)\.([^}.]+)\}", replace, value)

    return {key: as_list(expand(value)) for key, value in options.items()}


class PlatformioIniTest(unittest.TestCase):
    def setUp(self):
        self.ini = read_ini()

    def native(self):
        self.assertTrue(self.ini.has_section("env:native"), "platformio.ini no define [env:native]")
        return resolve(self.ini, "env:native")

    def test_lib_dir_is_firmware_lib(self):
        self.assertEqual("firmware/lib", self.ini.get("platformio", "lib_dir", fallback=None))

    def test_platformio_section_only_adds_lib_dir(self):
        options = {k: as_list(v) for k, v in self.ini.items("platformio")}
        options.pop("lib_dir", None)
        self.assertEqual(PLATFORMIO_BEFORE, options)

    def test_native_platform(self):
        self.assertEqual(["native"], self.native().get("platform"))

    def test_native_framework_is_unity(self):
        self.assertEqual(["unity"], self.native().get("test_framework"))

    def test_native_does_not_inherit_framework_nor_board(self):
        native = self.native()
        self.assertEqual([], native.get("framework", []), "native hereda framework")
        self.assertEqual([], native.get("board", []), "native tiene placa")

    def test_native_does_not_inherit_board_lib_deps(self):
        inherited = [d for d in self.native().get("lib_deps", []) if d in BOARD_LIB_DEPS]
        self.assertEqual([], inherited, "native hereda lib_deps de la placa")

    def test_native_uses_board_std(self):
        flags = " ".join(self.native().get("build_flags", [])).split()
        self.assertEqual([BOARD_STD], [f for f in flags if f.startswith("-std=")])

    def test_esp32dev_effective_options_unchanged(self):
        board = resolve(self.ini, "env:esp32dev")
        board["build_flags"] = [
            re.sub(r"^(-D DUX_FW_(?:VERSION|DATE))=.*$", r"\1=*", f) for f in board.get("build_flags", [])
        ]
        self.assertEqual(ESP32DEV_BEFORE, board)

    def test_only_expected_active_sections(self):
        sections = set(self.ini.sections())
        extra = sections - {"platformio", "env", "esp32_common", "env:esp32dev", "env:native"}
        self.assertEqual(set(), extra, "hay secciones activas que la tarea no admite")
        self.assertIn("env:esp32dev", sections)

    def test_commented_envs_stay_commented(self):
        text = INI.read_text(encoding="utf-8-sig")
        commented = set(re.findall(r"(?m)^\s*;\s*\[(env:[^\]]+)\]", text))
        self.assertEqual(COMMENTED_ENVS, commented)

    def test_commented_extends_point_to_existing_section(self):
        # Reactivar un entorno sigue siendo quitar el ";": su extends no puede quedar colgando.
        text = INI.read_text(encoding="utf-8-sig")
        targets = set(re.findall(r"(?m)^\s*;\s*extends\s*=\s*(\S+)\s*$", text))
        known = set(self.ini.sections()) | COMMENTED_ENVS
        self.assertEqual(set(), targets - known)


class DuxLogicLibraryTest(unittest.TestCase):
    def test_library_json_is_a_json_object(self):
        manifest = LIB / "library.json"
        self.assertTrue(manifest.is_file(), f"no existe {manifest}")
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except ValueError as error:
            self.fail(f"library.json no es JSON valido: {error}")
        self.assertIsInstance(data, dict)

    def test_main_header_exists(self):
        header = LIB / "src" / "dux_logic.h"
        self.assertTrue(header.is_file(), f"no existe {header}")

    def test_library_only_includes_allowed_headers(self):
        sources = [p for p in LIB.rglob("*") if p.suffix.lower() in {".h", ".hpp", ".c", ".cpp"}]
        self.assertTrue(sources, "la libreria dux_logic no tiene fuentes")
        src = (LIB / "src").resolve()
        wrong = []
        for path in sources:
            code = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8-sig"), flags=re.S)
            for line in code.splitlines():
                match = re.match(r"\s*#\s*include\b\s*(.*)", line)
                if not match:
                    continue
                target = re.match(r'([<"])([^>"]+)[>"]', match.group(1))
                if target:
                    kind, name = target.groups()
                    if kind == "<" and name in ALLOWED_SYSTEM_INCLUDES:
                        continue
                    candidates = [(src / name).resolve(), (path.parent / name).resolve()]
                    if any(c.is_file() and src in c.parents for c in candidates):
                        continue
                wrong.append(f"{path.name}: {line.strip()}")
        self.assertEqual([], wrong, "includes no permitidos en dux_logic")


class NativeRunTest(unittest.TestCase):
    def test_pio_test_native_runs_and_passes(self):
        # Sin el entorno no se llama a pio: el fallo es el del criterio, no un error de la herramienta.
        self.assertTrue(read_ini().has_section("env:native"), "platformio.ini no define [env:native]")
        pio = shutil.which("pio") or shutil.which("platformio")
        self.assertIsNotNone(pio, "bloqueo de entorno: pio no esta en el PATH")
        run = subprocess.run(
            [pio, "test", "-e", "native"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=900,
        )
        output = run.stdout + run.stderr
        self.assertEqual(0, run.returncode, output[-3000:])
        self.assertIn("test_native_smoke", output)
        summary = re.search(r"(\d+) test cases: (\d+) succeeded", output)
        self.assertIsNotNone(summary, "pio no informa de casos ejecutados:\n" + output[-3000:])
        total, passed = int(summary.group(1)), int(summary.group(2))
        self.assertGreaterEqual(total, 3, "no se han ejecutado las pruebas de humo")
        self.assertEqual(total, passed)


if __name__ == "__main__":
    unittest.main()
