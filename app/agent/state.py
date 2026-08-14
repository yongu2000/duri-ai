from typing import TypedDict


class DuriAgentState(TypedDict, total=False):
    thread_id: str
    message: str
    latitude: float | None
    longitude: float | None
    intent: str
    location: str | None
    constraints: dict
    place_candidates: list[dict]
    ranked_candidates: list[dict]
    current_plan: dict | None
    excluded_place_ids: list[str]
    recommendation_parse_reason: str | None
    answer: str | None
    used_tools: list[str]
    error: str | None
