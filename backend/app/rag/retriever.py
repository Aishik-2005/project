"""Semantic knowledge retrieval with relevance gating and authorized grievance lookup."""
from dataclasses import dataclass
import time
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models import Grievance, OfficialStatus, User, UserRole
from app.ml import duplicate_detector_instance
from app.rag.embedder import EmbeddingEngine, embedding_engine
from app.rag.vector_store import FaissVectorStore, VectorSearchHit, vector_store


@dataclass(frozen=True)
class SimilarGrievanceMatch:
    """Authorized non-simulated historical/existing grievance match."""

    grievance_id: int
    complaint_number: str
    title: str
    category: str
    department_name: str
    official_status: str
    similarity_score: float
    resolution_summary: Optional[str]


@dataclass(frozen=True)
class RetrievalResult:
    """Structured output of semantic retrieval + optional similar grievance lookup."""

    chunks: List[VectorSearchHit]
    similar_grievances: List[SimilarGrievanceMatch]
    retrieval_latency_ms: float
    has_sufficient_evidence: bool
    highest_score: float


class KnowledgeRetriever:
    """Retrieves relevant policy chunks above a relevance threshold and authorized similar grievances."""

    def __init__(
        self,
        embedder: Optional[EmbeddingEngine] = None,
        store: Optional[FaissVectorStore] = None,
    ):
        self.embedder = embedder or embedding_engine
        self.store = store or vector_store

    def retrieve_chunks(
        self,
        query: str,
        top_k: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
        department: Optional[str] = None,
        document_type: Optional[str] = None,
        verified_only: bool = False,
    ) -> RetrievalResult:
        """Retrieve relevant document chunks filtered by score threshold and metadata."""
        t0 = time.perf_counter()
        k = top_k or settings.RAG_TOP_K
        threshold = relevance_threshold if relevance_threshold is not None else settings.RAG_RELEVANCE_THRESHOLD

        if self.store.total_vectors == 0:
            return RetrievalResult(
                chunks=[],
                similar_grievances=[],
                retrieval_latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                has_sufficient_evidence=False,
                highest_score=0.0,
            )

        query_vec = self.embedder.embed_query(query)
        raw_hits = self.store.search(
            query_vec,
            top_k=k,
            department=department,
            document_type=document_type,
            verified_only=verified_only,
        )

        # If strict department filter returned nothing, fall back to unfiltered search so general BMC policies still surface
        if not raw_hits and department:
            raw_hits = self.store.search(
                query_vec,
                top_k=k,
                department=None,
                document_type=document_type,
                verified_only=verified_only,
            )

        highest = max((h.score for h in raw_hits), default=0.0)
        filtered_hits = [h for h in raw_hits if h.score >= threshold]
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)

        return RetrievalResult(
            chunks=filtered_hits,
            similar_grievances=[],
            retrieval_latency_ms=latency_ms,
            has_sufficient_evidence=len(filtered_hits) > 0,
            highest_score=round(highest, 4),
        )

    async def retrieve_similar_grievances(
        self,
        db: AsyncSession,
        query_text: str,
        current_user: User,
        exclude_grievance_id: Optional[int] = None,
        limit: int = 3,
        min_similarity: float = 0.25,
    ) -> List[SimilarGrievanceMatch]:
        """Retrieve semantically similar non-simulated grievances scoped by user RBAC."""
        stmt = (
            select(Grievance)
            .options(selectinload(Grievance.department))
            .where(Grievance.is_simulated == False)  # noqa: E712
        )
        if exclude_grievance_id is not None:
            stmt = stmt.where(Grievance.id != exclude_grievance_id)

        role = getattr(current_user.role, "value", current_user.role)
        if role == UserRole.WARD_OFFICER.value and current_user.ward_id is not None:
            stmt = stmt.where(Grievance.ward_id == current_user.ward_id)
        elif role == UserRole.DEPARTMENT_OFFICER.value and current_user.department_id is not None:
            stmt = stmt.where(Grievance.department_id == current_user.department_id)

        res = await db.execute(stmt.limit(200))
        candidates = res.scalars().all()
        if not candidates:
            return []

        scored: List[SimilarGrievanceMatch] = []
        for g in candidates:
            candidate_text = f"{g.category} {g.title} {g.description}"
            sim = float(duplicate_detector_instance.calculate_text_similarity(query_text, candidate_text))
            if sim < min_similarity:
                continue
            resolution_summary = None
            if g.official_status == OfficialStatus.RESOLVED:
                resolution_summary = g.citizen_feedback_note or g.recommended_action or "Resolved by department."
            scored.append(
                SimilarGrievanceMatch(
                    grievance_id=g.id,
                    complaint_number=g.complaint_number,
                    title=g.title,
                    category=g.category,
                    department_name=g.department.name if g.department else "Assigned Department",
                    official_status=g.official_status.value,
                    similarity_score=round(sim, 3),
                    resolution_summary=resolution_summary,
                )
            )

        scored.sort(key=lambda item: item.similarity_score, reverse=True)
        return scored[:limit]


knowledge_retriever = KnowledgeRetriever()
