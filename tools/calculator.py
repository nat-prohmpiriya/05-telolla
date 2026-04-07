from typing import Any

from tools.base import BaseTool


class CalculatorTool(BaseTool):
    @property
    def name(self) -> str:
        return "calculator"

    @property
    def description(self) -> str:
        return "Calculate a mathematical expression. Supports +, -, *, /, **, %, sqrt, abs."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression to evaluate, e.g. '2 + 3 * 4'",
                }
            },
            "required": ["expression"],
        }

    async def execute(self, **kwargs: Any) -> str:
        expression = kwargs.get("expression", "")
        allowed_chars = set("0123456789+-*/().% ")
        allowed_names = {"sqrt": abs, "abs": abs, "pow": pow, "round": round}

        sanitized = expression.replace("^", "**")

        for char in sanitized:
            if char not in allowed_chars and not char.isalpha():
                return f"Error: invalid character '{char}'"

        try:
            result = eval(sanitized, {"__builtins__": {}}, allowed_names)  # noqa: S307
            return str(result)
        except Exception as e:
            return f"Error: {e}"
