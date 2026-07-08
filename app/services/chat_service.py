from app.graph.workflow import run_chat_workflow
from app.schemas.chat import ChatRequest, ChatResponse


class ChatService:
    def chat(self, request: ChatRequest) -> ChatResponse:
        result = run_chat_workflow(
            message=request.message,
            user_id=request.user_id,
            couple_id=request.couple_id,
        )

        return ChatResponse(**result)
