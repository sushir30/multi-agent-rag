# app/main.py

import os
import asyncio
import datetime
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import redis

from app.langgraph_orchestrator import run_pipeline
from app.memory.conversation_memory import ConversationMemory
from app.schemas.chat import ChatRequest, ChatResponse
from app.pdf_rag import embed_and_store
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


# -------------------------
# Config
# -------------------------

RATE_LIMIT_PER_MIN = 10          # max requests per minute
DAILY_QUERY_LIMIT = 100          # max queries per day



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
        socket_timeout=5
    )
    print("Using Redis for rate limiting")
else:
    # fallback in-memory cache
    print("Redis not found, using in-memory cache for rate limiting")
    class InMemoryRedis:
        def __init__(self):
            self.store = {}
        def incr(self, key):
            self.store[key] = self.store.get(key, 0) + 1
            return self.store[key]
        def expire(self, key, seconds):
            # do nothing, memory cache is temporary
            pass
    redis_client = InMemoryRedis()



# -------------------------
# App & Upload folder setup
# -------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "..", "uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="Multi-Agent RAG")

# -------------------------
# CORS
# -------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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
# Rate limiting helpers
# -------------------------

def enforce_rate_limit(session_id: str):
    """
    Enforces:
    - X requests per minute
    - Y requests per day
    """
    today = datetime.date.today().isoformat()

    rate_key = f"rate:{session_id}"
    quota_key = f"quota:{session_id}:{today}"

    # -------- Rate limit (per minute) --------
    rate_count = redis_client.incr(rate_key)
    if rate_count == 1:
        redis_client.expire(rate_key, 60)

    if rate_count > RATE_LIMIT_PER_MIN:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please slow down."
        )

    # -------- Daily quota --------
    quota_count = redis_client.incr(quota_key)
    if quota_count == 1:
        redis_client.expire(quota_key, 60 * 60 * 24)

    if quota_count > DAILY_QUERY_LIMIT:
        raise HTTPException(
            status_code=403,
            detail="Daily query limit reached."
        )

# -------------------------
# Chat (non-streaming)
# -------------------------

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, request: Request):
    try:
        # 🔐 Enforce limits
        enforce_rate_limit(req.session_id)

        memory = get_session(req.session_id)

        response = run_pipeline(
            question=req.question,
            memory=memory,
            session_id=req.session_id
        )

        return JSONResponse({
            "answer": response.get("answer", ""),
            "citations": response.get("citations", []),
            "confidence": response.get("confidence", 0.0),
            "route": response.get("route", "unknown")
        })

    except HTTPException:
        raise

    except Exception:
        import traceback
        traceback.print_exc()

        return JSONResponse(
            status_code=200,
            content={
                "answer": "I encountered an internal error while answering.",
                "citations": [],
                "confidence": 0.0,
                "route": "error"
            }
        )



# -------------------------
# PDF Upload
# -------------------------

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...), session_id: str = Form(...)):
    try:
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
            "pdf_url": f"/uploads/{session_id}/{file.filename}"
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": str(e)})

# -------------------------
# Serve PDFs
# -------------------------

@app.get("/pdf/{session_id}/{filename}")
async def get_pdf(session_id: str, filename: str):
    file_path = os.path.join(UPLOAD_DIR, session_id, filename)
    if not os.path.exists(file_path):
        return JSONResponse(status_code=404, content={"error": "PDF not found"})
    return FileResponse(file_path, media_type="application/pdf", filename=filename)

    
frontend_path = os.path.abspath("../frontend_build")
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
