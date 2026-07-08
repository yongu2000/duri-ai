# duri-ai

두리 앱의 AI 기능을 담당하는 FastAPI 기반 서버입니다.

## 목표

- 두리 관련 질문인지 판별
- Schema RAG 기반 Text-to-SQL 생성
- Spring Boot 서버와 연동하여 SQL 검증/실행
- 결과를 자연어로 요약
- 향후 LangGraph 기반 개인화 추천 Agent로 확장

## 실행 방법

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

## 테스트

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"20대 남자들이 좋아하는 데이트 장소 알려줘", "user_id":"1"}'
```

## 현재 구조

```text
app/
  api/          # FastAPI router
  core/         # config
  graph/        # LangGraph workflow
  rag/          # schema docs
  schemas/      # request/response DTO
  services/     # application service
```
