"""
Equation solver module
Supports: algebraic equations, systems, derivative, integral, limit
"""

import sympy as sp


class EquationSolver:
    def __init__(self):
        self.x = sp.Symbol("x")
        self.y = sp.Symbol("y")
        self.t = sp.Symbol("t")

    def solve_algebraic(self, equation: str, variable: str = "x") -> str:
        """Solve a single algebraic equation."""
        try:
            var = sp.Symbol(variable)
            if "=" in equation:
                left, right = equation.split("=")
                eq = sp.sympify(left) - sp.sympify(right)
            else:
                eq = sp.sympify(equation)

            solutions = sp.solve(eq, var)
            if not solutions:
                return "No solution found"
            lines = []
            for i, sol in enumerate(solutions):
                simplified = sp.simplify(sol)
                lines.append(f"{variable}{i + 1} = {simplified}")
            return "\n".join(lines)
        except Exception as e:
            return f"Solve failed: {e}"

    def derivative(self, expr: str, variable: str = "x", order: int = 1) -> str:
        """Compute derivative."""
        try:
            var = sp.Symbol(variable)
            f = sp.sympify(expr)
            result = sp.diff(f, var, order)
            return str(result)
        except Exception as e:
            return f"Derivative failed: {e}"

    def integral(
        self,
        expr: str,
        variable: str = "x",
        definite: bool = False,
        lower=None,
        upper=None,
    ) -> str:
        """Compute indefinite or definite integral."""
        try:
            var = sp.Symbol(variable)
            f = sp.sympify(expr)
            if definite and lower is not None and upper is not None:
                a = sp.sympify(lower)
                b = sp.sympify(upper)
                result = sp.integrate(f, (var, a, b))
            else:
                result = sp.integrate(f, var)
            return str(result)
        except Exception as e:
            return f"Integral failed: {e}"

    def limit_calc(self, expr: str, variable: str = "x", approach="0") -> str:
        """Compute limit."""
        try:
            var = sp.Symbol(variable)
            f = sp.sympify(expr)
            a = sp.sympify(approach)
            result = sp.limit(f, var, a)
            return str(result)
        except Exception as e:
            return f"Limit failed: {e}"

    def system_solve(self, equations: list, variables: list) -> str:
        """Solve a system of equations."""
        try:
            vars_sym = [sp.Symbol(v) for v in variables]
            eqs = []
            for eq in equations:
                if "=" in eq:
                    left, right = eq.split("=")
                    eqs.append(sp.sympify(left) - sp.sympify(right))
                else:
                    eqs.append(sp.sympify(eq))
            solutions = sp.solve(eqs, vars_sym)
            if not solutions:
                return "No solution found"
            lines = []
            for var in vars_sym:
                if var in solutions:
                    lines.append(f"{var} = {solutions[var]}")
            return "\n".join(lines)
        except Exception as e:
            return f"System solve failed: {e}"


if __name__ == "__main__":
    solver = EquationSolver()
    print("Solve x^2-4=0:")
    print(solver.solve_algebraic("x**2-4=0"))
    print("\nDerivative of x^3+2x:")
    print(solver.derivative("x**3+2*x"))
    print("\nIntegral of x^2:")
    print(solver.integral("x**2"))