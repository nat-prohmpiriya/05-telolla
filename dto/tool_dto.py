from typing import Any

from pydantic import BaseModel


class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any]


class ToolResult(BaseModel):
    tool_name: str
    success: bool
    result: Any
    execution_time: float
