from app.models.place import PlaceCandidate
from app.models.recommendation import RankedPlace, RecommendationConstraints


def calculate_place_score(
    place: PlaceCandidate,
    constraints: RecommendationConstraints,
) -> RankedPlace:
    score = 50
    reasons: list[str] = []

    if constraints.budget_total is not None and place.average_cost is not None:
        if place.average_cost <= constraints.budget_total:
            score += 10
            reasons.append("within budget")
        else:
            score -= 20
            reasons.append("over budget")
    for mood in constraints.mood:
        if mood.lower() in {tag.lower() for tag in place.tags}:
            score += 10
            reasons.append(f"matches mood: {mood}")
    if place.rating is not None:
        score += min(10, int(round(place.rating * 2)))
        reasons.append("rating reflected")

    return RankedPlace(place=place.model_dump(), score=score, score_reasons=reasons)
