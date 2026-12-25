from pydantic import BaseModel, Field
from typing import List, Optional


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    conversation_id: str = ""


class SourceReference(BaseModel):
    document: str
    section: str
    page: int


class ChatResponse(BaseModel):
    answer: str
    conversation_id: str
    sources: List[SourceReference]
    grounded: bool


class IngestResponse(BaseModel):
    message: str
    documents_processed: int
    total_chunks: int
    errors: List[str]


class DocumentInfo(BaseModel):
    document_name: str
    category: str
    total_chunks: int
    indexed: bool


class DocumentStatusResponse(BaseModel):
    total_documents: int
    total_chunks: int
    documents: List[DocumentInfo]
    vector_store_ready: bool


class HealthResponse(BaseModel):
    status: str
    version: str
    llm_configured: bool
    vector_store_ready: bool
