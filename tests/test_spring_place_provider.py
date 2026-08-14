import asyncio

import httpx

from app.core.config import Settings
from app.models.recommendation import RecommendationConstraints
from app.providers.place.spring import SpringPlaceProvider


def test_spring_place_provider_splits_region_category_and_keyword() -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["api_key"] = request.headers.get("X-Internal-Api-Key")
        captured["json"] = request.read().decode("utf-8")
        return httpx.Response(
            200,
            json=[
                {
                    "experienceId": 3,
                    "name": "롯데월드",
                    "category": "테마파크",
                    "categoryPath": ["여행", "관광,명소", "테마파크"],
                    "address": "서울 송파구 올림픽로 240",
                    "roadAddress": "서울 송파구 올림픽로 240",
                    "latitude": 37.511,
                    "longitude": 127.098,
                    "postCount": 12,
                    "avgRate": 4.6,
                    "source": "DURI",
                }
            ],
        )

    provider = SpringPlaceProvider(
        settings=Settings(
            duri_internal_api_key="test-secret",
            spring_internal_base_url="http://spring.test",
            spring_internal_api_key="spring-secret",
        ),
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )

    places = asyncio.run(
        provider.search(
            location="잠실",
            latitude=37.511,
            longitude=127.098,
            constraints=RecommendationConstraints(
                categories=["THEME_PARK"],
                max_distance_km=5,
            ),
            excluded_place_ids=[],
        )
    )

    assert captured["url"] == "http://spring.test/internal/ai/places/recommend"
    assert captured["api_key"] == "spring-secret"
    assert '"keyword":null' in captured["json"]
    assert '"region":"잠실"' in captured["json"]
    assert '"categoryNames":["테마파크"]' in captured["json"]
    assert '"categoryIds":[]' in captured["json"]
    assert places[0].place_id == "DURI:3"
    assert places[0].name == "롯데월드"
    assert places[0].category == "테마파크"
    assert places[0].rating == 4.6


def test_spring_place_provider_sends_specific_place_as_keyword() -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["json"] = request.read().decode("utf-8")
        return httpx.Response(200, json=[])

    provider = SpringPlaceProvider(
        settings=Settings(
            duri_internal_api_key="test-secret",
            spring_internal_base_url="http://spring.test",
            spring_internal_api_key="spring-secret",
        ),
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )

    asyncio.run(
        provider.search(
            location="잠실",
            constraints=RecommendationConstraints(
                search_keyword="롯데월드",
                categories=["THEME_PARK"],
            ),
            excluded_place_ids=[],
        )
    )

    assert '"keyword":"롯데월드"' in captured["json"]
    assert '"region":"잠실"' in captured["json"]
    assert '"categoryNames":["테마파크"]' in captured["json"]


def test_spring_place_provider_preserves_qualitative_keyword() -> None:
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["json"] = request.read().decode("utf-8")
        return httpx.Response(200, json=[])

    provider = SpringPlaceProvider(
        settings=Settings(
            duri_internal_api_key="test-secret",
            spring_internal_base_url="http://spring.test",
            spring_internal_api_key="spring-secret",
        ),
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )

    asyncio.run(
        provider.search(
            location="성수",
            constraints=RecommendationConstraints(
                search_keyword="조용하고 사진 찍기 좋은 카페",
                categories=["CAFE"],
            ),
            excluded_place_ids=[],
        )
    )

    assert '"keyword":"조용하고 사진 찍기 좋은 카페"' in captured["json"]
    assert '"region":"성수"' in captured["json"]
    assert '"categoryNames":["카페"]' in captured["json"]
