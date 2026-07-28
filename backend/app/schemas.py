from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str

class ChatQuery(BaseModel):
    query: str
    history: List[ChatMessage] = []

class Citation(BaseModel):
    source: str
    page: Optional[int] = None
    chunk_index: int
    text: str

class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation] = []

class FileInfo(BaseModel):
    filename: str
    size_bytes: int
    chunk_count: int
    uploaded_at: str

class UploadResponse(BaseModel):
    filename: str
    chunk_count: int
    message: str
