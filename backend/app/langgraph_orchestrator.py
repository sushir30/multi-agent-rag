# langgraph_orchestrator.py

from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END

from app.utils.query_utils import normalize_query, is_semantic_followup
from app.agents.router_agent import route_and_plan
from app.agents.rag_agent import rag_agent
from app.agents.writer_agent import WriterAgent
from app.memory.conversation_memory import ConversationMemory
from app.memory.session_memory import SessionMemory
from app.utils.request_id import generate_request_id
from app.debug import debug_print, DebugConfig


# ============================================================
# GLOBALS
# ============================================================

writer_agent = WriterAgent()
session_memory = SessionMemory()


# ============================================================
# GRAPH STATE
# ============================================================

class PipelineState(TypedDict):
    request_id: str
    session_id: str
    question: str
    normalized_question: str
    route: str
    search_plan: Optional[dict]
    retrieved_chunks: List[dict]
    writer_output: Optional[dict]
    memory: ConversationMemory
    reuse_context: bool


# ============================================================
# GRAPH NODES
# ============================================================

def normalize_and_detect_followup(state: PipelineState) -> PipelineState:
    debug_print(DebugConfig.SHOW_PIPELINE, f"[REQ {state['request_id']}] Normalize + followup check")

    normalized_q = normalize_query(state["question"])
    reuse = (
        state["memory"].has_context()
        and is_semantic_followup(normalized_q, state["memory"].last_question)
    )

    state["normalized_question"] = normalized_q
    state["reuse_context"] = reuse

    if reuse:
        debug_print(DebugConfig.SHOW_PIPELINE, "Reusing previous retrieval context")
        state["route"] = state["memory"].last_route
        state["retrieved_chunks"] = state["memory"].last_chunks
        state["search_plan"] = None

    return state


def route_query(state: PipelineState) -> PipelineState:
    if state["reuse_context"]:
        return state

    routing = route_and_plan(state["normalized_question"])
    state["route"] = routing["route"]
    state["search_plan"] = routing["search_plan"]

    return state


def retrieve_documents(state: PipelineState) -> PipelineState:
    if state["route"] != "rag" or not state["search_plan"]:
        state["retrieved_chunks"] = []
        return state

    chunks = rag_agent(
        state["search_plan"],
        session_id=state["session_id"]
    )

    # Reranking
    if chunks:
        chunks = sorted(chunks, key=lambda x: x.get("score", 0), reverse=True)

    debug_print(
        DebugConfig.SHOW_RAG,
        f"Retrieved {len(chunks)} chunks"
    )

    state["retrieved_chunks"] = chunks
    return state


def generate_answer(state: PipelineState) -> PipelineState:
    writer_output = writer_agent.generate_answer(
        question=state["normalized_question"],
        retrieved_chunks=state["retrieved_chunks"],
        route=state["route"],
        memory=state["memory"]
    )

    state["writer_output"] = writer_output
    return state


def fallback_retrieval(state: PipelineState) -> PipelineState:
    """
    Hard fallback ONLY if:
    - RAG
    - Not reused context
    - Writer says 'I don't know'
    """
    if (
        state["route"] != "rag"
        or state["reuse_context"]
        or not state["writer_output"]
        or not state["writer_output"].get("answer", "").startswith("I don't know")
    ):
        return state

    debug_print(DebugConfig.SHOW_PIPELINE, "Fallback retrieval triggered")

    routing = route_and_plan(state["normalized_question"])
    chunks = rag_agent(
        routing["search_plan"],
        session_id=state["session_id"]
    )

    state["retrieved_chunks"] = sorted(chunks, key=lambda x: x.get("score", 0), reverse=True)

    state["writer_output"] = writer_agent.generate_answer(
        question=state["normalized_question"],
        retrieved_chunks=state["retrieved_chunks"],
        route=state["route"],
        memory=state["memory"]
    )

    return state


def store_memory(state: PipelineState) -> PipelineState:
    output = state["writer_output"] or {}

    state["memory"].store(
        question=state["normalized_question"],
        route=state["route"],
        chunks=state["retrieved_chunks"],
        answer=output.get("answer", ""),
        citations=output.get("citations", [])
    )

    session_memory.add_turn(state["session_id"], "user", state["normalized_question"])
    session_memory.add_turn(state["session_id"], "assistant", output.get("answer", ""))

    debug_print(DebugConfig.SHOW_PIPELINE, f"[REQ {state['request_id']}] Finished pipeline")

    return state


# ============================================================
# GRAPH DEFINITION
# ============================================================

graph = StateGraph(PipelineState)

graph.add_node("normalize", normalize_and_detect_followup)
graph.add_node("route", route_query)
graph.add_node("retrieve", retrieve_documents)
graph.add_node("write", generate_answer)
graph.add_node("fallback", fallback_retrieval)
graph.add_node("memory", store_memory)

graph.set_entry_point("normalize")

graph.add_edge("normalize", "route")
graph.add_edge("route", "retrieve")
graph.add_edge("retrieve", "write")
graph.add_edge("write", "fallback")
graph.add_edge("fallback", "memory")
graph.add_edge("memory", END)

pipeline = graph.compile()


# ============================================================
# PUBLIC API (USED BY FASTAPI)
# ============================================================

def run_pipeline(
    question: str,
    memory: ConversationMemory,
    session_id: Optional[str] = None
) -> dict:

    request_id = generate_request_id()

    initial_state: PipelineState = {
        "request_id": request_id,
        "session_id": session_id or "default",
        "question": question,
        "normalized_question": "",
        "route": "",
        "search_plan": None,
        "retrieved_chunks": [],
        "writer_output": None,
        "memory": memory,
        "reuse_context": False,
    }

    final_state = pipeline.invoke(initial_state)
    output = final_state["writer_output"] or {}

    return {
        "answer": output.get("answer", ""),
        "citations": output.get("citations", []),
        "confidence": output.get("confidence", 0.0),
        "route": final_state["route"]
    }
