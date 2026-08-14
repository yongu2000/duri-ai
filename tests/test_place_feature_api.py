import os

os.environ["DURI_INTERNAL_API_KEY"] = "test-secret"
os.environ["INTERNAL_API_KEY"] = "test-secret"
os.environ["INTERNAL_API_AUTH_ENABLED"] = "true"
os.environ["OPENAI_API_KEY"] = ""

from fastapi.testclient import TestClient

from app.analyzers.place_feature import LlmPlaceFeatureAnalyzer, PlaceFeatureProviderUnavailableError
from app.api.place_features import get_place_feature_service
from app.main import app
from app.services.place_feature_service import PlaceFeatureService

client = TestClient(app)


class FakeAnalyzer:
    def __init__(self, result=None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error

    async def analyze(self, request):
        if self.error is not None:
            raise self.error
        return self.result


def override_analyzer(result=None, error: Exception | None = None) -> None:
    app.dependency_overrides[get_place_feature_service] = lambda: PlaceFeatureService(
        analyzer=FakeAnalyzer(result=result, error=error)
    )


def clear_overrides() -> None:
    app.dependency_overrides.clear()


def valid_request(reviews=None) -> dict:
    return {
        "experienceId": 123,
        "promptVersion": "place-feature-v1",
        "modelName": "configured-by-ai-server",
        "reviews": reviews
        if reviews is not None
        else [
            {
                "postId": 101,
                "title": "조용한 카페 방문",
                "comment": "조용해서 대화하기 좋았어요.",
                "rate": 4.5,
                "modifiedAt": "2026-08-07T10:00:00",
            },
            {
                "postId": 102,
                "title": "주말 방문 후기",
                "comment": "주말에는 대기가 길었어요.",
                "rate": 3.5,
                "modifiedAt": "2026-08-07T11:00:00",
            },
        ],
    }


def valid_response() -> dict:
    return {
        "summary": "조용해서 대화하기 좋지만 주말에는 대기가 발생할 수 있는 카페입니다.",
        "positiveTags": [
            {
                "name": "조용함",
                "mentionCount": 1,
                "evidencePostCount": 1,
                "evidencePostIds": [101],
            }
        ],
        "negativeTags": [
            {
                "name": "주말 웨이팅",
                "mentionCount": 1,
                "evidencePostCount": 1,
                "evidencePostIds": [102],
            }
        ],
        "situationTags": [
            {
                "name": "대화",
                "mentionCount": 1,
                "evidencePostCount": 1,
                "evidencePostIds": [101],
            }
        ],
        "spaceTags": [],
        "priceLevel": "UNKNOWN",
    }


def test_place_feature_analyze_returns_structured_response() -> None:
    override_analyzer(valid_response())

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 200
    body = response.json()
    assert body["summary"].startswith("조용해서")
    assert body["positiveTags"][0]["name"] == "조용함"
    assert body["priceLevel"] == "UNKNOWN"


def test_place_feature_analyze_rejects_empty_reviews() -> None:
    override_analyzer(valid_response())

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(reviews=[]),
    )
    clear_overrides()

    assert response.status_code == 400


def test_place_feature_analyze_rejects_unsupported_prompt_version() -> None:
    override_analyzer(valid_response())
    body = valid_request()
    body["promptVersion"] = "place-feature-v2"

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=body,
    )
    clear_overrides()

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported promptVersion"


def test_place_feature_analyze_rejects_wrong_internal_api_key() -> None:
    override_analyzer(valid_response())

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "wrong"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 403


def test_place_feature_analyze_maps_provider_error() -> None:
    override_analyzer(error=PlaceFeatureProviderUnavailableError("provider down"))

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 503


def test_place_feature_analyze_rejects_bad_llm_schema() -> None:
    override_analyzer({"positiveTags": [], "negativeTags": [], "priceLevel": "NORMAL"})

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 502


def test_place_feature_analyze_rejects_unknown_evidence_post_id() -> None:
    result = valid_response()
    result["positiveTags"][0]["evidencePostIds"] = [999]

    response_result = result
    override_analyzer(response_result)

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 502


def test_duplicate_post_id_counts_unique_evidence_post_count() -> None:
    override_analyzer(
        {
            "summary": "같은 게시글의 여러 코멘트에서 조용함이 반복 언급되었습니다.",
            "positiveTags": [
                {
                    "name": "조용함",
                    "mentionCount": 2,
                    "evidencePostCount": 1,
                    "evidencePostIds": [101],
                }
            ],
            "negativeTags": [],
            "situationTags": [],
            "spaceTags": [],
            "priceLevel": "UNKNOWN",
        }
    )

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(
            reviews=[
                {"postId": 101, "comment": "조용해서 좋았어요."},
                {"postId": 101, "comment": "대화하기 좋았어요."},
            ]
        ),
    )
    clear_overrides()

    assert response.status_code == 200
    assert response.json()["positiveTags"][0]["evidencePostCount"] == 1


def test_null_tag_arrays_are_normalized_to_empty_arrays() -> None:
    result = {
        "summary": "가격 근거 없이 분위기만 일부 언급되었습니다.",
        "positiveTags": None,
        "negativeTags": None,
        "situationTags": None,
        "spaceTags": None,
        "priceLevel": "UNKNOWN",
    }
    override_analyzer(result)

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 200
    assert response.json()["positiveTags"] == []
    assert response.json()["priceLevel"] == "UNKNOWN"


def test_mismatched_evidence_count_is_recalculated() -> None:
    result = valid_response()
    result["positiveTags"][0]["mentionCount"] = 0
    result["positiveTags"][0]["evidencePostCount"] = 99
    result["positiveTags"][0]["evidencePostIds"] = [101, 101]
    override_analyzer(result)

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 200
    tag = response.json()["positiveTags"][0]
    assert tag["evidencePostIds"] == [101]
    assert tag["evidencePostCount"] == 1
    assert tag["mentionCount"] == 1


def test_invalid_price_level_is_rejected() -> None:
    result = valid_response()
    result["priceLevel"] = "보통"
    override_analyzer(result)

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 502


def test_tag_arrays_are_limited_after_parsing() -> None:
    result = valid_response()
    result["positiveTags"] = [
        {
            "name": f"태그{i}",
            "mentionCount": 1,
            "evidencePostCount": 1,
            "evidencePostIds": [101],
        }
        for i in range(20)
    ]
    override_analyzer(result)

    response = client.post(
        "/internal/v1/place-features/analyze",
        headers={"X-Internal-Api-Key": "test-secret"},
        json=valid_request(),
    )
    clear_overrides()

    assert response.status_code == 200
    assert len(response.json()["positiveTags"]) == 12


def test_analyzer_retries_once_when_structured_output_parsing_fails() -> None:
    from langchain_core.runnables import RunnableLambda

    class RetryStructuredLLM:
        def __init__(self) -> None:
            self.calls = 0

        def with_structured_output(self, schema, include_raw=False):
            async def invoke(inputs):
                self.calls += 1
                if self.calls == 1:
                    return {
                        "raw": object(),
                        "parsed": None,
                        "parsing_error": ValueError("bad schema"),
                    }
                return {"raw": object(), "parsed": valid_response(), "parsing_error": None}

            return RunnableLambda(invoke)

    from app.models.place_feature import PlaceFeatureAnalyzeRequest

    fake_llm = RetryStructuredLLM()
    analyzer = LlmPlaceFeatureAnalyzer(llm=fake_llm)

    import asyncio

    result = asyncio.run(analyzer.analyze(PlaceFeatureAnalyzeRequest.model_validate(valid_request())))

    assert result["priceLevel"] == "UNKNOWN"
    assert fake_llm.calls == 2
