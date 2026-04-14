from typing import Any

from tools.base import BaseTool
from tools.calculator import CalculatorTool
from tools.datetime_tool import DateTimeTool
from tools.web_search import WebSearchTool
from tools.bash_tool import BashTool
from tools.oil_price import OilPriceTool
from tools.url_reader import URLReaderTool
from tools.claude_tool import ClaudeTool


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}
        self._register_defaults()

    def _register_defaults(self):
        self.register(CalculatorTool())
        self.register(DateTimeTool())
        self.register(WebSearchTool())
        self.register(BashTool())
        self.register(OilPriceTool())
        self.register(URLReaderTool())
        self.register(ClaudeTool())

    def register(self, tool: BaseTool):
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    async def execute(self, name: str, arguments: dict[str, Any]) -> str:
        tool = self.get(name)
        if not tool:
            return f"Error: tool '{name}' not found"
        return await tool.execute(**arguments)

    def to_ollama_tools(self) -> list[dict]:
        return [tool.to_ollama_tool() for tool in self._tools.values()]

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())
