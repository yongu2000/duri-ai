import hashlib
import logging
from typing import Any
from urllib.parse import urljoin

import httpx

from app.core.config import Settings
from app.models.place import PlaceCandidate
from app.models.recommendation import RecommendationConstraints
from app.providers.place.base import PlaceProvider


_CATEGORY_NAME_MAP = {
    "CAFE": "카페",
    "EXHIBITION": "전시",
    "MOVIE": "영화",
    "RESTAURANT": "음식점",
    "BAR": "술집",
    "THEME_PARK": "테마파크",
    "PARK": "공원",
}

_INDOOR_HINTS = {
    "카페",
    "전시",
    "영화",
    "공방",
    "쇼핑",
    "문구",
    "음식점",
    "식당",
    "술집",
    "주점",
    "실내",
}

logger = logging.getLogger(__name__)


class SpringPlaceProvider(PlaceProvider):
    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not settings.spring_internal_api_key:
            raise ValueError("SPRING_INTERNAL_API_KEY is required when PLACE_PROVIDER=spring")

        self.settings = settings
        self.client = client

    async def search(
        self,
        *,
        location: str | None,
        latitude: float | None = None,
        longitude: float | None = None,
        constraints: RecommendationConstraints,
        excluded_place_ids: list[str],
    ) -> list[PlaceCandidate]:
        payload = self._build_payload(
            location=location,
            latitude=latitude,
            longitude=longitude,
            constraints=constraints,
        )
        headers = {"X-Internal-Api-Key": self.settings.spring_internal_api_key or ""}
        url = urljoin(
            self.settings.spring_internal_base_url.rstrip("/") + "/",
            self.settings.spring_place_recommend_path.lstrip("/"),
        )
        logger.info("[SpringPlaceProvider] request url=%s payload=%s", url, payload)
        print(f"[SpringPlaceProvider] request url={url} payload={payload}", flush=True)

        if self.client is not None:
            response = await self.client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            places = self._to_place_candidates(response.json(), excluded_place_ids)
            logger.info("[SpringPlaceProvider] response place_count=%s", len(places))
            print(f"[SpringPlaceProvider] response place_count={len(places)}", flush=True)
            return places

        async with httpx.AsyncClient(
            timeout=self.settings.spring_internal_timeout_seconds,
        ) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            places = self._to_place_candidates(response.json(), excluded_place_ids)
            logger.info("[SpringPlaceProvider] response place_count=%s", len(places))
            print(f"[SpringPlaceProvider] response place_count={len(places)}", flush=True)
            return places

    def _build_payload(
        self,
        *,
        location: str | None,
        latitude: float | None,
        longitude: float | None,
        constraints: RecommendationConstraints,
    ) -> dict[str, Any]:
        category_names = [
            _CATEGORY_NAME_MAP.get(category.upper(), category)
            for category in constraints.categories
        ]
        return {
            "keyword": constraints.search_keyword,
            "region": location,
            "categoryNames": category_names,
            "categoryIds": [],
            "latitude": latitude,
            "longitude": longitude,
            "radiusKm": constraints.max_distance_km,
            "limit": 10,
            "allowExternalFallback": True,
        }

    def _to_place_candidates(
        self,
        payload: Any,
        excluded_place_ids: list[str],
    ) -> list[PlaceCandidate]:
        if not isinstance(payload, list):
            return []

        excluded = set(excluded_place_ids)
        places: list[PlaceCandidate] = []
        for item in payload:
            if not isinstance(item, dict):
                continue

            place_id = self._place_id(item)
            if place_id in excluded:
                continue

            places.append(
                PlaceCandidate(
                    place_id=place_id,
                    name=item.get("name") or "알 수 없는 장소",
                    category=item.get("category") or "장소",
                    region=self._region(item),
                    address=item.get("roadAddress") or item.get("address"),
                    indoor=self._infer_indoor(item),
                    average_cost=None,
                    rating=item.get("avgRate"),
                    latitude=item.get("latitude"),
                    longitude=item.get("longitude"),
                    tags=self._tags(item),
                    description=self._description(item),
                )
            )
        return places

    def _place_id(self, item: dict[str, Any]) -> str:
        source = item.get("source") or "DURI"
        experience_id = item.get("experienceId")
        if experience_id is not None:
            return f"{source}:{experience_id}"

        seed = "|".join(
            str(item.get(key) or "")
            for key in ("name", "roadAddress", "address", "latitude", "longitude")
        )
        digest = hashlib.sha1(seed.encode("utf-8")).hexdigest()[:12]
        return f"{source}:{digest}"

    def _region(self, item: dict[str, Any]) -> str:
        address = item.get("roadAddress") or item.get("address") or ""
        parts = address.split()
        return " ".join(parts[:2]) if parts else "UNKNOWN"

    def _infer_indoor(self, item: dict[str, Any]) -> bool:
        values = [
            item.get("category") or "",
            " ".join(item.get("categoryPath") or []),
        ]
        haystack = " ".join(values)
        return any(keyword in haystack for keyword in _INDOOR_HINTS)

    def _tags(self, item: dict[str, Any]) -> list[str]:
        tags = [item.get("source") or "DURI"]
        tags.extend(item.get("categoryPath") or [])
        distance = item.get("distanceKm")
        if distance is not None:
            tags.append(f"{distance:.1f}km")
        return [tag for tag in tags if tag]

    def _description(self, item: dict[str, Any]) -> str:
        source = item.get("source") or "DURI"
        if source == "KAKAO":
            return "두리 데이터가 부족해 카카오맵에서 보강한 장소입니다."

        post_count = item.get("postCount") or 0
        avg_rate = item.get("avgRate")
        if avg_rate is None:
            return f"두리 게시글 {post_count}개를 기준으로 추천된 장소입니다."
        return f"두리 게시글 {post_count}개와 평균 평점 {avg_rate:.1f}점을 기준으로 추천된 장소입니다."
