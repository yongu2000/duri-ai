# duri-ai

> 현재 코드는 장소 추천 LangGraph와 장소 특징 분석 API만 유지합니다. 아래의 과거
> Text-to-SQL 중심 설명은 초기 실험 기록이며 현재 구현과 다를 수 있습니다.

Spring Boot 기반 두리 앱과 연동되는 FastAPI 기반 AI 전용 서버입니다. 현재 MVP 목표는 복잡한 Agent가 아니라, Spring에서 안전하게 호출할 수 있는 LangChain 기반 Text-to-SQL 서버 뼈대를 만드는 것입니다.

## 프로젝트 목적

- 자연어 질문을 받아 두리 서비스 데이터 분석 요청인지 판단합니다.
- 관련 schema 문서를 선택합니다.
- Text-to-SQL chain 자리에서 SQL 후보를 생성합니다.
- SQL Guard로 SQL 후보의 안전성을 검증합니다.
- answer chain 자리에서 답변을 생성합니다.
- 기본값은 LLM, DB, Vector DB 없이 placeholder 구조로 동작합니다.
- `ENABLE_LLM_TEXT_TO_SQL=true`와 `OPENAI_API_KEY`를 설정하면 Text-to-SQL chain이 OpenAI ChatModel 호출 경로를 사용합니다.

## 역할 분리

- Spring Boot: 사용자 JWT 인증, 권한 검증, 기존 서비스 API, 댓글 작성/좋아요/게시글 작성 같은 쓰기 작업
- FastAPI: AI 추론, 자연어 질문 처리, Text-to-SQL 후보 생성, 답변 생성
- FastAPI는 사용자 JWT를 직접 검증하지 않습니다.
- Spring Boot가 FastAPI를 호출할 때만 Internal API Key를 사용합니다.
- 조회/분석은 read-only DB 실행 계층을 통해 수행할 수 있습니다. `READ_ONLY_DATABASE_URL`이 없으면 SQL 실행을 건너뛰고 빈 결과를 반환합니다.

## MVP 구조

초기에는 LangGraph workflow를 고려했지만, 현재 MVP 흐름은 선형적입니다.

```text
질문 수신
  -> Internal API Key 검증
  -> intent 확인
  -> schema 문서 선택
  -> SQL 후보 생성
  -> SQL Guard 검증
  -> 답변 생성
  -> 응답 반환
```

따라서 현재 핵심 구현은 LangGraph가 아니라 LangChain으로 교체 가능한 선형 구조입니다. LangGraph는 나중에 추천 Agent, Tool 사용, 사용자 확인, 재시도 분기 등이 필요해질 때 다시 도입할 예정입니다.

## 현재 구조

```text
app/
  main.py
  api/
    chat.py
  core/
    config.py
    security.py
  models/
    chat.py
  services/
    chat_service.py
  chains/
    text_to_sql_chain.py
    answer_chain.py
  db/
    read_only_executor.py
  sql/
    sql_guard.py
  rag/
    schema_retriever.py
    schema_docs/
      users.md
      places.md
      posts.md
```

각 계층의 역할은 다음과 같습니다.

- `api/chat.py`: `/api/v1/chat` router와 Internal API Key Dependency 적용
- `core/config.py`: `.env` 기반 설정 관리
- `core/security.py`: Bearer Internal API Key 검증
- `models/chat.py`: request/response 모델
- `services/chat_service.py`: 전체 Text-to-SQL 흐름 제어
- `rag/schema_retriever.py`: 키워드 기반 schema 문서 선택
- `chains/text_to_sql_chain.py`: LangChain `ChatPromptTemplate`로 프롬프트를 구성하고, 현재는 LLM 없이 placeholder SQL 생성
- `chains/answer_chain.py`: 현재는 더미 답변 생성, 나중에 SQL 실행 결과 요약 chain으로 교체
- `db/read_only_executor.py`: SQL Guard를 통과한 SQL을 read-only DB에서 실행. DB URL이 없으면 실행하지 않음
- `sql/sql_guard.py`: SQL 후보가 read-only 조회 조건을 만족하는지 검증

## 실행 방법

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Windows PowerShell에서는 가상환경 활성화를 이렇게 할 수 있습니다.

```powershell
.\.venv\Scripts\Activate.ps1
```

## 환경 변수

`.env`에 Spring Boot 서버가 FastAPI를 호출할 때 사용할 내부 인증 키를 설정합니다.

```env
APP_NAME=duri-ai
APP_ENV=local
API_PREFIX=/api/v1
DURI_INTERNAL_API_KEY=duri-ai-local-secret
ENABLE_DEBUG_RESPONSE=false
ENABLE_LLM_TEXT_TO_SQL=false
LLM_PROVIDER=openai
OPENAI_API_KEY=
TEXT_TO_SQL_MODEL=gpt-4o-mini
READ_ONLY_DATABASE_URL=
READ_ONLY_QUERY_TIMEOUT_SECONDS=10
```

`DURI_INTERNAL_API_KEY`는 필수 값입니다. `.env` 또는 환경 변수에 값이 없으면 서버 시작 시 설정 에러가 발생합니다.

`ENABLE_LLM_TEXT_TO_SQL`은 기본값이 `false`입니다. `true`로 설정하고 `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, `TEXT_TO_SQL_MODEL=gpt-4o-mini`를 제공하면 `text_to_sql_chain.py`가 OpenAI를 사용해 SQL을 생성합니다. 키가 없으면 안전하게 placeholder SQL 경로로 fallback합니다.

LLM이 생성한 SQL도 바로 실행하지 않습니다. 모든 SQL은 `sql/sql_guard.py`를 통과해야 하며, Guard가 실패하면 사용자에게는 안전성 검증 실패 응답만 반환합니다.

`READ_ONLY_DATABASE_URL`이 비어 있으면 SQL 실행은 건너뜁니다. 값이 설정되어 있으면 Guard를 통과한 SQL만 실행하고, 결과 rows를 `data`에 담습니다.

## Internal API Key 인증

`/api/v1/chat` 요청은 다음 헤더를 요구합니다.

```http
Authorization: Bearer duri-ai-local-secret
```

- Authorization 헤더 없음: `401`
- Bearer 형식 아님: `401`
- API Key 불일치: `403`

인증 로직은 router 함수 내부가 아니라 FastAPI Dependency인 `verify_internal_api_key`로 분리되어 있습니다.

## Swagger 테스트

서버 실행 후 Swagger UI에서 테스트할 수 있습니다.

```text
http://localhost:8000/docs
```

Swagger의 `Authorize` 버튼에 Bearer 키를 입력한 뒤 `/api/v1/chat`을 호출합니다.

## HTTP 테스트 요청

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer duri-ai-local-secret" \
  -d '{"message":"20대 남자들이 좋아하는 데이트 장소 알려줘", "user_id":"1"}'
```

예상 사용자 응답 예시는 다음과 같습니다. SQL은 내부 처리 과정의 산출물이므로 기본 응답에는 노출하지 않습니다.

```json
{
  "answer": "현재는 SQL 생성 테스트 단계이며, 실제 DB 조회는 아직 연결하지 않았습니다.",
  "intent": "DURI_ANALYTICS",
  "data": [],
  "debug": null
}
```

개발 중 SQL과 참조 schema를 확인해야 할 때는 `.env`에서 `ENABLE_DEBUG_RESPONSE=true`를 설정할 수 있습니다.

```json
{
  "answer": "현재는 SQL 생성 테스트 단계이며, 실제 DB 조회는 아직 연결하지 않았습니다.",
  "intent": "DURI_ANALYTICS",
  "data": [],
  "debug": {
    "sql": "SELECT ... LIMIT 10;",
    "schemas": ["users", "places", "posts"],
    "sql_valid": true,
    "sql_errors": [],
    "sql_generation_method": "prompt_template_placeholder",
    "sql_warnings": []
  }
}
```

두리 서비스 데이터와 관련 없는 질문은 다음처럼 응답합니다.

```json
{
  "answer": "두리 서비스 데이터와 관련된 질문만 답변할 수 있습니다.",
  "intent": "OUT_OF_SCOPE",
  "data": [],
  "debug": null
}
```

## 자동 테스트

```bash
pytest
```

테스트는 Internal API Key 인증 실패/성공 케이스, 관련 질문의 사용자 응답, 디버그 모드의 SQL 후보 생성, SQL Guard, read-only executor, 무관 질문의 `OUT_OF_SCOPE` 응답을 검증합니다.

## 현재 구현하지 않은 기능

- LLM API 운영 적용
- Ollama 연동
- 실제 MySQL 연동
- 운영 MySQL read-only 연결
- MCP 서버 도입
- Vector DB
- 개인화 추천 Agent
- 댓글 작성/좋아요 등 Action Agent
- 복잡한 LangGraph workflow

## 확장 방향

다음 단계에서는 ChatModel이 생성한 SQL 품질을 테스트하고, 실제 read-only DB URL을 연결한 뒤 실행 결과 기반 답변 생성 chain을 개선합니다.

## LangGraph Agent MVP

기존 Text-to-SQL MVP는 `/api/v1/chat`에 그대로 유지했습니다. 새 Agent 흐름은 `/api/v1/agent/chat`으로 분리했습니다.

목표는 실제 상용 추천 알고리즘을 완성하는 것이 아니라, 다음 구조를 코드로 보여주는 것입니다.

- Intent Router
- Recommendation Graph
- Plan Revision Graph
- Analytics Agent
- Weather Tool
- Place Search Tool
- User Context Tool
- Checkpoint 기반 thread 상태 유지

전체 흐름은 다음과 같습니다.

```mermaid
flowchart TD
    U[User] --> R[Intent Router]

    R -->|RECOMMENDATION| RG[Recommendation Graph]
    R -->|PLAN_MODIFICATION| PG[Plan Revision Graph]
    R -->|ANALYTICS| AA[Analytics Agent]
    R -->|OUT_OF_SCOPE| O[Out of Scope Response]

    RG --> UC[User Context Tool]
    RG --> W[Weather Tool]
    RG --> P[Place Search Tool]
    RG --> RK[Candidate Ranking]
    RG --> IG[Itinerary Generator]

    PG --> CP[Checkpoint State]
    PG --> P

    AA --> TSQL[Text-to-SQL]
    TSQL --> SG[SQL Guard]
    SG --> DB[(Read-only DB)]

    UC --> SPRING[Spring Internal API]
    SPRING --> MAINDB[(Duri DB)]
```

Recommendation Graph는 mock provider만으로 실행됩니다.

```mermaid
flowchart TD
    S[START] --> A[Analyze Request]
    A --> U[Get User Context]
    U --> W[Check Weather]
    W --> P[Search Places]
    P --> R[Rank Candidates]
    R --> I[Generate Itinerary]
    I --> E[END]
```

Agent API 요청 예시는 다음과 같습니다.

```http
POST /api/v1/agent/chat
Authorization: Bearer duri-ai-local-secret
Content-Type: application/json
```

```json
{
  "thread_id": "conversation-123",
  "message": "오늘 비 오는데 성수에서 조용한 실내 데이트 코스 추천해줘",
  "user_id": "1",
  "couple_id": "10",
  "latitude": 37.5445,
  "longitude": 127.0560
}
```

수정 요청은 같은 `thread_id`를 사용합니다.

```json
{
  "thread_id": "conversation-123",
  "message": "우리 차 없어",
  "user_id": "1",
  "couple_id": "10"
}
```

분석 요청은 기존 Text-to-SQL 흐름을 재사용합니다.

```json
{
  "thread_id": "conversation-123",
  "message": "우리 커플은 카페를 몇 번 갔어?",
  "user_id": "1",
  "couple_id": "10"
}
```

Agent 관련 환경 변수는 다음과 같습니다.

```env
WEATHER_PROVIDER=mock
PLACE_PROVIDER=mock
USER_CONTEXT_PROVIDER=mock
SPRING_INTERNAL_BASE_URL=http://localhost:8080
CHECKPOINT_PROVIDER=sqlite
CHECKPOINT_DB_PATH=./app/data/checkpoints.db
```

현재 provider는 mock 구현만 사용합니다. Spring API, 실제 날씨 API, 외부 장소 검색 API는 아직 연결하지 않았습니다.
