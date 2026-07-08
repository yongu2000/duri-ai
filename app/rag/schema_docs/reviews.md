# reviews

사용자가 데이트 경험에 대해 남긴 리뷰입니다.

## 허용 컬럼
- id: 리뷰 식별자
- user_id: 작성자 id
- place_id: 데이트 장소 id
- rating: 평점
- created_at: 리뷰 작성일

## 비즈니스 규칙
- 인기 기본 기준은 review_count DESC입니다.
- 만족도 기준이 포함되면 avg_rating DESC를 함께 고려합니다.
