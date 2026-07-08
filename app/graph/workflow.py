from langgraph.graph import END, StateGraph

from app.graph.nodes.intent_node import intent_node
from app.graph.nodes.schema_node import schema_node
from app.graph.nodes.sql_node import sql_node
from app.graph.state import ChatState


def _route_after_intent(state: ChatState) -> str:
    if not state.get("allowed"):
        return "end"
    return "schema"


def build_chat_graph():
    graph = StateGraph(ChatState)

    graph.add_node("intent", intent_node)
    graph.add_node("schema", schema_node)
    graph.add_node("sql", sql_node)

    graph.set_entry_point("intent")

    graph.add_conditional_edges(
        "intent",
        _route_after_intent,
        {
            "schema": "schema",
            "end": END,
        },
    )
    graph.add_edge("schema", "sql")
    graph.add_edge("sql", END)

    return graph.compile()


chat_graph = build_chat_graph()


def run_chat_workflow(message: str, user_id: str | None = None, couple_id: str | None = None) -> ChatState:
    initial_state: ChatState = {
        "message": message,
        "user_id": user_id,
        "couple_id": couple_id,
    }
    return chat_graph.invoke(initial_state)
