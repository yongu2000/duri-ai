import os

os.environ["DURI_INTERNAL_API_KEY"] = "test-secret"
os.environ["ENABLE_DEBUG_RESPONSE"] = "true"
os.environ["ENABLE_LLM_TEXT_TO_SQL"] = "false"
os.environ["LLM_PROVIDER"] = "openai"
os.environ["OPENAI_API_KEY"] = ""
os.environ["READ_ONLY_DATABASE_URL"] = ""

from sqlalchemy import create_engine, text

from app.chains.text_to_sql_chain import TextToSqlResult
from app.core.config import get_settings
from app.models.chat import ChatRequest
from app.services.chat_service import ChatService


def test_chat_service_includes_sql_debug_when_enabled() -> None:
    get_settings.cache_clear()
    service = ChatService()

    response = service.chat(
        ChatRequest(message="20대 남자들이 좋아하는 데이트 장소 알려줘", user_id="1")
    )

    assert response.intent == "DURI_ANALYTICS"
    assert response.debug is not None
    assert response.debug["schemas"] == ["users", "places", "posts"]
    assert response.debug["sql_valid"] is True
    assert response.debug["sql_errors"] == []
    assert response.debug["sql_execution"]["executed"] is False
    assert response.debug["sql_execution"]["row_count"] == 0
    assert response.debug["sql_execution"]["warnings"] == ["READ_ONLY_DATABASE_URL is not configured."]
    assert response.debug["sql_execution"]["error"] is None
    assert isinstance(response.debug["sql_execution"]["duration_ms"], float)
    assert response.debug["timings"]["schema_retrieval_ms"] >= 0
    assert response.debug["timings"]["text_to_sql_ms"] >= 0
    assert response.debug["timings"]["sql_validation_ms"] >= 0
    assert response.debug["timings"]["sql_execution_ms"] >= 0
    assert response.debug["timings"]["answer_generation_ms"] >= 0
    assert response.debug["timings"]["total_ms"] >= 0
    assert response.debug["schema_matches"] == [
        {
            "name": "users",
            "score": 2,
            "matched_keywords": ["20대", "남자"],
            "reason": "사용자 성별/연령 조건을 해석하기 위해 users schema를 선택했습니다.",
        },
        {
            "name": "places",
            "score": 2,
            "matched_keywords": ["데이트", "장소"],
            "reason": "데이트 장소 정보를 조회하기 위해 places schema를 선택했습니다.",
        },
        {
            "name": "posts",
            "score": 1,
            "matched_keywords": ["좋아"],
            "reason": "게시글 기록, 평점, 좋아요, 댓글 통계를 계산하기 위해 posts schema를 선택했습니다.",
        },
    ]
    assert response.debug["sql_generation_method"] == "prompt_template_placeholder"
    assert response.debug["text_to_sql_prompt"]["schema_names"] == ["users", "places", "posts"]
    assert response.debug["text_to_sql_prompt"]["message_count"] == 2
    assert response.debug["text_to_sql_prompt"]["schema_context_length"] > 0
    assert "FROM experience e" in response.debug["sql"]
    assert "JOIN place pl ON pl.experience_id = e.experience_id" in response.debug["sql"]
    assert "JOIN post po ON po.experience_id = e.experience_id" in response.debug["sql"]
    assert "LEFT JOIN `user` ul ON ul.user_id = co.user_left" in response.debug["sql"]
    assert "LIMIT 10;" in response.debug["sql"]


def test_schema_retriever_uses_default_schema_set_when_no_keyword_matches() -> None:
    get_settings.cache_clear()
    service = ChatService()

    response = service.chat(
        ChatRequest(message="커플들이 할만한 것 알려줘", user_id="1")
    )

    assert response.intent == "DURI_ANALYTICS"
    assert response.debug is not None
    assert response.debug["schemas"] == ["users", "places", "posts"]
    assert all(match["score"] == 0 for match in response.debug["schema_matches"])
    assert all(match["matched_keywords"] == [] for match in response.debug["schema_matches"])
    assert {
        match["reason"] for match in response.debug["schema_matches"]
    } == {"명확히 매칭된 schema keyword가 없어 기본 Text-to-SQL schema set에 포함했습니다."}


def test_text_to_sql_falls_back_when_llm_enabled_without_api_key() -> None:
    os.environ["ENABLE_LLM_TEXT_TO_SQL"] = "true"
    os.environ["LLM_PROVIDER"] = "openai"
    os.environ["OPENAI_API_KEY"] = ""
    get_settings.cache_clear()
    service = ChatService()

    response = service.chat(
        ChatRequest(message="20대 남자들이 좋아하는 데이트 장소 알려줘", user_id="1")
    )

    assert response.intent == "DURI_ANALYTICS"
    assert response.debug is not None
    assert response.debug["sql_generation_method"] == "prompt_template_placeholder"
    assert "ENABLE_LLM_TEXT_TO_SQL=true but OPENAI_API_KEY is missing." in response.debug["sql_warnings"]

    os.environ["ENABLE_LLM_TEXT_TO_SQL"] = "false"
    get_settings.cache_clear()


def test_chat_service_returns_rows_based_answer_when_database_is_configured(tmp_path) -> None:
    database_path = tmp_path / "duri_test.db"
    database_url = f"sqlite:///{database_path}"
    engine = create_engine(database_url)

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE experience (
                    experience_id INTEGER PRIMARY KEY,
                    name TEXT,
                    dtype TEXT,
                    deleted_at TEXT
                )
                """
            )
        )
        connection.execute(
            text(
                """
                CREATE TABLE place (
                    experience_id INTEGER PRIMARY KEY,
                    category_id INTEGER,
                    road_address TEXT
                )
                """
            )
        )
        connection.execute(
            text(
                """
                CREATE TABLE category (
                    category_id INTEGER PRIMARY KEY,
                    name TEXT
                )
                """
            )
        )
        connection.execute(
            text(
                """
                CREATE TABLE post (
                    post_id INTEGER PRIMARY KEY,
                    experience_id INTEGER,
                    couple_id INTEGER,
                    status TEXT,
                    deleted_at TEXT
                )
                """
            )
        )
        connection.execute(text("INSERT INTO experience VALUES (1, '성수 감성 카페', 'PLACE', NULL)"))
        connection.execute(text("INSERT INTO place VALUES (1, 1, '서울 성동구')"))
        connection.execute(text("INSERT INTO category VALUES (1, '카페')"))
        connection.execute(text("INSERT INTO post VALUES (1, 1, 1, 'COMPLETE', NULL)"))

    class FakeTextToSqlChain:
        def generate(self, *, question, schemas):
            return TextToSqlResult(
                sql=(
                    "SELECT\n"
                    "  e.experience_id,\n"
                    "  e.name AS place_name,\n"
                    "  c.name AS category_name,\n"
                    "  pl.road_address,\n"
                    "  COUNT(po.post_id) AS post_count,\n"
                    "  AVG(po.post_id) AS avg_male_rate\n"
                    "FROM experience e\n"
                    "JOIN place pl ON pl.experience_id = e.experience_id\n"
                    "LEFT JOIN category c ON c.category_id = pl.category_id\n"
                    "JOIN post po ON po.experience_id = e.experience_id\n"
                    "WHERE e.dtype = 'PLACE'\n"
                    "GROUP BY e.experience_id, e.name, c.name, pl.road_address\n"
                    "LIMIT 10;"
                ),
                generation_method="test_sqlite",
                warnings=[],
                prompt_inputs={
                    "question": question,
                    "schema_names": [schema.name for schema in schemas],
                    "schema_context_length": 0,
                    "message_count": 0,
                },
            )

    os.environ["READ_ONLY_DATABASE_URL"] = database_url
    get_settings.cache_clear()
    service = ChatService()
    service.text_to_sql_chain = FakeTextToSqlChain()

    response = service.chat(
        ChatRequest(message="20대 남자들이 좋아하는 데이트 장소 알려줘", user_id="1")
    )

    assert response.intent == "DURI_ANALYTICS"
    assert response.data == [
        {
            "experience_id": 1,
            "place_name": "성수 감성 카페",
            "category_name": "카페",
            "road_address": "서울 성동구",
            "post_count": 1,
            "avg_male_rate": 1.0,
        }
    ]
    assert "성수 감성 카페" in response.answer
    assert response.debug is not None
    assert response.debug["sql_execution"]["executed"] is True
    assert response.debug["sql_execution"]["row_count"] == 1
    assert response.debug["sql_execution"]["duration_ms"] >= 0
    assert response.debug["timings"]["sql_execution_ms"] >= 0

    os.environ["READ_ONLY_DATABASE_URL"] = ""
    get_settings.cache_clear()
