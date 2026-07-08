from pathlib import Path

from app.graph.state import ChatState

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "rag" / "schema_docs"


def schema_node(state: ChatState) -> ChatState:
    if not state.get("allowed"):
        return state

    docs: list[str] = []
    for file_path in sorted(SCHEMA_DIR.glob("*.md")):
        docs.append(file_path.read_text(encoding="utf-8"))

    return {
        **state,
        "schema_context": "\n\n---\n\n".join(docs),
    }
