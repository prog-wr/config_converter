"""Тесты конвертера."""

import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from converter import ConfigError, convert  # noqa: E402


def parse(text):
    """Преобразовать конфигурацию и разобрать полученный XML."""
    return ET.fromstring(convert(text))


class ConverterTest(unittest.TestCase):
    """Проверка всех конструкций языка."""

    def test_numbers(self):
        """Поддерживаются все формы чисел."""
        numbers = ["1e3", "+2.5E-2", "-7.e+1", "10.25e0"]
        root = parse(" ".join(numbers))
        self.assertEqual([item.text for item in root], numbers)

    def test_strings_and_comments(self):
        """Комментарии пропускаются, но не внутри строк."""
        root = parse("% комментарий\n[[100% <ок> & всё]] % ещё")
        self.assertEqual(len(root), 1)
        self.assertEqual(root[0].text, "100% <ок> & всё")

    def test_nesting(self):
        """Массивы и словари вкладываются друг в друга."""
        root = parse("{ a = (list (list 1e0) { b = [[x]]; }); }")
        path = "dictionary/entry/array/array/number"
        self.assertEqual(root.find(path).text, "1e0")
        path = "dictionary/entry/array/dictionary/entry/string"
        self.assertEqual(root.find(path).text, "x")

    def test_empty(self):
        """Пустые массив и словарь допустимы."""
        root = parse("(list) {}")
        self.assertEqual([item.tag for item in root], ["array", "dictionary"])

    def test_constants(self):
        """Константы вычисляются, в том числе вложенные."""
        root = parse("var a = 5e0 var b = (list |a| |a|) { c = |b|; }")
        values = root.findall("dictionary/entry/array/number")
        self.assertEqual([item.text for item in values], ["5e0", "5e0"])

    def test_errors(self):
        """Ошибки во входном тексте выявляются."""
        cases = ["5", "{ a = 1e0 }", "(1e0)", "[[x", "|нет|", "|x|",
                 "var a = |a|", "var a = 1e0 var a = 2e0",
                 "{ a = 1e0; a = 2e0; }", "[[\x01]]"]
        for text in cases:
            with self.subTest(text=text), self.assertRaises(ConfigError):
                convert(text)

    def test_examples(self):
        """Все примеры преобразуются без ошибок."""
        paths = sorted((ROOT / "examples").glob("*.conf"))
        self.assertEqual(len(paths), 3)
        for path in paths:
            with self.subTest(path=path.name):
                self.assertTrue(len(parse(path.read_text(encoding="utf-8"))))


if __name__ == "__main__":
    unittest.main()
