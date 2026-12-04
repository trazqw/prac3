import sys

from .evaluator import evaluate
from .parser import ConfigError, parse
from .xml_writer import to_xml


def translate(source):
    return to_xml(evaluate(parse(source)))


def main():
    try:
        print(translate(sys.stdin.read()))
    except ConfigError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
