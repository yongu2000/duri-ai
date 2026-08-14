from pydantic import BaseModel, Field


class AgentChatRequest(BaseModel):
    thread_id: str = Field(..., min_length=1, max_length=100)
    message: str = Field(..., min_length=1, max_length=1000)
    user_id: str | None = None
    couple_id: str | None = None
    latitude: float | None = None
    longitude: float | None = None
