from dataclasses import dataclass
from pathlib import Path

SCHEMA_DOCS_DIR = Path(__file__).resolve().parent / "schema_docs"


@dataclass(frozen=True)
class RetrievedSchema:
    name: str
    content: str
    score: int
    matched_keywords: list[str]
    reason: str


class SchemaRetriever:
    schema_order = ("users", "places", "posts")
    schema_keywords = {
        "users": {"사용자", "유저", "남자", "여자", "성별", "연령", "연령대", "20대", "30대"},
        "places": {"데이트", "장소", "코스", "맛집", "카페", "지역", "서울", "부산", "추천"},
        "posts": {"기록", "게시글", "후기", "평점", "인기", "반응", "좋아", "선호", "만족", "많은", "리뷰"},
    }
    schema_reasons = {
        "users": "사용자 성별/연령 조건을 해석하기 위해 users schema를 선택했습니다.",
        "places": "데이트 장소 정보를 조회하기 위해 places schema를 선택했습니다.",
        "posts": "게시글 기록, 평점, 좋아요, 댓글 통계를 계산하기 위해 posts schema를 선택했습니다.",
    }
    fallback_reason = "명확히 매칭된 schema keyword가 없어 기본 Text-to-SQL schema set에 포함했습니다."

    def retrieve(self, question: str) -> list[RetrievedSchema]:
        selected: list[RetrievedSchema] = []

        for name in self.schema_order:
            matched_keywords = self._matched_keywords(question, name)
            if matched_keywords:
                selected.append(
                    self._read_schema(
                        name=name,
                        matched_keywords=matched_keywords,
                        reason=self.schema_reasons[name],
                    )
                )

        if selected:
            return selected

        return [
            self._read_schema(
                name=name,
                matched_keywords=[],
                reason=self.fallback_reason,
            )
            for name in self.schema_order
        ]

    def _matched_keywords(self, question: str, name: str) -> list[str]:
        return sorted(
            keyword
            for keyword in self.schema_keywords[name]
            if keyword in question
        )

    def _read_schema(
        self,
        *,
        name: str,
        matched_keywords: list[str],
        reason: str,
    ) -> RetrievedSchema:
        file_path = SCHEMA_DOCS_DIR / f"{name}.md"
        return RetrievedSchema(
            name=name,
            content=file_path.read_text(encoding="utf-8"),
            score=len(matched_keywords),
            matched_keywords=matched_keywords,
            reason=reason,
        )
