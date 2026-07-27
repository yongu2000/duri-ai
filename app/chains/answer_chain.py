from app.rag.schema_retriever import RetrievedSchema


class AnswerChain:
    max_items = 3

    def generate(
        self,
        *,
        question: str,
        rows: list[dict],
        schemas: list[RetrievedSchema],
    ) -> str:
        if rows:
            return self._generate_rows_summary(rows)

        return "현재는 SQL 생성 테스트 단계이며, 실제 DB 조회는 아직 연결하지 않았습니다."

    def _generate_rows_summary(self, rows: list[dict]) -> str:
        item_summaries = [
            self._format_place_row(index=index, row=row)
            for index, row in enumerate(rows[: self.max_items], start=1)
        ]
        suffix = ""
        if len(rows) > self.max_items:
            suffix = f" 이외에도 {len(rows) - self.max_items}곳이 더 조회됐습니다."

        return f"조회 결과 상위 {len(rows)}건 중 {', '.join(item_summaries)}를 추천할 수 있습니다.{suffix}"

    def _format_place_row(self, *, index: int, row: dict) -> str:
        name = row.get("place_name") or row.get("name") or row.get("title") or "이름 없는 장소"
        details: list[str] = []

        category = row.get("category_name")
        if category:
            details.append(str(category))

        post_count = row.get("post_count")
        if post_count is not None:
            details.append(f"기록 {post_count}건")

        avg_rate = row.get("avg_male_rate", row.get("avg_rate"))
        if avg_rate is not None:
            details.append(f"평균 {self._format_number(avg_rate)}점")

        if not details:
            return f"{index}. {name}"

        return f"{index}. {name}({', '.join(details)})"

    def _format_number(self, value) -> str:
        if isinstance(value, float):
            return f"{value:.1f}"
        return str(value)
