import os

os.environ["DURI_INTERNAL_API_KEY"] = "test-secret"
os.environ["LLM_PROVIDER"] = "openai"
os.environ["OPENAI_API_KEY"] = ""
os.environ["READ_ONLY_DATABASE_URL"] = ""
os.environ["PLACE_PROVIDER"] = "mock"
os.environ["SPRING_INTERNAL_API_KEY"] = ""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_agent_chat_routes_recommendation_request() -> None:
    response = client.post(
        "/api/v1/agent/chat",
        headers={"Authorization": "Bearer test-secret"},
        json={
            "thread_id": "agent-recommendation-test",
            "message": "성수에서 조용한 실내 데이트 코스 추천해줘",
            "user_id": "1",
            "couple_id": "10",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "RECOMMENDATION"
    assert body["plan"] is not None
    assert body["plan"]["items"]
    assert body["metadata"]["used_tools"] == ["PLACE_SEARCH"]


def test_agent_chat_requires_internal_api_key() -> None:
    response = client.post(
        "/api/v1/agent/chat",
        json={
            "thread_id": "agent-auth-test",
            "message": "오늘 데이트 추천해줘",
        },
    )

    assert response.status_code == 401
