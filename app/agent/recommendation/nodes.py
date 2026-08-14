import re

from pydantic import BaseModel, Field

from app.agent.recommendation.ranking import calculate_place_score
from app.agent.state import DuriAgentState
from app.core.config import Settings, get_settings
from app.models.place import PlaceCandidate
from app.models.recommendation import RecommendationConstraints
from app.tools.place_search_tool import PlaceSearchTool


_PLACE_KEYWORDS = {
    "롯데월드",
    "에버랜드",
    "서울랜드",
    "서울스카이",
    "코엑스",
}


class RecommendationRequestAnalysis(BaseModel):
    location: str | None = Field(
        default=None,
        description="사용자가 언급한 한국어 지역명 또는 동네명입니다. 예: 연남동, 잠실, 강남, 성수.",
    )
    search_keyword: str | None = Field(
        default=None,
        description=(
            "장소 특징 검색에 사용할 짧은 한국어 구문입니다. 구체적인 장소명뿐 아니라 "
            "조용한, 사진 찍기 좋은, 대화하기 좋은, 웨이팅 없는 같은 정성 조건을 반드시 보존합니다. "
            "지역명과 카테고리만 있는 경우에는 null로 둡니다."
        ),
    )
    categories: list[str] = Field(
        default_factory=list,
        description="내부 카테고리 코드입니다. 예: CAFE, EXHIBITION, MOVIE, RESTAURANT, BAR, THEME_PARK, PARK.",
    )
    indoor: bool | None = None
    transport: str | None = Field(
        default=None,
        description="사용자가 차가 없거나 대중교통을 언급하면 PUBLIC을 사용합니다.",
    )
    budget_total: int | None = None
    mood: list[str] = Field(default_factory=list)
    max_distance_km: float | None = None
    reason: str = ""


class RecommendationNodes:
    def __init__(
        self,
        *,
        place_search_tool: PlaceSearchTool,
        settings: Settings | None = None,
        llm: object | None = None,
    ) -> None:
        self.place_search_tool = place_search_tool
        self.settings = settings or get_settings()
        self.llm = llm

    async def analyze_request_node(self, state: DuriAgentState) -> dict:
        message = state["message"]
        if self._should_use_llm():
            try:
                analysis = await self._analyze_with_llm(message)
                return self._analysis_to_state(analysis, state)
            except Exception as exc:
                print(f"[RecommendationNodes] LLM parser failed. fallback used. error={exc}", flush=True)

        return self._analyze_with_keywords(message, state)

    def _analyze_with_keywords(self, message: str, state: DuriAgentState) -> dict:
        constraints = RecommendationConstraints(
            indoor=True if self._contains_any(message, {"비", "실내"}) else None,
            transport="PUBLIC" if self._contains_any(message, {"차 없어", "대중교통"}) else None,
            search_keyword=self._extract_search_keyword(message),
            budget_total=self._extract_budget(message),
            categories=self._extract_categories(message),
            mood=["quiet"] if self._contains_any(message, {"조용", "한적"}) else [],
        )
        return {
            "location": self._extract_location(message),
            "constraints": constraints.model_dump(),
            "excluded_place_ids": state.get("excluded_place_ids", []),
        }

    def _should_use_llm(self) -> bool:
        if self.llm is not None:
            return True
        return (
            self.settings.enable_llm_recommendation_parser
            and self.settings.llm_provider == "openai"
            and bool(self.settings.openai_api_key)
        )

    async def _analyze_with_llm(self, message: str) -> RecommendationRequestAnalysis:
        structured_llm = self._get_llm().with_structured_output(RecommendationRequestAnalysis)
        result = await structured_llm.ainvoke(
            [
                (
                    "system",
                    (
                        "두리 데이트 장소 추천 요청을 검색 조건으로 구조화하세요.\n"
                        "지역명이 있으면 짧은 한국어 지역명으로 반환하세요. 예: 연남동, 잠실, 강남, 성수.\n"
                        "search_keyword에는 장소명과 사용자가 말한 정성적인 장소 특징을 보존하세요. "
                        "예: '조용한 카페', '사진 찍기 좋은 곳', '대화하기 좋고 웨이팅 없는 곳'. "
                        "지역과 카테고리는 각각 location, categories로 분리하되, 조용한/실내/분위기/사진/"
                        "웨이팅 같은 표현을 임의로 제거하거나 다른 의미로 바꾸지 마세요. "
                        "지역명과 카테고리 외에 검색할 특징이 전혀 없을 때만 null로 두세요.\n"
                        "카테고리는 다음 내부 코드로 변환하세요: 술집/주점/이자카야/바 -> BAR, "
                        "카페 -> CAFE, 전시/미술관/박물관 -> EXHIBITION, 영화관 -> MOVIE, "
                        "식당/맛집/음식점 -> RESTAURANT, 테마파크/놀이공원 -> THEME_PARK, 공원 -> PARK.\n"
                        "사용자가 주변/근처라고만 말하고 반경 숫자를 말하지 않으면 max_distance_km은 null로 두세요."
                    ),
                ),
                ("human", message),
            ]
        )
        if isinstance(result, RecommendationRequestAnalysis):
            return result
        return RecommendationRequestAnalysis.model_validate(result)

    def _analysis_to_state(
        self,
        analysis: RecommendationRequestAnalysis,
        state: DuriAgentState,
    ) -> dict:
        constraints = RecommendationConstraints(
            indoor=analysis.indoor,
            transport=analysis.transport,
            search_keyword=analysis.search_keyword,
            budget_total=analysis.budget_total,
            categories=self._normalize_categories(analysis.categories),
            mood=analysis.mood,
            max_distance_km=analysis.max_distance_km,
        )
        return {
            "location": analysis.location,
            "constraints": constraints.model_dump(),
            "excluded_place_ids": state.get("excluded_place_ids", []),
            "recommendation_parse_reason": analysis.reason,
        }

    def _get_llm(self):
        if self.llm is not None:
            return self.llm

        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise RuntimeError("langchain-openai is required for LLM recommendation parsing.") from exc

        return ChatOpenAI(
            model=self.settings.recommendation_parser_model
            or self.settings.agent_router_model
            or self.settings.place_feature_model,
            temperature=0,
            api_key=self.settings.openai_api_key,
        )

    async def place_search_node(self, state: DuriAgentState) -> dict:
        places = await self.place_search_tool.search(
            location=state.get("location"),
            latitude=state.get("latitude"),
            longitude=state.get("longitude"),
            constraints=RecommendationConstraints.model_validate(state.get("constraints", {})),
            excluded_place_ids=state.get("excluded_place_ids", []),
        )
        return {
            "place_candidates": [place.model_dump() for place in places],
            "used_tools": [*state.get("used_tools", []), "PLACE_SEARCH"],
        }

    async def rank_candidates_node(self, state: DuriAgentState) -> dict:
        constraints = RecommendationConstraints.model_validate(state.get("constraints", {}))
        ranked = [
            calculate_place_score(
                place=self._place_from_dict(place),
                constraints=constraints,
            )
            for place in state.get("place_candidates", [])
        ]
        ranked.sort(key=lambda item: item.score, reverse=True)
        return {"ranked_candidates": [item.model_dump() for item in ranked[:5]]}

    async def itinerary_generator_node(self, state: DuriAgentState) -> dict:
        ranked_places = state.get("ranked_candidates", [])[:3]
        items = [
            {
                "order": index,
                "place_id": item["place"]["place_id"],
                "name": item["place"]["name"],
                "category": item["place"]["category"],
                "duration_minutes": 90 if item["place"]["category"] in {"전시", "EXHIBITION"} else 60,
                "reason": ", ".join(item["score_reasons"][:2])
                or item["place"].get("description")
                or "요청 조건과 잘 맞습니다.",
            }
            for index, item in enumerate(ranked_places, start=1)
        ]
        total_cost = sum(item["place"].get("average_cost") or 0 for item in ranked_places)
        plan = {
            "title": f"{state.get('location') or '두리'} 데이트 코스",
            "summary": "사용자 요청, 날씨, 장소 후보를 바탕으로 만든 추천 코스입니다.",
            "estimated_total_cost": total_cost,
            "transport": state.get("constraints", {}).get("transport") or "UNKNOWN",
            "items": items,
        }
        return {
            "previous_plan": state.get("current_plan"),
            "current_plan": plan,
        }

    async def response_node(self, state: DuriAgentState) -> dict:
        plan = state.get("current_plan") or {}
        item_names = [item["name"] for item in plan.get("items", [])]
        if not item_names:
            return {"answer": "조건에 맞는 추천 장소를 찾지 못했습니다."}
        return {"answer": f"{plan.get('title')}로 {', '.join(item_names)}를 추천합니다."}

    def _extract_location(self, message: str) -> str | None:
        locations = {
            "성수": "성수",
            "서울": "서울",
            "홍대": "홍대",
            "연남동": "연남동",
            "연남": "연남동",
            "익선": "익선",
            "잠실": "잠실",
            "여의도": "여의도",
            "문래": "문래",
            "강남": "강남",
        }
        for keyword, region in locations.items():
            if keyword in message:
                return region
        return None

    def _extract_search_keyword(self, message: str) -> str | None:
        normalized = re.sub(r"\s+", " ", message).strip()
        if not normalized:
            return None

        # LLM 파서를 사용하지 않는 환경에서도 정성 조건을 잃지 않도록 원문을 보존한다.
        # 지역과 카테고리는 별도 필드로도 전달되므로 Backend가 함께 필터링할 수 있다.
        return normalized

    def _extract_categories(self, message: str) -> list[str]:
        categories: list[str] = []
        if self._contains_any(message, {"카페", "커피"}):
            categories.append("CAFE")
        if self._contains_any(message, {"전시", "미술관", "박물관"}):
            categories.append("EXHIBITION")
        if self._contains_any(message, {"영화", "영화관"}):
            categories.append("MOVIE")
        if self._contains_any(message, {"식당", "맛집", "음식점"}):
            categories.append("RESTAURANT")
        if self._contains_any(message, {"술집", "주점", "이자카야", "바", "펍"}):
            categories.append("BAR")
        if self._contains_any(message, {"테마파크", "놀이공원", "롯데월드"}):
            categories.append("THEME_PARK")
        if "공원" in message and "놀이공원" not in message:
            categories.append("PARK")
        return categories

    def _normalize_categories(self, categories: list[str]) -> list[str]:
        allowed = {"CAFE", "EXHIBITION", "MOVIE", "RESTAURANT", "BAR", "THEME_PARK", "PARK"}
        normalized: list[str] = []
        for category in categories:
            value = category.strip().upper()
            if value in allowed and value not in normalized:
                normalized.append(value)
        return normalized

    def _extract_budget(self, message: str) -> int | None:
        match = re.search(r"(\d+)\s*만", message)
        if match:
            return int(match.group(1)) * 10000
        match = re.search(r"(\d{4,})\s*원", message)
        if match:
            return int(match.group(1))
        return None

    def _place_from_dict(self, payload: dict) -> PlaceCandidate:
        return PlaceCandidate.model_validate(payload)

    def _contains_any(self, message: str, keywords: set[str]) -> bool:
        return any(keyword in message for keyword in keywords)
