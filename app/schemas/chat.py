from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    user_id: str | None = None
    couple_id: str | None = None


class ChatResponse(BaseModel):
    allowed: bool
    answer: str
    intent: str | None = None
    sql: str | None = None
