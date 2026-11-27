# -*- coding: utf-8 -*-
import math


class BasicCalculator:
    def __init__(self):
        self.safe_dict = {
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "asin": math.asin,
            "acos": math.acos,
            "atan": math.atan,
            "sinh": math.sinh,
            "cosh": math.cosh,
            "tanh": math.tanh,
            "sqrt": math.sqrt,
            "ln": math.log,           # natural log, aliased as ln
            "log": math.log10,       # common log (base 10) - user expectation
            "log10": math.log10,
            "exp": math.exp,
            "pi": math.pi,
            "e": math.e,
            "abs_val": lambda x: abs(x),   # wrapped to avoid builtin dependency
            "pow": lambda x, y: x ** y,    # wrapped
            "factorial": math.factorial,
            "degrees": math.degrees,
            "radians": math.radians,
        }

    def evaluate(self, expr: str) -> str:
        """Evaluate a mathematical expression string."""
        if not expr or not expr.strip():
            return ""

        try:
            expr = expr.strip()
            expr = expr.replace("^", "**")
            # replace common unicode operators
            expr = expr.replace("\u00d7", "*")
            expr = expr.replace("\u00f7", "/")

            result = eval(expr, {"__builtins__": {}}, self.safe_dict)

            if isinstance(result, float) and result.is_integer():
                return str(int(result))
            if isinstance(result, float):
                return f"{result:.10g}"
            return str(result)
        except ZeroDivisionError:
            return "Error: Division by zero"
        except SyntaxError:
            return "Error: Invalid syntax"
        except NameError as e:
            return f"Error: Unknown function or variable ({e})"
        except Exception as e:
            return f"Error: {e}"


if __name__ == "__main__":
    calc = BasicCalculator()
    tests = [
        "2+3 * 4",
        "sqrt(16)+log(100)",
        "sin(pi/2)^2+cos(pi/2)^2",
        "ln(e)",
        "factorial(5)",
    ]
    for t in tests:
        print(f"{t} = {calc.evaluate(t)}")