from langchain_core.runnables import RunnableLambda

from app.chains.text_to_sql_chain import TextToSqlChain
from app.core.config import Settings
from app.rag.schema_retriever import SchemaRetriever
from app.sql.sql_guard import SqlGuard


def test_text_to_sql_chain_uses_injected_llm_path_and_cleans_fenced_sql() -> None:
    settings = Settings(
        duri_internal_api_key="test-secret",
        enable_llm_text_to_sql=True,
    )
    fake_llm = RunnableLambda(
        lambda _: (
            "```sql\n"
            "SELECT e.experience_id, e.name AS place_name\n"
            "FROM experience e\n"
            "JOIN place pl ON pl.experience_id = e.experience_id\n"
            "WHERE e.dtype = 'PLACE'\n"
            "LIMIT 10;\n"
            "```"
        )
    )
    schemas = SchemaRetriever().retrieve("서울 데이트 장소 추천해줘")

    result = TextToSqlChain(settings=settings, llm=fake_llm).generate(
        question="서울 데이트 장소 추천해줘",
        schemas=schemas,
    )

    assert result.generation_method == "llm:injected"
    assert result.sql.startswith("SELECT")
    assert "```" not in result.sql
    assert result.prompt_inputs["schema_names"] == ["places"]

    validation = SqlGuard().validate(result.sql)
    assert validation.valid is True
    assert validation.errors == []


def test_text_to_sql_chain_injected_llm_output_still_needs_sql_guard() -> None:
    settings = Settings(
        duri_internal_api_key="test-secret",
        enable_llm_text_to_sql=True,
    )
    fake_llm = RunnableLambda(lambda _: "DELETE FROM post WHERE post_id = 1;")
    schemas = SchemaRetriever().retrieve("인기 기록 알려줘")

    result = TextToSqlChain(settings=settings, llm=fake_llm).generate(
        question="인기 기록 알려줘",
        schemas=schemas,
    )
    validation = SqlGuard().validate(result.sql)

    assert result.generation_method == "llm:injected"
    assert validation.valid is False
    assert "Only SELECT statements are allowed." in validation.errors
    assert "Forbidden SQL keyword: delete." in validation.errors
