
import math

from lark import Transformer, v_args
from lark.exceptions import VisitError

from .parser import ConfigError


@v_args(inline=True)
class Evaluator(Transformer):

    def __init__(self):
        super().__init__()
        self.constants = {}

    def start(self, *items):
        return items[-1]

    def declaration(self, name, value):
        if name in self.constants:
            raise ConfigError(f"Константа {name} уже объявлена.")
        self.constants[str(name)] = value

    def number(self, token):
        return int(token)

    def pair(self, name, value):
        return str(name), value

    def dictionary(self, *pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ConfigError(f"Повторяющийся ключ {name}.")
            result[name] = value
        return result

    def expression(self, value):
        return value

    def reference(self, name):
        if name not in self.constants:
            raise ConfigError(f"Константа {name} не объявлена.")
        return self.constants[str(name)]

    def add(self, left, right):
        return require_number(left) + require_number(right)

    def square_root(self, value):
        return math.sqrt(require_number(value))


def require_number(value):
    if not isinstance(value, (int, float)):
        raise ConfigError("Арифметическая операция требует число.")
    return value


def evaluate(tree):
    try:
        return Evaluator().transform(tree)
    except VisitError as error:
        cause = error.orig_exc
        if isinstance(cause, (ConfigError, ValueError, OverflowError)):
            raise ConfigError(str(cause)) from cause
        raise
