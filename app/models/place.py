from pydantic import BaseModel, Field


class PlaceCandidate(BaseModel):
    place_id: str
    name: str
    category: str
    region: str
    address: str | None = None
    indoor: bool
    average_cost: int | None = None
    rating: float | None = None
    latitude: float | None = None
    longitude: float | None = None
    tags: list[str] = Field(default_factory=list)
    description: str | None = None
