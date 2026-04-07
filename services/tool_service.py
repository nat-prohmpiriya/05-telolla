import json
import time

from dto.tool_dto import ToolCall, ToolResult
from tools.registry import ToolRegistry


class ToolService:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    async def execute_tool_call(self, tool_call: ToolCall) -> ToolResult:
        start = time.monotonic()
        try:
            result = await self.registry.execute(tool_call.name, tool_call.arguments)
            elapsed = (time.monotonic() - start) * 1000
            return ToolResult(
                tool_name=tool_call.name,
                success=not result.startswith("Error"),
                result=result,
                execution_time=elapsed,
            )
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return ToolResult(
                tool_name=tool_call.name,
                success=False,
                result=str(e),
                execution_time=elapsed,
            )

    def parse_tool_calls(self, response: dict) -> list[ToolCall]:
        """Parse tool calls from ollama response."""
        message = response.get("message", {})
        raw_calls = message.get("tool_calls") or []
        calls = []
        for tc in raw_calls:
            fn = tc.get("function", {})
            name = fn.get("name", "")
            arguments = fn.get("arguments", {})
            if isinstance(arguments, str):
                arguments = json.loads(arguments)
            calls.append(ToolCall(name=name, arguments=arguments))
        return calls
