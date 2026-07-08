from app.graph.state import ChatState


def sql_node(state: ChatState) -> ChatState:
    if not state.get("allowed"):
        return state

    # TODO: LLM 기반 Text-to-SQL 생성으로 교체 예정
    placeholder_sql = "SELECT 'TODO: generate SQL with LLM' AS message LIMIT 1;"

    return {
        **state,
        "sql": placeholder_sql,
        "answer": "현재는 FastAPI/LangGraph 뼈대 단계입니다. 다음 단계에서 Schema RAG와 LLM 기반 SQL 생성을 붙이면 됩니다.",
    }
