git init -b main"""Преобразование учебного конфигурационного языка в XML."""

import copy
import re
import sys
import xml.etree.ElementTree as ET

from lark import Lark
from lark.exceptions import UnexpectedInput

GRAMMAR = r"""
start: (declaration | value)*
declaration: "var" NAME "=" value
?value: NUMBER    -> number
      | STRING    -> string
      | array
      | dictionary
      | constant
array: "(" "list" value* ")"
dictionary: "{" pair* "}"
pair: NAME "=" value ";"
constant: "|" NAME "|"

NUMBER: /[+-]?\d+\.?\d*[eE][+-]?\d+/
STRING: /\[\[(.|\n)*?\]\]/
NAME: /[_a-zA-Z][_a-zA-Z0-9]*/
COMMENT: /%[^\n]*/

%import common.WS
%ignore WS
%ignore COMMENT
"""
PARSER = Lark(GRAMMAR, parser="lalr")
BRACKETS = 2
FORBIDDEN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff￾￿]")


class ConfigError(Exception):
    """Ошибка во входном тексте."""


def make_string(token):
    """Построить XML-элемент строки без скобок [[ и ]]."""
    text = token[BRACKETS:-BRACKETS]
    if FORBIDDEN.search(text):
        raise ConfigError(f"строка {token.line}: недопустимый символ")
    element = ET.Element("string")
    element.text = text
    return element


def make_dictionary(node, constants):
    """Построить XML-элемент словаря."""
    element = ET.Element("dictionary")
    seen = set()
    for pair in node.children:
        name, value = pair.children
        if name in seen:
            raise ConfigError(f"строка {name.line}: повтор имени '{name}'")
        seen.add(name)
        entry = ET.SubElement(element, "entry", name=str(name))
        entry.append(evaluate(value, constants))
    return element


def evaluate(node, constants):
    """Вычислить значение и вернуть его XML-элемент."""
    if node.data == "number":
        element = ET.Element("number")
        element.text = str(node.children[0])
        return element
    if node.data == "string":
        return make_string(node.children[0])
    if node.data == "array":
        element = ET.Element("array")
        element.extend(evaluate(item, constants) for item in node.children)
        return element
    if node.data == "dictionary":
        return make_dictionary(node, constants)
    name = node.children[0]
    if name not in constants:
        raise ConfigError(f"строка {name.line}: нет константы '{name}'")
    return copy.deepcopy(constants[name])


def convert(text):
    """Преобразовать текст конфигурации в строку XML."""
    try:
        tree = PARSER.parse(text)
    except UnexpectedInput as error:
        raise ConfigError(
            f"синтаксическая ошибка: строка {error.line}, "
            f"столбец {error.column}\n{error.get_context(text)}"
        ) from None
    root = ET.Element("config")
    constants = {}
    for node in tree.children:
        if node.data != "declaration":
            root.append(evaluate(node, constants))
            continue
        name, value = node.children
        if name in constants:
            raise ConfigError(f"строка {name.line}: '{name}' уже объявлена")
        constants[name] = evaluate(value, constants)
    ET.indent(root)
    return ET.tostring(root, encoding="unicode")


def main():
    """Прочитать stdin и вывести XML в stdout."""
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(convert(sys.stdin.read()))
    except (ConfigError, UnicodeDecodeError, RecursionError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
