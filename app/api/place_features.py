from fastapi import APIRouter, Depends, HTTPException, status

from app.analyzers.place_feature import (
    LlmPlaceFeatureAnalyzer,
    PlaceFeatureInvalidResponseError,
    PlaceFeatureProviderUnavailableError,
    PlaceFeatureRateLimitError,
)
from app.core.security import verify_x_internal_api_key
from app.models.place_feature import PlaceFeatureAnalyzeRequest, PlaceFeatureAnalyzeResponse
from app.services.place_feature_service import (
    PlaceFeatureRequestError,
    PlaceFeatureResponseValidationError,
    PlaceFeatureService,
)

router = APIRouter(
    prefix="/place-features",
    tags=["internal-place-features"],
    dependencies=[Depends(verify_x_internal_api_key)],
)


def get_place_feature_service() -> PlaceFeatureService:
    return PlaceFeatureService(analyzer=LlmPlaceFeatureAnalyzer())


@router.post("/analyze", response_model=PlaceFeatureAnalyzeResponse)
async def analyze_place_feature(
    request: PlaceFeatureAnalyzeRequest,
    service: PlaceFeatureService = Depends(get_place_feature_service),
) -> PlaceFeatureAnalyzeResponse:
    try:
        return await service.analyze(request)
    except PlaceFeatureRequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except PlaceFeatureRateLimitError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="LLM provider rate limit exceeded",
        ) from exc
    except PlaceFeatureProviderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM provider unavailable",
        ) from exc
    except (PlaceFeatureInvalidResponseError, PlaceFeatureResponseValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
