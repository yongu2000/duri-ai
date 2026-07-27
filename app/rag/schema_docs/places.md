# places

두리의 장소 경험을 조회하기 위한 schema입니다.

## tables

### experience

Spring JPA Entity: `Experience`

`Experience`는 JOINED 상속의 부모 테이블입니다. 장소는 `experience.dtype = 'PLACE'`이고, 상세 장소 정보는 `place` 테이블에 있습니다.

allowed_columns:
- experience_id: 경험 식별자
- name: 경험/장소 이름
- dtype: `PLACE`, `VIDEO`
- created_at
- modified_at
- deleted_at

rules:
- 장소 조회는 `experience.dtype = 'PLACE'` 조건을 사용합니다.
- 삭제되지 않은 경험만 조회합니다: `experience.deleted_at IS NULL`

### place

Spring JPA Entity: `Place`

allowed_columns:
- experience_id: `experience.experience_id`와 연결되는 장소 식별자
- url: 장소 URL
- category_id: 카테고리 FK
- address: 지번 주소
- road_address: 도로명 주소
- x: 경도
- y: 위도

forbidden_columns:
- phone

join_rules:
- `place.experience_id = experience.experience_id`
- `place.category_id = category.category_id`

### category

Spring JPA Entity: `Category`

allowed_columns:
- category_id
- name
- parent_id

join_rules:
- `category.parent_id = parent.category_id`

business_rules:
- 카페 질문은 `category.name LIKE '%카페%'`를 우선 사용합니다.
- 지역 질문은 `place.address` 또는 `place.road_address`에서 지역명을 검색합니다.

### experience_stat

Spring JPA Entity: `ExperienceStat`

allowed_columns:
- experience_id: `experience.experience_id`와 연결
- post_count
- like_count
- view_count
- rate
- created_at
- modified_at
- deleted_at

join_rules:
- `experience_stat.experience_id = experience.experience_id`

business_rules:
- 인기 장소 기본 기준은 `experience_stat.post_count DESC`, `experience_stat.like_count DESC`입니다.
- 조회수 기준 질문은 `experience_stat.view_count DESC`를 사용합니다.
- 평점/만족도 기준 질문은 `post.rate` 평균 또는 `experience_stat.rate`를 참고합니다.
- 삭제되지 않은 통계만 조회합니다: `experience_stat.deleted_at IS NULL`
