# agents/router_agent.py

from app.utils.query_utils import normalize_query
from app.debug import debug_print, DebugConfig


def route_and_plan(question: str) -> dict:
    """
    Decide whether to use RAG or direct answer.
    If RAG is needed, also produce a retrieval plan.
    """

    normalized_q = normalize_query(question)

    rag_triggers = [
        "this document",
        "this pdf",
        "according to",
        "page",
        "the document",
        "in the paper",
        "in the pdf"
    ]

    use_rag = any(trigger in normalized_q for trigger in rag_triggers)
    route = "rag" if use_rag else "direct"

    search_plan = (
        {"search_query": normalized_q, "top_k": 8}
        if route == "rag"
        else None
    )

    debug_print(
        DebugConfig.SHOW_ROUTER,
        f"Question: {normalized_q}, Route: {route}, Search plan: {search_plan}"
    )

    return {
        "route": route,
        "search_plan": search_plan
    }
