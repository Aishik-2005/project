"""Orchestration service for CivicPredict RAG Knowledge Intelligence."""
from collections import OrderedDict
from datetime import datetime, timezone
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional
import uuid
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models import (
    AuditLog,
    DocumentType,
    Grievance,
    IngestionStatus,
    KnowledgeChunk,
    KnowledgeDocument,
    User,
    UserRole,
    VerificationStatus,
)
from app.rag.chunker import chunk_extracted_pages
from app.rag.embedder import EmbeddingEngine, embedding_engine
from app.rag.extractor import DocumentExtractionError, compute_file_hash, extract_document
from app.rag.generator import RagGenerator, rag_generator
from app.rag.retriever import KnowledgeRetriever, knowledge_retriever
from app.rag.vector_store import FaissVectorStore, vector_store
from app.schemas.knowledge import (
    CitationRead,
    GrievanceExplainResponse,
    GrievanceMlSummaryRead,
    KnowledgeChunkRead,
    KnowledgeDocumentDetailRead,
    KnowledgeDocumentRead,
    KnowledgeHealthRead,
    KnowledgeIngestResult,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    SimilarGrievanceRead,
)

logger = logging.getLogger(__name__)

_PROMPT_INJECTION_PATTERNS = re.compile(
    r"(ignore (all |previous |above )?instructions|system prompt|override escalation|modify sla|bypass security)",
    re.IGNORECASE,
)


def _sanitize_text_input(text: str) -> str:
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", (text or "").strip())


def _to_doc_read(doc: KnowledgeDocument) -> KnowledgeDocumentRead:
    return KnowledgeDocumentRead(
        document_id=doc.document_id,
        document_name=doc.document_name,
        document_type=doc.document_type,
        department=doc.department,
        source=doc.source,
        version=doc.version,
        file_hash=doc.file_hash,
        file_size_bytes=doc.file_size_bytes,
        page_count=doc.page_count,
        chunk_count=doc.chunk_count,
        ingestion_status=doc.ingestion_status,
        verification_status=doc.verification_status,
        error_message=doc.error_message,
        uploaded_by=doc.uploaded_by,
        ingestion_timestamp=doc.ingestion_timestamp,
    )


class KnowledgeService:
    """High-level coordinator for document ingestion, retrieval, and grounded explanation."""

    def __init__(
        self,
        embedder: Optional[EmbeddingEngine] = None,
        store: Optional[FaissVectorStore] = None,
        retriever: Optional[KnowledgeRetriever] = None,
        generator: Optional[RagGenerator] = None,
    ):
        self.embedder = embedder or embedding_engine
        self.store = store or vector_store
        self.retriever = retriever or knowledge_retriever
        self.generator = generator or rag_generator
        self._query_cache: OrderedDict[str, Any] = OrderedDict()
        self._max_cache_items = 64

    def _invalidate_cache(self) -> None:
        self._query_cache.clear()

    async def ingest_document(
        self,
        db: AsyncSession,
        filename: str,
        content: bytes,
        document_type: str = DocumentType.POLICY.value,
        department: str = "General Municipal",
        source: str = "BMC Official Upload",
        version: str = "1.0",
        verification_status: str = VerificationStatus.UNVERIFIED.value,
        uploaded_by: Optional[str] = None,
    ) -> KnowledgeIngestResult:
        """Extract, chunk, embed, and persist a municipal knowledge document."""
        max_bytes = settings.RAG_MAX_FILE_SIZE_MB * 1024 * 1024
        if len(content) > max_bytes:
            raise DocumentExtractionError(
                f"File exceeds maximum allowed size of {settings.RAG_MAX_FILE_SIZE_MB} MB."
            )

        file_hash = compute_file_hash(content)
        existing_res = await db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.file_hash == file_hash,
                KnowledgeDocument.ingestion_status == IngestionStatus.INDEXED.value,
            )
        )
        existing = existing_res.scalars().first()
        if existing:
            return KnowledgeIngestResult(
                document=_to_doc_read(existing),
                duplicate_detected=True,
                message=f"Document '{existing.document_name}' is already indexed with identical content.",
            )

        doc_id = f"DOC-{uuid.uuid4().hex[:10].upper()}"
        now = datetime.now(timezone.utc)

        try:
            extracted = extract_document(filename=filename, content=content)
        except DocumentExtractionError as exc:
            failed_doc = KnowledgeDocument(
                document_id=doc_id,
                document_name=os.path.basename(filename or "unknown"),
                document_type=document_type,
                department=department,
                source=source,
                version=version,
                file_hash=file_hash,
                file_size_bytes=len(content),
                page_count=0,
                chunk_count=0,
                ingestion_status=IngestionStatus.FAILED.value,
                verification_status=verification_status,
                error_message=str(exc),
                uploaded_by=uploaded_by,
                ingestion_timestamp=now,
            )
            db.add(failed_doc)
            await db.commit()
            raise

        doc_meta = {
            "document_id": doc_id,
            "document_name": extracted.filename,
            "document_type": document_type,
            "department": department,
            "source": source,
            "version": version,
            "verification_status": verification_status,
            "ingestion_timestamp": now.isoformat(),
        }
        chunks = chunk_extracted_pages(extracted.pages, document_meta=doc_meta)
        chunk_texts = [c.content for c in chunks]
        embeddings = self.embedder.embed_texts(chunk_texts)

        records_for_faiss: List[Dict[str, Any]] = []
        chunk_rows: List[KnowledgeChunk] = []
        doc_row = KnowledgeDocument(
            document_id=doc_id,
            document_name=extracted.filename,
            document_type=document_type,
            department=department,
            source=source,
            version=version,
            file_hash=extracted.file_hash,
            file_size_bytes=len(content),
            page_count=extracted.page_count,
            chunk_count=len(chunks),
            ingestion_status=IngestionStatus.INDEXED.value,
            verification_status=verification_status,
            uploaded_by=uploaded_by,
            ingestion_timestamp=now,
        )
        db.add(doc_row)
        await db.flush()

        for c in chunks:
            chunk_id = f"{doc_id}-C{c.chunk_index:04d}"
            records_for_faiss.append(
                {
                    "chunk_id": chunk_id,
                    "document_id": doc_id,
                    "content": c.content,
                    "metadata": c.metadata,
                }
            )
            chunk_rows.append(
                KnowledgeChunk(
                    chunk_id=chunk_id,
                    document_pk=doc_row.id,
                    document_id=doc_id,
                    chunk_index=c.chunk_index,
                    page_number=c.page_number,
                    section_title=c.section_title,
                    content=c.content,
                    token_count=c.token_count,
                    metadata_json=json.dumps(c.metadata, ensure_ascii=False),
                )
            )

        faiss_ids = self.store.add_chunks(embeddings, records_for_faiss)
        for row, fid in zip(chunk_rows, faiss_ids):
            row.faiss_id = fid
            db.add(row)

        db.add(
            AuditLog(
                log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
                actor=uploaded_by or "System",
                actor_type="Officer",
                action="KNOWLEDGE_DOCUMENT_INGESTED",
                target_id=doc_id,
                detail=f"Ingested '{extracted.filename}' ({len(chunks)} chunks, {department}, {verification_status}).",
                timestamp=now,
            )
        )
        await db.commit()
        self._invalidate_cache()

        return KnowledgeIngestResult(
            document=_to_doc_read(doc_row),
            duplicate_detected=False,
            message=f"Successfully indexed '{extracted.filename}' into {len(chunks)} chunks.",
        )

    async def list_documents(self, db: AsyncSession) -> List[KnowledgeDocumentRead]:
        res = await db.execute(
            select(KnowledgeDocument).order_by(KnowledgeDocument.ingestion_timestamp.desc())
        )
        return [_to_doc_read(doc) for doc in res.scalars().all()]

    async def get_document(self, db: AsyncSession, document_id: str) -> Optional[KnowledgeDocumentDetailRead]:
        res = await db.execute(
            select(KnowledgeDocument)
            .options(selectinload(KnowledgeDocument.chunks))
            .where(KnowledgeDocument.document_id == document_id)
        )
        doc = res.scalars().first()
        if not doc:
            return None
        base = _to_doc_read(doc)
        chunks = [
            KnowledgeChunkRead(
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                chunk_index=c.chunk_index,
                page_number=c.page_number,
                section_title=c.section_title,
                content=c.content,
                token_count=c.token_count,
            )
            for c in sorted(doc.chunks, key=lambda x: x.chunk_index)
        ]
        return KnowledgeDocumentDetailRead(**base.model_dump(), chunks=chunks)

    async def delete_document(self, db: AsyncSession, document_id: str, actor: str) -> bool:
        res = await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.document_id == document_id))
        doc = res.scalars().first()
        if not doc:
            return False

        self.store.delete_document(document_id, reembed_fn=self.embedder.embed_texts)
        await db.execute(delete(KnowledgeDocument).where(KnowledgeDocument.document_id == document_id))
        db.add(
            AuditLog(
                log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
                actor=actor,
                actor_type="Officer",
                action="KNOWLEDGE_DOCUMENT_DELETED",
                target_id=document_id,
                detail=f"Removed knowledge document '{doc.document_name}' from vector store and registry.",
                timestamp=datetime.now(timezone.utc),
            )
        )
        await db.commit()
        self._invalidate_cache()
        return True

    async def _get_authorized_grievance_context(
        self, db: AsyncSession, grievance_id: int, current_user: User
    ) -> Optional[Dict[str, Any]]:
        stmt = (
            select(Grievance)
            .options(selectinload(Grievance.department))
            .where(Grievance.id == grievance_id)
        )
        res = await db.execute(stmt)
        g = res.scalars().first()
        if not g:
            return None

        role = getattr(current_user.role, "value", current_user.role)
        if role == UserRole.WARD_OFFICER.value and current_user.ward_id is not None and g.ward_id != current_user.ward_id:
            raise PermissionError("Ward Officer is not authorized to access grievances outside their assigned ward.")
        if (
            role == UserRole.DEPARTMENT_OFFICER.value
            and current_user.department_id is not None
            and g.department_id != current_user.department_id
        ):
            raise PermissionError("Department Officer is not authorized to access grievances outside their department.")

        return {
            "id": g.id,
            "complaint_number": g.complaint_number,
            "title": g.title,
            "description": g.description,
            "category": g.category,
            "department_name": g.department.name if g.department else "Assigned Department",
            "official_status": g.official_status.value,
            "priority": g.priority.value,
            "risk_tier": g.risk_tier.value,
            "breach_probability": g.breach_probability,
            "dps_score": g.dynamic_priority_score,
            "recommended_action": g.recommended_action,
            "explanation_text": f"ML confidence {g.confidence_pct}% across {g.sla_window_hours}h statutory SLA window.",
            "top_factors": f"Category={g.category}, Priority={g.priority.value}, Status={g.official_status.value}",
        }

    async def query_knowledge(
        self, db: AsyncSession, req: KnowledgeQueryRequest, current_user: User
    ) -> KnowledgeQueryResponse:
        question = _sanitize_text_input(req.question)
        grievance_ctx = None
        if req.grievance_id is not None:
            grievance_ctx = await self._get_authorized_grievance_context(db, req.grievance_id, current_user)

        cache_key = json.dumps(
            {
                "q": question.lower(),
                "dept": req.department,
                "dtype": req.document_type,
                "ver": req.verified_only,
                "k": req.top_k,
                "gid": req.grievance_id,
                "sim": req.include_similar_grievances,
            },
            sort_keys=True,
        )
        if not req.conversation_history and cache_key in self._query_cache:
            cached = self._query_cache[cache_key]
            self._query_cache.move_to_end(cache_key)
            return cached

        retrieval = self.retriever.retrieve_chunks(
            query=question,
            top_k=req.top_k,
            department=req.department or (grievance_ctx["department_name"] if grievance_ctx else None),
            document_type=req.document_type,
            verified_only=req.verified_only,
        )

        similar_matches = []
        if req.include_similar_grievances:
            sim_query = f"{grievance_ctx['category']} {grievance_ctx['title']} {question}" if grievance_ctx else question
            similar_matches = await self.retriever.retrieve_similar_grievances(
                db,
                query_text=sim_query,
                current_user=current_user,
                exclude_grievance_id=req.grievance_id,
            )

        # Attach similar_grievances onto retrieval view for generation
        from dataclasses import replace

        enriched_retrieval = replace(retrieval, similar_grievances=similar_matches)
        history_dicts = [{"role": t.role, "content": _sanitize_text_input(t.content)} for t in req.conversation_history]

        gen = self.generator.generate(
            question=question,
            retrieval=enriched_retrieval,
            grievance_context=grievance_ctx,
            conversation_history=history_dicts,
        )

        warning = gen.warning
        if _PROMPT_INJECTION_PATTERNS.search(question):
            warning = (warning + " | " if warning else "") + "Potential instruction-override phrase detected in query and neutralized."

        response = KnowledgeQueryResponse(
            question=question,
            answer=gen.answer,
            citations=[CitationRead(**c.__dict__) for c in gen.citations],
            similar_grievances=[SimilarGrievanceRead(**s.__dict__) for s in similar_matches],
            generation_mode=gen.generation_mode,
            insufficient_evidence=gen.insufficient_evidence,
            conflicting_documents_noted=gen.conflicting_documents_noted,
            highest_similarity=retrieval.highest_score,
            retrieval_latency_ms=retrieval.retrieval_latency_ms,
            generation_latency_ms=gen.generation_latency_ms,
            warning=warning,
        )

        if not req.conversation_history:
            self._query_cache[cache_key] = response
            if len(self._query_cache) > self._max_cache_items:
                self._query_cache.popitem(last=False)

        return response

    async def explain_grievance(
        self, db: AsyncSession, grievance_id: int, question: str, include_similar: bool, current_user: User
    ) -> Optional[GrievanceExplainResponse]:
        grievance_ctx = await self._get_authorized_grievance_context(db, grievance_id, current_user)
        if not grievance_ctx:
            return None

        composite_question = (
            f"{question} (Category: {grievance_ctx['category']}, Department: {grievance_ctx['department_name']}, "
            f"Summary: {grievance_ctx['title']})"
        )
        rag_res = await self.query_knowledge(
            db=db,
            req=KnowledgeQueryRequest(
                question=composite_question,
                department=grievance_ctx["department_name"],
                grievance_id=grievance_id,
                include_similar_grievances=include_similar,
                top_k=settings.RAG_TOP_K,
            ),
            current_user=current_user,
        )
        return GrievanceExplainResponse(
            grievance_id=grievance_id,
            ml_summary=GrievanceMlSummaryRead(
                complaint_number=grievance_ctx["complaint_number"],
                category=grievance_ctx["category"],
                department_name=grievance_ctx["department_name"],
                risk_tier=grievance_ctx["risk_tier"],
                breach_probability=grievance_ctx["breach_probability"],
                dps_score=grievance_ctx["dps_score"],
                recommended_action=grievance_ctx["recommended_action"],
                explanation_text=grievance_ctx["explanation_text"],
            ),
            rag_response=rag_res,
        )

    async def get_health(self, db: AsyncSession) -> KnowledgeHealthRead:
        doc_count = (
            await db.execute(
                select(func.count(KnowledgeDocument.id)).where(
                    KnowledgeDocument.ingestion_status == IngestionStatus.INDEXED.value
                )
            )
        ).scalar() or 0
        chunk_count = (await db.execute(select(func.count(KnowledgeChunk.id)))).scalar() or 0
        api_key = (settings.GEMINI_API_KEY or "").strip()
        return KnowledgeHealthRead(
            status="healthy",
            embedding_model=self.embedder.model_name,
            embedding_loaded=self.embedder.is_loaded,
            gemini_configured=bool(api_key and not api_key.startswith("replace_with")),
            gemini_model=settings.GEMINI_MODEL,
            indexed_documents=int(doc_count),
            indexed_chunks=int(chunk_count),
            faiss_vectors=self.store.total_vectors,
            relevance_threshold=settings.RAG_RELEVANCE_THRESHOLD,
        )


knowledge_service = KnowledgeService()
