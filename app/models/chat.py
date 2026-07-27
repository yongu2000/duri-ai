from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    user_id: str | None = None
    couple_id: str | None = None


class ChatResponse(BaseModel):
    answer: str
    intent: str
    data: list[dict] = Field(default_factory=list)
    debug: dict | None = None
