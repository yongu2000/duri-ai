from app.graph.state import ChatState

DURI_KEYWORDS = {
    "데이트", "장소", "코스", "맛집", "카페", "영화", "리뷰", "평점",
    "인기", "추천", "커플", "지역", "서울", "부산", "남자", "여자", "20대", "30대",
}


def intent_node(state: ChatState) -> ChatState:
    message = state["message"]
    is_duri_related = any(keyword in message for keyword in DURI_KEYWORDS)

    if not is_duri_related:
        return {
            **state,
            "allowed": False,
            "intent": "OUT_OF_SCOPE",
            "reason": "두리 서비스 데이터와 관련 없는 질문입니다.",
            "answer": "두리 데이터와 관련된 질문만 답변할 수 있습니다. 데이트 장소, 리뷰, 평점, 인기 코스, 연령대별 선호도처럼 두리 서비스 데이터에 관한 질문을 해주세요.",
        }

    return {
        **state,
        "allowed": True,
        "intent": "DURI_ANALYTICS",
        "reason": "두리 데이터 분석 질문입니다.",
    }
