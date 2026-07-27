from app.chains.answer_chain import AnswerChain


def test_answer_chain_summarizes_place_rows() -> None:
    rows = [
        {
            "place_name": "성수 감성 카페",
            "category_name": "카페",
            "post_count": 42,
            "avg_male_rate": 4.65,
        },
        {
            "place_name": "한강 피크닉존",
            "category_name": "야외",
            "post_count": 31,
            "avg_male_rate": 4.2,
        },
        {
            "place_name": "홍대 보드게임 카페",
            "category_name": "실내",
            "post_count": 20,
            "avg_male_rate": 4.0,
        },
        {
            "place_name": "잠실 전시관",
            "category_name": "전시",
            "post_count": 12,
            "avg_male_rate": 3.9,
        },
    ]

    answer = AnswerChain().generate(question="추천해줘", rows=rows, schemas=[])

    assert "조회 결과 상위 4건 중" in answer
    assert "1. 성수 감성 카페(카페, 기록 42건, 평균 4.7점)" in answer
    assert "2. 한강 피크닉존(야외, 기록 31건, 평균 4.2점)" in answer
    assert "3. 홍대 보드게임 카페(실내, 기록 20건, 평균 4.0점)" in answer
    assert "이외에도 1곳이 더 조회됐습니다." in answer


def test_answer_chain_keeps_placeholder_when_rows_are_empty() -> None:
    answer = AnswerChain().generate(question="추천해줘", rows=[], schemas=[])

    assert answer == "현재는 SQL 생성 테스트 단계이며, 실제 DB 조회는 아직 연결하지 않았습니다."
