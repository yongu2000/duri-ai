import json
from pathlib import Path

from app.models.place import PlaceCandidate
from app.models.recommendation import RecommendationConstraints
from app.providers.place.base import PlaceProvider


_LOCATION_ALIASES = {
    "성수": "seongsu",
    "서울": "seoul",
    "홍대": "hongdae",
    "익선": "ikseon",
    "잠실": "jamsil",
    "여의도": "yeouido",
    "문래": "mullae",
}


class MockPlaceProvider(PlaceProvider):
    def __init__(self, data_path: Path | None = None) -> None:
        self.data_path = data_path or Path("app/data/mock_places.json")

    async def search(
        self,
        *,
        location: str | None,
        latitude: float | None = None,
        longitude: float | None = None,
        constraints: RecommendationConstraints,
        excluded_place_ids: list[str],
    ) -> list[PlaceCandidate]:
        places = [
            PlaceCandidate.model_validate(item)
            for item in json.loads(self.data_path.read_text(encoding="utf-8"))
        ]
        excluded = set(excluded_place_ids)
        categories = {category.upper() for category in constraints.categories}
        excluded_categories = {category.upper() for category in constraints.excluded_categories}
        normalized_location = (location or "").lower()
        location_alias = _LOCATION_ALIASES.get(location or "", normalized_location)

        filtered: list[PlaceCandidate] = []
        for place in places:
            if place.place_id in excluded:
                continue
            if categories and place.category.upper() not in categories:
                continue
            if excluded_categories and place.category.upper() in excluded_categories:
                continue
            if constraints.indoor is True and not place.indoor:
                continue
            if constraints.outdoor is True and place.indoor:
                continue
            if constraints.budget_total is not None and place.average_cost is not None:
                if place.average_cost > constraints.budget_total:
                    continue
            if normalized_location and location_alias not in place.region.lower():
                if location_alias not in (place.address or "").lower():
                    continue
            filtered.append(place)

        return filtered
