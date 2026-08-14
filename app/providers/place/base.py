from typing import Protocol

from app.models.place import PlaceCandidate
from app.models.recommendation import RecommendationConstraints


class PlaceProvider(Protocol):
    async def search(
        self,
        *,
        location: str | None,
        latitude: float | None = None,
        longitude: float | None = None,
        constraints: RecommendationConstraints,
        excluded_place_ids: list[str],
    ) -> list[PlaceCandidate]:
        ...
