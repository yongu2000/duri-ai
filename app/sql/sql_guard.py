from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SqlValidationResult:
    valid: bool
    sql: str | None
    warnings: list[str]
    errors: list[str]


class SqlGuard:
    forbidden_keywords = {
        "insert",
        "update",
        "delete",
        "drop",
        "alter",
        "truncate",
        "create",
        "grant",
        "revoke",
    }
    allowed_tables = {
        "user",
        "couple",
        "experience",
        "place",
        "category",
        "experience_stat",
        "post",
        "post_stat",
        "like_post",
        "comment",
        "comment_stat",
        "image",
        "genre",
        "experience_genre",
        "video",
    }
    ignored_table_tokens = {"current_date", "current_timestamp"}
    forbidden_columns = {
        "email",
        "password",
        "phone",
        "refresh_token",
        "access_token",
        "oauth",
        "username",
        "couple_code",
        "provider",
        "profile_image_url",
        "code",
        "bio",
        "content",
        "user_left_comment",
        "user_right_comment",
    }

    def validate(self, sql: str) -> SqlValidationResult:
        normalized_sql = sql.strip()
        lowered_sql = normalized_sql.lower()
        warnings: list[str] = []
        errors: list[str] = []

        if not lowered_sql.startswith("select"):
            errors.append("Only SELECT statements are allowed.")

        if self._has_multiple_statements(normalized_sql):
            errors.append("Multiple SQL statements are not allowed.")

        forbidden_keyword = self._find_forbidden_keyword(lowered_sql)
        if forbidden_keyword is not None:
            errors.append(f"Forbidden SQL keyword: {forbidden_keyword}.")

        forbidden_column = self._find_forbidden_column(lowered_sql)
        if forbidden_column is not None:
            errors.append(f"Forbidden column: {forbidden_column}.")

        unknown_tables = self._find_unknown_tables(lowered_sql)
        if unknown_tables:
            errors.append(f"Unknown table: {sorted(unknown_tables)[0]}.")

        unknown_alias = self._find_unknown_alias(lowered_sql)
        if unknown_alias is not None:
            errors.append(f"Unknown table alias: {unknown_alias}.")

        if not self._has_limit(lowered_sql):
            errors.append("LIMIT clause is required.")

        if errors:
            return SqlValidationResult(
                valid=False,
                sql=None,
                warnings=warnings,
                errors=errors,
            )

        return SqlValidationResult(
            valid=True,
            sql=normalized_sql,
            warnings=warnings,
            errors=[],
        )

    def _has_multiple_statements(self, sql: str) -> bool:
        return ";" in sql.rstrip(";")

    def _find_forbidden_keyword(self, lowered_sql: str) -> str | None:
        for keyword in sorted(self.forbidden_keywords):
            if re.search(rf"\b{re.escape(keyword)}\b", lowered_sql):
                return keyword
        return None

    def _find_forbidden_column(self, lowered_sql: str) -> str | None:
        for column in sorted(self.forbidden_columns):
            if re.search(rf"\b{re.escape(column)}\b", lowered_sql):
                return column
        return None

    def _find_unknown_tables(self, lowered_sql: str) -> set[str]:
        table_names = {
            table.strip("`")
            for table in re.findall(r"\b(?:from|join)\s+(`?[a-zA-Z_][a-zA-Z0-9_]*`?)", lowered_sql)
        }
        table_names -= self.ignored_table_tokens
        return table_names - self.allowed_tables

    def _find_unknown_alias(self, lowered_sql: str) -> str | None:
        defined_names = set(self.allowed_tables)
        for table, alias in re.findall(
            r"\b(?:from|join)\s+`?([a-zA-Z_][a-zA-Z0-9_]*)`?(?:\s+(?:as\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
            lowered_sql,
        ):
            defined_names.add(table)
            if alias and alias not in {"on", "where", "join", "left", "right", "inner", "outer", "group", "order", "limit"}:
                defined_names.add(alias)

        for alias in re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\.", lowered_sql):
            if alias not in defined_names:
                return alias

        return None

    def _has_limit(self, lowered_sql: str) -> bool:
        return re.search(r"\blimit\s+\d+\b", lowered_sql) is not None
