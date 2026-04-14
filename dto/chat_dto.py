from pydantic import BaseModel


class ChatRequest(BaseModel):
    telegram_id: int
    message: str
    model: str = "gemma4:e4b"


class ChatResponse(BaseModel):
    message: str
    model: str
    thinking: str = ""
    tool_calls: list[dict] = []
    total_duration_ms: float = 0
