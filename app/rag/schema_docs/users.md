# users

두리 사용자와 커플 관계 분석에 필요한 schema입니다.

## tables

### `user`

Spring JPA Entity: `User`

주의: 실제 테이블명은 MySQL 예약어와 충돌할 수 있으므로 SQL에서는 백틱으로 감싼 `` `user` `` 형태를 사용합니다.

allowed_columns:
- user_id: 사용자 식별자
- name: 사용자 이름. 개인 식별성이 있으므로 최종 사용자 응답에는 직접 노출하지 않습니다.
- birthday: 생년월일. 연령대 계산에 사용합니다.
- gender: 성별. `MALE`, `FEMALE`
- position: 커플 내 위치. `LEFT`, `RIGHT`
- created_at
- modified_at
- deleted_at

forbidden_columns:
- email
- username
- password
- couple_code
- role
- profile_image_url
- provider

rules:
- 삭제되지 않은 사용자만 조회합니다: ``u.deleted_at IS NULL``
- 20대 조건은 MySQL 기준 `TIMESTAMPDIFF(YEAR, u.birthday, CURRENT_DATE) BETWEEN 20 AND 29`를 사용합니다.
- 성별 조건은 `u.gender = 'MALE'` 또는 `u.gender = 'FEMALE'`을 사용합니다.

### couple

Spring JPA Entity: `Couple`

allowed_columns:
- couple_id: 커플 식별자
- user_left: 왼쪽 사용자 FK
- user_right: 오른쪽 사용자 FK
- created_at
- modified_at
- deleted_at

forbidden_columns:
- name
- code
- bio

join_rules:
- `couple.user_left = user.user_id`
- `couple.user_right = user.user_id`

rules:
- 삭제되지 않은 커플만 조회합니다: `couple.deleted_at IS NULL`
