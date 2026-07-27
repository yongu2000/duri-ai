# posts

커플이 남긴 경험 기록, 평점, 좋아요, 댓글 통계를 조회하기 위한 schema입니다.

## tables

### post

Spring JPA Entity: `Post`

allowed_columns:
- post_id
- title
- experience_id
- date
- rate: 커플 양쪽 평점 평균
- user_left_rate
- user_right_rate
- couple_id
- scope: `PRIVATE`, `PUBLIC`
- status: `PENDING`, `COMPLETE`
- created_at
- modified_at
- deleted_at

forbidden_columns:
- user_left_comment
- user_right_comment

join_rules:
- `post.experience_id = experience.experience_id`
- `post.couple_id = couple.couple_id`
- `post.post_id = post_stat.post_id`

rules:
- 삭제되지 않은 게시글만 조회합니다: `post.deleted_at IS NULL`
- 평점 분석은 완성된 기록만 사용합니다: `post.status = 'COMPLETE'`
- 공개 데이터만 조회해야 하는 경우 `post.scope = 'PUBLIC'` 조건을 사용합니다.

### post_stat

Spring JPA Entity: `PostStat`

allowed_columns:
- post_id
- like_count
- view_count
- comment_count
- created_at
- modified_at
- deleted_at

join_rules:
- `post_stat.post_id = post.post_id`

rules:
- 삭제되지 않은 통계만 조회합니다: `post_stat.deleted_at IS NULL`

### like_post

Spring JPA Entity: `LikePost`

allowed_columns:
- like_post_id
- couple_id
- post_id
- created_at
- modified_at
- deleted_at

join_rules:
- `like_post.post_id = post.post_id`
- `like_post.couple_id = couple.couple_id`

rules:
- 삭제되지 않은 좋아요만 조회합니다: `like_post.deleted_at IS NULL`

### comment

Spring JPA Entity: `Comment`

allowed_columns:
- comment_id
- couple_id
- post_id
- parent_comment_id
- reply_to_comment_id
- created_at
- modified_at
- deleted_at

forbidden_columns:
- content

join_rules:
- `comment.post_id = post.post_id`
- `comment.couple_id = couple.couple_id`

rules:
- 댓글 내용은 사용자 응답에 노출하지 않습니다.
- 댓글 분석은 개수/활성도 기준으로만 사용합니다.
