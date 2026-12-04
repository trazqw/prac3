import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as et

from src.main import translate
from src.parser import ConfigError

ROOT = Path(__file__).resolve().parents[1]


def xml(source):
    return et.fromstring(translate(source))


def cli(source):
    return subprocess.run(
        [sys.executable, "-m", "src.main"],
        input=source, capture_output=True, text=True, cwd=ROOT,
    )


class TranslatorTests(unittest.TestCase):

    def test_number(self):
        self.assertEqual(xml("123").text, "123")

    def test_names(self):
        root = xml("{ _ = 1; Abc9 = 2; _test = 3; }")
        self.assertEqual(root.findtext("_"), "1")
        self.assertEqual(root.findtext("Abc9"), "2")
        self.assertEqual(root.findtext("_test"), "3")

    def test_empty_dictionary(self):
        self.assertEqual(list(xml("{}")), [])

    def test_nested_dictionary(self):
        root = xml("{ A = { B = { C = 7; }; }; D = 4; }")
        self.assertEqual(root.findtext("A/B/C"), "7")
        self.assertEqual(root.findtext("D"), "4")

    def test_comments(self):
        root = xml("// start\n{ (* one\n two *) A = 5; // end\n}")
        self.assertEqual(root.findtext("A"), "5")

    def test_constant(self):
        root = xml("global N = 8; { Result = @[N]; }")
        self.assertEqual(root.findtext("Result"), "8")
        self.assertIsNone(root.find("N"))

    def test_dictionary_constant(self):
        root = xml("global N = { X = 8; }; { Copy = @[N]; }")
        self.assertEqual(root.findtext("Copy/X"), "8")

    def test_add(self):
        self.assertEqual(xml("global N = 4; @[+ N 1]").text, "5")

    def test_square_root(self):
        self.assertEqual(float(xml("@[sqrt 81]").text), 9.0)
        self.assertAlmostEqual(float(xml("@[sqrt 2]").text), 2**0.5)

    def test_nested_expressions(self):
        root = xml("{ A = @[+ @[sqrt 16] + 2 3]; }")
        self.assertEqual(float(root.findtext("A")), 9.0)

    def test_declaration_expression(self):
        source = "global A = 4; global B = @[+ A 5]; @[sqrt B]"
        self.assertEqual(float(xml(source).text), 3.0)

    def test_examples(self):
        expected = {
            "server.cfg": ("Port", "8080"),
            "graphics.cfg": ("Screen/Width", "1920"),
            "warehouse.cfg": ("Capacity", "175"),
        }
        for name, (path, value) in expected.items():
            with self.subTest(name=name):
                source = (ROOT / "examples" / name).read_text("utf-8")
                self.assertEqual(xml(source).findtext(path), value)

    def test_cli_success(self):
        result = cli("{ A = 8; }")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(et.fromstring(result.stdout).findtext("A"), "8")


class ErrorTests(unittest.TestCase):

    def test_invalid_syntax(self):
        sources = (
            "", "0", "01", "-1", "+1", "1.5", "{ a = 1; }",
            "{ 1A = 1; }", "{ A = 1 }", "{ A = 1;", "(* unclosed",
            "@[+ 1]", "@[+ 1 2 3]", "@[sqrt]", "@[sqrt 1 2]",
            "@[- 2 1]", "@[sqrt9]", "globalA = 1; 2", "1 2",
            "global A = 1;", "{ A = [1]; }", '{ A = "text"; }',
        )
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "строка"):
                    translate(source)

    def test_undefined_constant(self):
        with self.assertRaisesRegex(ConfigError, "не объявлена"):
            translate("@[MISSING]")

    def test_duplicate_constant(self):
        with self.assertRaisesRegex(ConfigError, "уже объявлена"):
            translate("global A = 1; global A = 2; @[A]")

    def test_duplicate_key(self):
        with self.assertRaisesRegex(ConfigError, "Повторяющийся ключ"):
            translate("{ A = 1; A = 2; }")

    def test_arithmetic_type(self):
        for expression in ("@[+ D 1]", "@[sqrt D]"):
            with self.subTest(expression=expression):
                with self.assertRaisesRegex(ConfigError, "требует число"):
                    translate("global D = {}; " + expression)

    def test_constant_scope(self):
        translate("global N = 5; @[N]")
        with self.assertRaises(ConfigError):
            translate("@[N]")

    def test_cli_error(self):
        result = cli("{ A = 0; }")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Синтаксическая ошибка", result.stderr)
