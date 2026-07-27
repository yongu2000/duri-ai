from sqlalchemy import create_engine, text

from app.core.config import Settings
from app.db.read_only_executor import ReadOnlySqlExecutor


def test_read_only_executor_skips_execution_without_database_url() -> None:
    executor = ReadOnlySqlExecutor(
        settings=Settings(
            duri_internal_api_key="test-secret",
            read_only_database_url="",
        )
    )

    result = executor.execute("SELECT 1 AS value LIMIT 10;")

    assert result.rows == []
    assert result.executed is False
    assert result.warnings == ["READ_ONLY_DATABASE_URL is not configured."]
    assert result.error is None
    assert result.duration_ms >= 0


def test_read_only_executor_executes_select_when_database_url_is_configured(tmp_path) -> None:
    database_path = tmp_path / "test.db"
    database_url = f"sqlite:///{database_path}"
    engine = create_engine(database_url)

    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY, name TEXT)"))
        connection.execute(text("INSERT INTO sample (name) VALUES ('성수 감성 카페')"))

    executor = ReadOnlySqlExecutor(
        settings=Settings(
            duri_internal_api_key="test-secret",
            read_only_database_url=database_url,
        )
    )

    result = executor.execute("SELECT id, name FROM sample LIMIT 10;")

    assert result.executed is True
    assert result.rows == [{"id": 1, "name": "성수 감성 카페"}]
    assert result.warnings == []
    assert result.error is None
    assert result.duration_ms >= 0
