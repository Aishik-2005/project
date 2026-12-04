"""Pydantic schemas for RAG Knowledge Intelligence endpoints."""
from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class KnowledgeDocumentRead(BaseModel):
    document_id: str
    document_name: str
    document_type: str
    department: str
    source: str
    version: str
    file_hash: str
    file_size_bytes: int
    page_count: int
    chunk_count: int
    ingestion_status: str
    verification_status: str
    error_message: Optional[str] = None
    uploaded_by: Optional[str] = None
    ingestion_timestamp: datetime


class KnowledgeChunkRead(BaseModel):
    chunk_id: str
    document_id: str
    chunk_index: int
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    content: str
    token_count: int


class KnowledgeDocumentDetailRead(KnowledgeDocumentRead):
    chunks: List[KnowledgeChunkRead] = Field(default_factory=list)


class KnowledgeIngestResult(BaseModel):
    document: KnowledgeDocumentRead
    duplicate_detected: bool = False
    message: str


class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class KnowledgeQueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1500)
    department: Optional[str] = Field(None, max_length=120)
    document_type: Optional[str] = Field(None, max_length=64)
    verified_only: bool = False
    top_k: int = Field(5, ge=1, le=15)
    grievance_id: Optional[int] = Field(None, gt=0)
    include_similar_grievances: bool = True
    conversation_history: List[ConversationTurn] = Field(default_factory=list, max_length=10)


class CitationRead(BaseModel):
    document_id: str
    document_name: str
    document_type: str
    department: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    verification_status: str
    similarity_score: float
    excerpt: str


class SimilarGrievanceRead(BaseModel):
    grievance_id: int
    complaint_number: str
    title: str
    category: str
    department_name: str
    official_status: str
    similarity_score: float
    resolution_summary: Optional[str] = None


class KnowledgeQueryResponse(BaseModel):
    question: str
    answer: str
    citations: List[CitationRead] = Field(default_factory=list)
    similar_grievances: List[SimilarGrievanceRead] = Field(default_factory=list)
    generation_mode: str
    insufficient_evidence: bool
    conflicting_documents_noted: bool
    highest_similarity: float
    retrieval_latency_ms: float
    generation_latency_ms: float
    warning: Optional[str] = None


class GrievanceExplainRequest(BaseModel):
    question: Optional[str] = Field(
        default="Why is this grievance classified at this SLA risk level, and what policy-backed actions are recommended?",
        min_length=3,
        max_length=1000,
    )
    include_similar_grievances: bool = True


class GrievanceMlSummaryRead(BaseModel):
    complaint_number: str
    category: str
    department_name: str
    risk_tier: str
    breach_probability: float
    dps_score: float
    recommended_action: Optional[str] = None
    explanation_text: Optional[str] = None


class GrievanceExplainResponse(BaseModel):
    grievance_id: int
    ml_summary: GrievanceMlSummaryRead
    rag_response: KnowledgeQueryResponse


class KnowledgeHealthRead(BaseModel):
    status: str
    embedding_model: str
    embedding_loaded: bool
    gemini_configured: bool
    gemini_model: str
    indexed_documents: int
    indexed_chunks: int
    faiss_vectors: int
    relevance_threshold: float


class PublicCitizenGuidanceRequest(BaseModel):
    category: str = Field(..., min_length=2, max_length=150)
    sub_category: Optional[str] = Field(None, max_length=150)
    description: str = Field(..., min_length=3, max_length=1000)


class PublicCitizenGuidanceResponse(BaseModel):
    suggested_category: str
    suggested_department: str
    guidance_summary: str
    citations: List[CitationRead] = Field(default_factory=list)
    insufficient_evidence: bool = False
    generation_mode: str
