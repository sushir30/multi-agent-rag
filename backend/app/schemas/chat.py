# schemas/chat.py

from pydantic import BaseModel
from typing import List, Optional


class ChatRequest(BaseModel):
    question: str
    session_id: Optional[str] = "default"


class Citation(BaseModel):
    source: str
    page: int


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]
    confidence: float
    route: str
