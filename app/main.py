# app/main.py

import os
import asyncio
import datetime
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from app.langgraph_orchestrator import run_pipeline
from app.memory.conversation_memory import ConversationMemory
from app.schemas.chat import ChatRequest, ChatResponse
from app.pdf_rag import embed_and_store

# -------------------------
# Config
# -------------------------

RATE_LIMIT_PER_MIN = 10
DAILY_QUERY_LIMIT = 100

# -------------------------
# Redis client or fallback
# -------------------------

REDIS_HOST = os.getenv("REDIS_HOST")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379)) if os.getenv("REDIS_PORT") else None

if REDIS_HOST and REDIS_PORT:
    import redis
    redis_client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )
    print("Using Redis for rate limiting")
else:
    print("Redis not found, using in-memory cache")

    class InMemoryRedis:
        def __init__(self):
            self.store = {}

        def incr(self, key):
            self.store[key] = self.store.get(key, 0) + 1
            return self.store[key]

        def expire(self, key, seconds):
            pass

    redis_client = InMemoryRedis()

# -------------------------
# App setup
# -------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="Multi-Agent RAG API")

# -------------------------
# CORS (Vercel safe)
# -------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten later if you want
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# Session memory
# -------------------------

sessions = {}

def get_session(session_id: str) -> ConversationMemory:
    if session_id not in sessions:
        sessions[session_id] = ConversationMemory()
    return sessions[session_id]

# -------------------------
# Rate limiting
# -------------------------

def enforce_rate_limit(session_id: str):
    today = datetime.date.today().isoformat()

    rate_key = f"rate:{session_id}"
    quota_key = f"quota:{session_id}:{today}"

    rate_count = redis_client.incr(rate_key)
    if rate_count == 1:
        redis_client.expire(rate_key, 60)

    if rate_count > RATE_LIMIT_PER_MIN:
        raise HTTPException(429, "Rate limit exceeded")

    quota_count = redis_client.incr(quota_key)
    if quota_count == 1:
        redis_client.expire(quota_key, 86400)

    if quota_count > DAILY_QUERY_LIMIT:
        raise HTTPException(403, "Daily quota exceeded")

# -------------------------
# Chat endpoint
# -------------------------

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    enforce_rate_limit(req.session_id)

    memory = get_session(req.session_id)

    result = run_pipeline(
        question=req.question,
        memory=memory,
        session_id=req.session_id,
    )

    return {
        "answer": result.get("answer", ""),
        "citations": result.get("citations", []),
        "confidence": result.get("confidence", 0.0),
        "route": result.get("route", "unknown"),
    }

# -------------------------
# Upload PDF
# -------------------------

@app.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    session_id: str = Form(...)
):
    session_dir = os.path.join(UPLOAD_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)

    file_path = os.path.join(session_dir, file.filename)

    with open(file_path, "wb") as f:
        f.write(await file.read())

    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, embed_and_store, file_path, session_id)

    return {
        "status": "uploaded",
        "filename": file.filename,
        "session_id": session_id,
        "pdf_url": f"/pdf/{session_id}/{file.filename}",
    }

# -------------------------
# Serve PDFs
# -------------------------

@app.get("/pdf/{session_id}/{filename}")
async def get_pdf(session_id: str, filename: str):
    path = os.path.join(UPLOAD_DIR, session_id, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "PDF not found")
    return FileResponse(path, media_type="application/pdf")
