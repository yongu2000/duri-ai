from fastapi import APIRouter, Depends

from app.core.security import verify_internal_api_key
from app.models.agent_request import AgentChatRequest
from app.models.agent_response import AgentChatResponse
from app.services.agent_service import AgentService

router = APIRouter(
    prefix="/agent",
    tags=["agent"],
    dependencies=[Depends(verify_internal_api_key)],
)
agent_service = AgentService()


@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(request: AgentChatRequest) -> AgentChatResponse:
    return await agent_service.chat(request)
