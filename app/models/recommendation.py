from pydantic import BaseModel, Field


class RecommendationConstraints(BaseModel):
    indoor: bool | None = None
    outdoor: bool | None = None
    search_keyword: str | None = None
    budget_total: int | None = None
    budget_per_person: int | None = None
    transport: str | None = None
    max_distance_km: float | None = None
    categories: list[str] = Field(default_factory=list)
    excluded_categories: list[str] = Field(default_factory=list)
    mood: list[str] = Field(default_factory=list)
    special_occasion: str | None = None


class RankedPlace(BaseModel):
    place: dict
    score: int
    score_reasons: list[str] = Field(default_factory=list)
