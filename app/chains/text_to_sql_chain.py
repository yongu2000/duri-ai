from dataclasses import dataclass

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.core.config import Settings, get_settings
from app.rag.schema_retriever import RetrievedSchema


@dataclass(frozen=True)
class TextToSqlResult:
    sql: str
    generation_method: str
    warnings: list[str]
    prompt_inputs: dict[str, object]


class TextToSqlChain:
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "You are a Text-to-SQL generator for the Duri service.\n"
                    "Generate only one read-only MySQL SELECT statement.\n"
                    "Use only tables and columns present in the schema context.\n"
                    "Use only table aliases that are explicitly defined in the FROM or JOIN clauses.\n"
                    "Do not select forbidden columns.\n"
                    "Always include LIMIT 10.\n"
                    "Do not explain the SQL."
                ),
            ),
            (
                "human",
                (
                    "Question:\n{question}\n\n"
                    "Schema context:\n{schema_context}\n\n"
                    "SQL:"
                ),
            ),
        ]
    )

    def __init__(self, settings: Settings | None = None, llm: object | None = None) -> None:
        self.settings = settings or get_settings()
        self.llm = llm

    def generate(self, *, question: str, schemas: list[RetrievedSchema]) -> TextToSqlResult:
        schema_context = self._build_schema_context(schemas)
        prompt_value = self.prompt.invoke(
            {
                "question": question,
                "schema_context": schema_context,
            }
        )
        warnings: list[str] = []

        if self.settings.enable_llm_text_to_sql and self._has_llm_credentials():
            sql = self._generate_llm_sql(
                question=question,
                schema_context=schema_context,
            )
            generation_method = (
                "llm:injected"
                if self.llm is not None
                else f"chat_{self._normalized_provider()}:{self.settings.text_to_sql_model}"
            )
        else:
            sql = self._generate_placeholder_sql(schemas)
            generation_method = "prompt_template_placeholder"
            if self.settings.enable_llm_text_to_sql:
                warnings.append(self._missing_llm_configuration_message())

        return TextToSqlResult(
            sql=sql,
            generation_method=generation_method,
            warnings=warnings + ([] if "TODO:" not in sql else ["No specific schema pattern matched."]),
            prompt_inputs={
                "question": question,
                "schema_names": [schema.name for schema in schemas],
                "schema_context_length": len(schema_context),
                "message_count": len(prompt_value.messages),
            },
        )

    def _generate_llm_sql(self, *, question: str, schema_context: str) -> str:
        if self.llm is not None:
            llm = self.llm
        elif self._normalized_provider() == "openai":
            llm = self._build_openai_llm()
        else:
            raise RuntimeError(f"Unsupported LLM_PROVIDER: {self.settings.llm_provider}.")

        chain = self.prompt | llm | StrOutputParser()
        return self._clean_sql(
            chain.invoke(
                {
                    "question": question,
                    "schema_context": schema_context,
                }
            )
        )

    def _has_llm_credentials(self) -> bool:
        if self.llm is not None:
            return True

        provider = self._normalized_provider()
        if provider == "openai":
            return bool(self.settings.openai_api_key)
        return False

    def _missing_llm_configuration_message(self) -> str:
        provider = self._normalized_provider()
        if provider == "openai":
            return "ENABLE_LLM_TEXT_TO_SQL=true but OPENAI_API_KEY is missing."
        return f"Unsupported LLM_PROVIDER: {self.settings.llm_provider}."

    def _normalized_provider(self) -> str:
        return self.settings.llm_provider.strip().lower()

    def _build_openai_llm(self):
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise RuntimeError(
                "langchain-openai is required when LLM_PROVIDER=openai."
            ) from exc

        return ChatOpenAI(
            model=self.settings.text_to_sql_model,
            temperature=0,
            api_key=self.settings.openai_api_key,
        )

    def _clean_sql(self, sql: str) -> str:
        cleaned = sql.strip()
        if cleaned.startswith("```"):
            first_line, _, rest = cleaned.partition("\n")
            if first_line.lower() in {"```sql", "```"}:
                cleaned = rest.strip()
            cleaned = cleaned.removesuffix("```").strip()
        return cleaned

    def _build_schema_context(self, schemas: list[RetrievedSchema]) -> str:
        return "\n\n---\n\n".join(
            f"# schema: {schema.name}\n\n{schema.content}"
            for schema in schemas
        )

    def _generate_placeholder_sql(self, schemas: list[RetrievedSchema]) -> str:
        schema_names = {schema.name for schema in schemas}

        if {"users", "places", "posts"}.issubset(schema_names):
            return (
                "SELECT\n"
                "  e.experience_id,\n"
                "  e.name AS place_name,\n"
                "  c.name AS category_name,\n"
                "  pl.road_address,\n"
                "  COUNT(po.post_id) AS post_count,\n"
                "  AVG(CASE\n"
                "    WHEN ul.gender = 'MALE' THEN po.user_left_rate\n"
                "    WHEN ur.gender = 'MALE' THEN po.user_right_rate\n"
                "  END) AS avg_male_rate\n"
                "FROM experience e\n"
                "JOIN place pl ON pl.experience_id = e.experience_id\n"
                "LEFT JOIN category c ON c.category_id = pl.category_id\n"
                "JOIN post po ON po.experience_id = e.experience_id\n"
                "JOIN couple co ON co.couple_id = po.couple_id\n"
                "LEFT JOIN `user` ul ON ul.user_id = co.user_left\n"
                "LEFT JOIN `user` ur ON ur.user_id = co.user_right\n"
                "WHERE e.dtype = 'PLACE'\n"
                "  AND e.deleted_at IS NULL\n"
                "  AND po.deleted_at IS NULL\n"
                "  AND co.deleted_at IS NULL\n"
                "  AND po.status = 'COMPLETE'\n"
                "  AND (\n"
                "    (ul.gender = 'MALE' AND TIMESTAMPDIFF(YEAR, ul.birthday, CURRENT_DATE) BETWEEN 20 AND 29)\n"
                "    OR (ur.gender = 'MALE' AND TIMESTAMPDIFF(YEAR, ur.birthday, CURRENT_DATE) BETWEEN 20 AND 29)\n"
                "  )\n"
                "GROUP BY e.experience_id, e.name, c.name, pl.road_address\n"
                "ORDER BY post_count DESC, avg_male_rate DESC\n"
                "LIMIT 10;"
            )

        if "places" in schema_names and "posts" in schema_names:
            return (
                "SELECT\n"
                "  e.experience_id,\n"
                "  e.name AS place_name,\n"
                "  c.name AS category_name,\n"
                "  pl.road_address,\n"
                "  COUNT(po.post_id) AS post_count,\n"
                "  AVG(po.rate) AS avg_rate\n"
                "FROM experience e\n"
                "JOIN place pl ON pl.experience_id = e.experience_id\n"
                "LEFT JOIN category c ON c.category_id = pl.category_id\n"
                "JOIN post po ON po.experience_id = e.experience_id\n"
                "WHERE e.dtype = 'PLACE'\n"
                "  AND e.deleted_at IS NULL\n"
                "  AND po.deleted_at IS NULL\n"
                "  AND po.status = 'COMPLETE'\n"
                "GROUP BY e.experience_id, e.name, c.name, pl.road_address\n"
                "ORDER BY post_count DESC, avg_rate DESC\n"
                "LIMIT 10;"
            )

        return "SELECT 'TODO: generate SQL with LangChain' AS message LIMIT 10;"
