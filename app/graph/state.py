from typing import TypedDict


class ChatState(TypedDict, total=False):
    message: str
    user_id: str | None
    couple_id: str | None
    allowed: bool
    intent: str
    reason: str
    schema_context: str
    sql: str | None
    answer: str
