from dataclasses import dataclass
from time import perf_counter
from typing import Any

from sqlalchemy import create_engine, text

from app.core.config import Settings, get_settings


@dataclass(frozen=True)
class SqlExecutionResult:
    rows: list[dict[str, Any]]
    executed: bool
    warnings: list[str]
    error: str | None = None
    duration_ms: float = 0.0


class ReadOnlySqlExecutor:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._engine = None

    def execute(self, sql: str) -> SqlExecutionResult:
        started_at = perf_counter()
        if not self.settings.read_only_database_url:
            return SqlExecutionResult(
                rows=[],
                executed=False,
                warnings=["READ_ONLY_DATABASE_URL is not configured."],
                duration_ms=self._elapsed_ms(started_at),
            )

        try:
            with self._get_engine().connect() as connection:
                result = connection.execute(text(sql))
                rows = [dict(row._mapping) for row in result.fetchall()]
        except Exception as exc:
            return SqlExecutionResult(
                rows=[],
                executed=False,
                warnings=[],
                error=str(exc),
                duration_ms=self._elapsed_ms(started_at),
            )

        return SqlExecutionResult(
            rows=rows,
            executed=True,
            warnings=[],
            duration_ms=self._elapsed_ms(started_at),
        )

    def _get_engine(self):
        if self._engine is None:
            self._engine = create_engine(
                self.settings.read_only_database_url,
                pool_pre_ping=True,
                connect_args=self._connect_args(),
            )
        return self._engine

    def _connect_args(self) -> dict[str, Any]:
        url = self.settings.read_only_database_url or ""
        if url.startswith("sqlite"):
            return {"timeout": self.settings.read_only_query_timeout_seconds}
        return {}

    def _elapsed_ms(self, started_at: float) -> float:
        return round((perf_counter() - started_at) * 1000, 2)
