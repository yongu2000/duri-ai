from time import perf_counter

from app.chains.answer_chain import AnswerChain
from app.chains.text_to_sql_chain import TextToSqlChain
from app.core.config import get_settings
from app.db.read_only_executor import ReadOnlySqlExecutor, SqlExecutionResult
from app.models.chat import ChatRequest, ChatResponse
from app.rag.schema_retriever import RetrievedSchema, SchemaRetriever
from app.sql.sql_guard import SqlGuard, SqlValidationResult

DURI_KEYWORDS = {
    "데이트",
    "장소",
    "코스",
    "맛집",
    "카페",
    "영화",
    "리뷰",
    "평점",
    "인기",
    "반응",
    "추천",
    "커플",
    "지역",
    "서울",
    "부산",
    "남자",
    "여자",
    "20대",
    "30대",
}


class ChatService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.schema_retriever = SchemaRetriever()
        self.text_to_sql_chain = TextToSqlChain(settings=self.settings)
        self.sql_guard = SqlGuard()
        self.sql_executor = ReadOnlySqlExecutor(settings=self.settings)
        self.answer_chain = AnswerChain()

    def chat(self, request: ChatRequest) -> ChatResponse:
        total_started_at = perf_counter()
        timings: dict[str, float] = {}

        if not self._is_duri_related(request.message):
            return ChatResponse(
                answer="두리 서비스 데이터와 관련된 질문만 답변할 수 있습니다.",
                intent="OUT_OF_SCOPE",
                data=[],
            )

        started_at = perf_counter()
        schemas = self.schema_retriever.retrieve(request.message)
        timings["schema_retrieval_ms"] = self._elapsed_ms(started_at)

        started_at = perf_counter()
        text_to_sql_result = self.text_to_sql_chain.generate(
            question=request.message,
            schemas=schemas,
        )
        timings["text_to_sql_ms"] = self._elapsed_ms(started_at)

        started_at = perf_counter()
        sql_validation = self.sql_guard.validate(text_to_sql_result.sql)
        timings["sql_validation_ms"] = self._elapsed_ms(started_at)

        if not sql_validation.valid:
            timings["total_ms"] = self._elapsed_ms(total_started_at)
            return ChatResponse(
                answer="질문을 SQL로 변환하는 중 안전성 검증에 실패했습니다.",
                intent="DURI_ANALYTICS",
                data=[],
                debug=self._build_debug(
                    sql=text_to_sql_result.sql,
                    schemas=schemas,
                    generation_method=text_to_sql_result.generation_method,
                    warnings=text_to_sql_result.warnings,
                    sql_validation=sql_validation,
                    prompt_inputs=text_to_sql_result.prompt_inputs,
                    timings=timings,
                ),
            )

        started_at = perf_counter()
        execution_result = self.sql_executor.execute(sql_validation.sql or "")
        timings["sql_execution_ms"] = self._elapsed_ms(started_at)
        if execution_result.error is not None:
            timings["total_ms"] = self._elapsed_ms(total_started_at)
            return ChatResponse(
                answer="조회 SQL 실행 중 오류가 발생했습니다.",
                intent="DURI_ANALYTICS",
                data=[],
                debug=self._build_debug(
                    sql=text_to_sql_result.sql,
                    schemas=schemas,
                    generation_method=text_to_sql_result.generation_method,
                    warnings=text_to_sql_result.warnings,
                    sql_validation=sql_validation,
                    prompt_inputs=text_to_sql_result.prompt_inputs,
                    execution_result=execution_result,
                    timings=timings,
                ),
            )

        started_at = perf_counter()
        answer = self.answer_chain.generate(
            question=request.message,
            rows=execution_result.rows,
            schemas=schemas,
        )
        timings["answer_generation_ms"] = self._elapsed_ms(started_at)
        timings["total_ms"] = self._elapsed_ms(total_started_at)

        return ChatResponse(
            answer=answer,
            intent="DURI_ANALYTICS",
            data=execution_result.rows,
            debug=self._build_debug(
                sql=text_to_sql_result.sql,
                schemas=schemas,
                generation_method=text_to_sql_result.generation_method,
                warnings=text_to_sql_result.warnings,
                sql_validation=sql_validation,
                prompt_inputs=text_to_sql_result.prompt_inputs,
                execution_result=execution_result,
                timings=timings,
            ),
        )

    def _is_duri_related(self, message: str) -> bool:
        return any(keyword in message for keyword in DURI_KEYWORDS)

    def _build_debug(
        self,
        *,
        sql: str,
        schemas: list[RetrievedSchema],
        generation_method: str,
        warnings: list[str],
        sql_validation: SqlValidationResult,
        prompt_inputs: dict[str, object],
        execution_result: SqlExecutionResult | None = None,
        timings: dict[str, float] | None = None,
    ) -> dict | None:
        if not self.settings.enable_debug_response:
            return None

        return {
            "sql": sql,
            "schemas": [schema.name for schema in schemas],
            "sql_valid": sql_validation.valid,
            "sql_errors": sql_validation.errors,
            "schema_matches": [
                {
                    "name": schema.name,
                    "score": schema.score,
                    "matched_keywords": schema.matched_keywords,
                    "reason": schema.reason,
                }
                for schema in schemas
            ],
            "sql_generation_method": generation_method,
            "sql_warnings": warnings,
            "text_to_sql_prompt": prompt_inputs,
            "timings": timings or {},
            "sql_execution": (
                {
                    "executed": execution_result.executed,
                    "row_count": len(execution_result.rows),
                    "warnings": execution_result.warnings,
                    "error": execution_result.error,
                    "duration_ms": execution_result.duration_ms,
                }
                if execution_result is not None
                else None
            ),
        }

    def _elapsed_ms(self, started_at: float) -> float:
        return round((perf_counter() - started_at) * 1000, 2)
