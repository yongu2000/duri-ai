import os

os.environ["DURI_INTERNAL_API_KEY"] = "test-secret"
os.environ["ENABLE_DEBUG_RESPONSE"] = "false"
os.environ["ENABLE_LLM_TEXT_TO_SQL"] = "false"
os.environ["LLM_PROVIDER"] = "openai"
os.environ["OPENAI_API_KEY"] = ""
os.environ["READ_ONLY_DATABASE_URL"] = ""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_chat_requires_authorization_header() -> None:
    response = client.post(
        "/api/v1/chat",
        json={"message": "20대 남자들이 좋아하는 데이트 장소 알려줘", "user_id": "1"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Missing internal API key"


def test_chat_rejects_non_bearer_authorization_header() -> None:
    response = client.post(
        "/api/v1/chat",
        headers={"Authorization": "Basic abc"},
        json={"message": "20대 남자들이 좋아하는 데이트 장소 알려줘", "user_id": "1"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid authorization scheme"


def test_chat_rejects_wrong_internal_api_key() -> None:
    response = client.post(
        "/api/v1/chat",
        headers={"Authorization": "Bearer wrong"},
        json={"message": "20대 남자들이 좋아하는 데이트 장소 알려줘", "user_id": "1"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Invalid internal API key"


def test_chat_generates_placeholder_sql_with_valid_internal_api_key() -> None:
    response = client.post(
        "/api/v1/chat",
        headers={"Authorization": "Bearer test-secret"},
        json={"message": "20대 남자들이 좋아하는 데이트 장소 알려줘", "user_id": "1"},
    )

    assert response.status_code == 200

    body = response.json()
    assert body["intent"] == "DURI_ANALYTICS"
    assert body["answer"] == "현재는 SQL 생성 테스트 단계이며, 실제 DB 조회는 아직 연결하지 않았습니다."
    assert body["data"] == []
    assert body["debug"] is None


def test_chat_returns_out_of_scope_for_unrelated_question() -> None:
    response = client.post(
        "/api/v1/chat",
        headers={"Authorization": "Bearer test-secret"},
        json={"message": "자바 공부법 알려줘", "user_id": "1"},
    )

    assert response.status_code == 200

    body = response.json()
    assert body == {
        "answer": "두리 서비스 데이터와 관련된 질문만 답변할 수 있습니다.",
        "intent": "OUT_OF_SCOPE",
        "data": [],
        "debug": None,
    }
