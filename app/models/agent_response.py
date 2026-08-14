from pydantic import BaseModel, Field


class AgentChatResponse(BaseModel):
    thread_id: str
    intent: str
    answer: str
    plan: dict | None = None
    metadata: dict = Field(default_factory=dict)
