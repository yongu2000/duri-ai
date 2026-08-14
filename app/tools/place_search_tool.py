from app.models.place import PlaceCandidate
from app.models.recommendation import RecommendationConstraints
from app.providers.place.base import PlaceProvider


class PlaceSearchTool:
    def __init__(self, provider: PlaceProvider) -> None:
        self.provider = provider

    async def search(
        self,
        *,
        location: str | None,
        latitude: float | None = None,
        longitude: float | None = None,
        constraints: RecommendationConstraints,
        excluded_place_ids: list[str],
    ) -> list[PlaceCandidate]:
        return await self.provider.search(
            location=location,
            latitude=latitude,
            longitude=longitude,
            constraints=constraints,
            excluded_place_ids=excluded_place_ids,
        )
