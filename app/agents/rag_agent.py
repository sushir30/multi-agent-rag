"""
RAG Agent
---------
This agent retrieves relevant chunks from Pinecone
based on the research plan.
"""

import os
from dotenv import load_dotenv
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer

# Load environment variables
load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = "pdf-index"

# Initialize Pinecone (lazy-loaded)
_pc = None
_index = None
_model = None


def _get_pinecone():
    """Lazy-load Pinecone client."""
    global _pc, _index
    if _pc is None:
        _pc = Pinecone(api_key=PINECONE_API_KEY)
        _index = _pc.Index(INDEX_NAME)
    return _index


def _get_model():
    """Lazy-load embedding model."""
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model

def rag_agent(plan: dict, session_id: str) -> list:

    """
    Takes a research plan and returns retrieved chunks.
    """

    query = plan["search_query"]
    top_k = plan.get("top_k", 3)

    # Lazy-load model and index
    model = _get_model()
    index = _get_pinecone()

    # Create query embedding
    query_embedding = model.encode(query).tolist()

    # Query Pinecone (v8+ uses 'vector' for single query, not 'queries')
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        filter={
          "session_id": session_id
        }
    )

    matches = results["matches"]

    retrieved_chunks = []
    for match in matches:
        chunk_data = {
            "id": match["id"],
            "score": match["score"]
        }
        # Include metadata if available (text content)
        metadata = match.get("metadata", {}) or {}

        chunk_data["metadata"] = {
            "text": metadata.get("text") or metadata.get("content") or "",
            "source": metadata.get("source", "unknown"),
            "page": metadata.get("page", -1)
        }
        retrieved_chunks.append(chunk_data)

    return retrieved_chunks


# --- Test ---
if __name__ == "__main__":
    test_plan = {
        "search_query": "What is this document about?",
        "top_k": 3
    }

    chunks = rag_agent(test_plan)
    print("Retrieved chunks:")
    for c in chunks:
        print(c)
