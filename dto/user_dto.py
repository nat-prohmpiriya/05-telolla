from datetime import datetime

from pydantic import BaseModel


class UserCreate(BaseModel):
    telegram_id: int
    username: str | None = None


class UserResponse(BaseModel):
    telegram_id: int
    username: str | None
    selected_model: str
    created_at: datetime

    model_config = {"from_attributes": True}
