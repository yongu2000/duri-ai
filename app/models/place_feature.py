from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PriceLevel(StrEnum):
    CHEAP = "CHEAP"
    NORMAL = "NORMAL"
    EXPENSIVE = "EXPENSIVE"
    UNKNOWN = "UNKNOWN"


class PlaceReview(BaseModel):
    post_id: int = Field(..., alias="postId", gt=0)
    title: str | None = Field(default=None, max_length=300)
    comment: str = Field(..., min_length=1, max_length=2000)
    rate: float | None = Field(default=None, ge=0, le=10)
    modified_at: datetime | None = Field(default=None, alias="modifiedAt")

    @field_validator("comment")
    @classmethod
    def reject_blank_comment(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("comment must not be blank")
        return stripped

    model_config = ConfigDict(populate_by_name=True)


class PlaceFeatureAnalyzeRequest(BaseModel):
    experience_id: int = Field(..., alias="experienceId", gt=0)
    prompt_version: str = Field(..., alias="promptVersion", min_length=1, max_length=100)
    model_name: str | None = Field(default=None, alias="modelName", max_length=100)
    reviews: list[PlaceReview] = Field(..., min_length=1, max_length=100)

    model_config = ConfigDict(populate_by_name=True)


class FeatureTag(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    mention_count: int = Field(..., alias="mentionCount", ge=0)
    evidence_post_count: int = Field(..., alias="evidencePostCount", ge=0)
    evidence_post_ids: list[int] = Field(default_factory=list, alias="evidencePostIds")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("tag name must not be blank")
        return stripped

    @field_validator("evidence_post_ids")
    @classmethod
    def reject_negative_evidence_ids(cls, value: list[int]) -> list[int]:
        if any(post_id <= 0 for post_id in value):
            raise ValueError("evidencePostIds must contain positive post IDs")
        return list(dict.fromkeys(value))

    @model_validator(mode="after")
    def normalize_evidence_count(self) -> "FeatureTag":
        unique_count = len(self.evidence_post_ids)
        self.evidence_post_count = unique_count
        if self.mention_count < self.evidence_post_count:
            self.mention_count = self.evidence_post_count
        return self

    model_config = ConfigDict(populate_by_name=True)


class PlaceFeatureAnalyzeResponse(BaseModel):
    summary: str = Field(..., min_length=1, max_length=1000)
    positive_tags: list[FeatureTag] = Field(default_factory=list, alias="positiveTags")
    negative_tags: list[FeatureTag] = Field(default_factory=list, alias="negativeTags")
    situation_tags: list[FeatureTag] = Field(default_factory=list, alias="situationTags")
    space_tags: list[FeatureTag] = Field(default_factory=list, alias="spaceTags")
    price_level: PriceLevel = Field(..., alias="priceLevel")

    @field_validator(
        "positive_tags",
        "negative_tags",
        "situation_tags",
        "space_tags",
        mode="before",
    )
    @classmethod
    def normalize_missing_tag_arrays(cls, value):
        return [] if value is None else value

    @field_validator(
        "positive_tags",
        "negative_tags",
        "situation_tags",
        "space_tags",
    )
    @classmethod
    def limit_tag_arrays(cls, value: list[FeatureTag]) -> list[FeatureTag]:
        return value[:12]

    @field_validator("summary")
    @classmethod
    def normalize_summary(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("summary must not be blank")
        return stripped

    model_config = ConfigDict(populate_by_name=True)
