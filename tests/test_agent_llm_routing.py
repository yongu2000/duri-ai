import asyncio

from app.agent.recommendation.nodes import RecommendationNodes, RecommendationRequestAnalysis
from app.core.config import Settings
from app.tools.place_search_tool import PlaceSearchTool


class FakeStructuredLLM:
    def __init__(self, result) -> None:
        self.result = result

    def with_structured_output(self, schema):
        return self

    async def ainvoke(self, messages):
        return self.result


class EmptyPlaceProvider:
    async def search(self, *, location, latitude=None, longitude=None, constraints, excluded_place_ids):
        return []


def test_recommendation_request_analysis_uses_llm_structured_output() -> None:
    nodes = RecommendationNodes(
        place_search_tool=PlaceSearchTool(provider=EmptyPlaceProvider()),
        settings=Settings(duri_internal_api_key="test-secret"),
        llm=FakeStructuredLLM(
            RecommendationRequestAnalysis(
                location="연남동",
                search_keyword="조용하고 대화하기 좋은 술집",
                categories=["BAR"],
                reason="The user asks for bars near Yeonnam-dong.",
            )
        ),
    )

    result = asyncio.run(
        nodes.analyze_request_node(
            {
                "thread_id": "thread-1",
                "message": "연남동 주변 술집 추천해줘",
            }
        )
    )

    assert result["location"] == "연남동"
    assert result["constraints"]["search_keyword"] == "조용하고 대화하기 좋은 술집"
    assert result["constraints"]["categories"] == ["BAR"]
    assert result["recommendation_parse_reason"] == "The user asks for bars near Yeonnam-dong."


def test_keyword_fallback_preserves_qualitative_conditions() -> None:
    nodes = RecommendationNodes(
        place_search_tool=PlaceSearchTool(provider=EmptyPlaceProvider()),
        settings=Settings(duri_internal_api_key="test-secret"),
    )

    result = asyncio.run(
        nodes.analyze_request_node(
            {
                "thread_id": "thread-1",
                "message": "성수에서 조용하고 사진 찍기 좋은 카페 추천해줘",
            }
        )
    )

    assert result["location"] == "성수"
    assert result["constraints"]["categories"] == ["CAFE"]
    assert result["constraints"]["search_keyword"] == "성수에서 조용하고 사진 찍기 좋은 카페 추천해줘"
