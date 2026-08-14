from app.agent.recommendation.graph import build_recommendation_graph
from app.agent.recommendation.nodes import RecommendationNodes
from app.agent.state import DuriAgentState
from app.core.config import Settings, get_settings
from app.models.agent_request import AgentChatRequest
from app.models.agent_response import AgentChatResponse
from app.providers.place.mock import MockPlaceProvider
from app.providers.place.spring import SpringPlaceProvider
from app.tools.place_search_tool import PlaceSearchTool


class AgentService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        provider = (
            SpringPlaceProvider(settings=self.settings)
            if self.settings.place_provider.lower() == "spring"
            else MockPlaceProvider()
        )
        nodes = RecommendationNodes(
            place_search_tool=PlaceSearchTool(provider=provider),
            settings=self.settings,
        )
        self.graph = build_recommendation_graph(nodes)

    async def chat(self, request: AgentChatRequest) -> AgentChatResponse:
        state: DuriAgentState = {
            "thread_id": request.thread_id,
            "message": request.message,
            "latitude": request.latitude,
            "longitude": request.longitude,
            "intent": "RECOMMENDATION",
            "used_tools": [],
            "excluded_place_ids": [],
        }
        result = await self.graph.ainvoke(state)
        return self._to_response(result)

    def _to_response(self, state: DuriAgentState) -> AgentChatResponse:
        return AgentChatResponse(
            thread_id=state["thread_id"],
            intent="RECOMMENDATION",
            answer=state.get("answer") or "",
            plan=state.get("current_plan"),
            metadata={
                "recommendation_parse_reason": state.get("recommendation_parse_reason"),
                "used_tools": state.get("used_tools", []),
                "error": state.get("error"),
            },
        )
