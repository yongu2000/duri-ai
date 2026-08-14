import logging

from pydantic import ValidationError

from app.analyzers.place_feature import (
    PROMPT_BUILDERS,
    PlaceFeatureAnalyzer,
    PlaceFeatureInvalidResponseError,
    PlaceFeatureProviderUnavailableError,
    PlaceFeatureRateLimitError,
)
from app.core.config import Settings, get_settings
from app.models.place_feature import (
    FeatureTag,
    PlaceFeatureAnalyzeRequest,
    PlaceFeatureAnalyzeResponse,
    PriceLevel,
)

logger = logging.getLogger(__name__)


class PlaceFeatureRequestError(Exception):
    pass


class PlaceFeatureResponseValidationError(Exception):
    pass


class PlaceFeatureService:
    def __init__(self, analyzer: PlaceFeatureAnalyzer, settings: Settings | None = None) -> None:
        self.analyzer = analyzer
        self.settings = settings or get_settings()

    async def analyze(self, request: PlaceFeatureAnalyzeRequest) -> PlaceFeatureAnalyzeResponse:
        self._validate_request_policy(request)

        try:
            raw_result = await self.analyzer.analyze(request)
            response = self._parse_response(raw_result)
            self._validate_response_policy(request, response)
            return response
        except (PlaceFeatureRateLimitError, PlaceFeatureProviderUnavailableError):
            raise
        except PlaceFeatureInvalidResponseError:
            raise
        except ValidationError as exc:
            self._log_schema_validation_error(request, exc)
            raise PlaceFeatureResponseValidationError("LLM response schema validation failed.") from exc

    def _validate_request_policy(self, request: PlaceFeatureAnalyzeRequest) -> None:
        if request.prompt_version not in PROMPT_BUILDERS:
            raise PlaceFeatureRequestError("Unsupported promptVersion")
        if request.model_name not in {None, "configured-by-ai-server"}:
            raise PlaceFeatureRequestError("modelName must be configured-by-ai-server")

    def _parse_response(self, raw_result: object) -> PlaceFeatureAnalyzeResponse:
        if isinstance(raw_result, PlaceFeatureAnalyzeResponse):
            return raw_result
        return PlaceFeatureAnalyzeResponse.model_validate(raw_result)

    def _validate_response_policy(
        self,
        request: PlaceFeatureAnalyzeRequest,
        response: PlaceFeatureAnalyzeResponse,
    ) -> None:
        allowed_post_ids = {review.post_id for review in request.reviews}
        review_count = len(allowed_post_ids)
        seen_tag_names: set[str] = set()

        for tag in self._all_tags(response):
            if tag.name in seen_tag_names:
                raise PlaceFeatureResponseValidationError("Duplicate tag name across tag arrays.")
            seen_tag_names.add(tag.name)

            evidence_ids = set(tag.evidence_post_ids)
            if not evidence_ids.issubset(allowed_post_ids):
                raise PlaceFeatureResponseValidationError(
                    "evidencePostIds must contain only request post IDs."
                )
            if tag.evidence_post_count != len(evidence_ids):
                tag.evidence_post_count = len(evidence_ids)
            if tag.evidence_post_count > review_count:
                raise PlaceFeatureResponseValidationError(
                    "evidencePostCount must not exceed input post count."
                )
            if tag.mention_count < tag.evidence_post_count:
                tag.mention_count = tag.evidence_post_count

        if response.price_level not in set(PriceLevel):
            raise PlaceFeatureResponseValidationError("Invalid priceLevel.")

    def _all_tags(self, response: PlaceFeatureAnalyzeResponse) -> list[FeatureTag]:
        return (
            response.positive_tags
            + response.negative_tags
            + response.situation_tags
            + response.space_tags
        )

    def _log_schema_validation_error(
        self,
        request: PlaceFeatureAnalyzeRequest,
        exc: ValidationError,
    ) -> None:
        logger.warning(
            "Place feature LLM schema validation failed",
            extra={
                "experience_id": request.experience_id,
                "prompt_version": request.prompt_version,
                "model": self.settings.place_feature_model,
                "review_count": len(request.reviews),
                "errors": [
                    {
                        "loc": list(error.get("loc", [])),
                        "type": error.get("type"),
                        "msg": error.get("msg"),
                        "input_type": type(error.get("input")).__name__,
                    }
                    for error in exc.errors()
                ],
            },
        )
