"""API endpoints for CivicPredict Municipal Knowledge Intelligence (RAG)."""
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import DocumentType, User, UserRole, VerificationStatus
from app.ml import classifier_instance
from app.rag.embedder import EmbeddingServiceError
from app.rag.extractor import DocumentExtractionError
from app.rag.service import knowledge_service
from app.schemas.common import ResponseEnvelope
from app.schemas.knowledge import (
    GrievanceExplainRequest,
    GrievanceExplainResponse,
    KnowledgeDocumentDetailRead,
    KnowledgeDocumentRead,
    KnowledgeHealthRead,
    KnowledgeIngestResult,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    PublicCitizenGuidanceRequest,
    PublicCitizenGuidanceResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/knowledge", tags=["Knowledge Intelligence (RAG)"])

_AUTHORIZED_ROLES = {
    UserRole.SYSTEM_ADMIN.value,
    UserRole.MUNICIPAL_ADMIN.value,
    UserRole.DEPARTMENT_OFFICER.value,
    UserRole.WARD_OFFICER.value,
    UserRole.SUPERVISOR.value,
}

_INGEST_ADMIN_ROLES = {
    UserRole.SYSTEM_ADMIN.value,
    UserRole.MUNICIPAL_ADMIN.value,
    UserRole.DEPARTMENT_OFFICER.value,
    UserRole.SUPERVISOR.value,
}


def _require_officer_access(user: User) -> None:
    role = getattr(user.role, "value", user.role)
    if not user.is_superuser and role not in _AUTHORIZED_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access Knowledge Intelligence.")


def _require_ingest_access(user: User) -> None:
    role = getattr(user.role, "value", user.role)
    if not user.is_superuser and role not in _INGEST_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators, supervisors, or department officers can manage knowledge documents.",
        )


@router.get("/health", response_model=ResponseEnvelope[KnowledgeHealthRead])
async def knowledge_health(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Inspect RAG subsystem readiness, index counts, and model configuration."""
    _require_officer_access(current_user)
    health = await knowledge_service.get_health(db)
    return ResponseEnvelope(data=health, message="Knowledge subsystem status retrieved.")


@router.post("/public/citizen-guidance", response_model=ResponseEnvelope[PublicCitizenGuidanceResponse])
async def public_citizen_rag_guidance(body: PublicCitizenGuidanceRequest):
    """Public RAG policy & SLA guidance for Citizen Portal (verified policies only, no grievance records)."""
    combined = f"{body.category} {body.sub_category or ''} {body.description}".strip()
    predicted_cat, _ = classifier_instance.predict(combined)

    dept_map = {
        "Water Pipeline": "Water Supply & Sewerage",
        "Water Quality": "Water Supply & Sewerage",
        "Drainage": "Drainage & Stormwater",
        "Street Lighting": "Street Lighting & Electrical",
        "Solid Waste": "Sanitation & Solid Waste",
        "Road Repair": "Public Works & Roads",
        "Encroachment": "Public Works & Roads",
    }
    suggested_dept = dept_map.get(predicted_cat, "General Municipal")

    try:
        retrieval = knowledge_service.retriever.retrieve_chunks(
            query=f"SLA deadline and procedure for {body.category} {body.sub_category or ''} {body.description}",
            top_k=3,
            verified_only=True,
        )
        gen = knowledge_service.generator.generate(
            question=f"What is the applicable BMC SLA and citizen guidance for: {body.category} ({body.sub_category or 'General'})?",
            retrieval=retrieval,
        )
        return ResponseEnvelope(
            data=PublicCitizenGuidanceResponse(
                suggested_category=predicted_cat,
                suggested_department=suggested_dept,
                guidance_summary=gen.answer,
                citations=[
                    {
                        "document_id": c.document_id,
                        "document_name": c.document_name,
                        "document_type": c.document_type,
                        "department": c.department,
                        "page_number": c.page_number,
                        "section_title": c.section_title,
                        "verification_status": c.verification_status,
                        "similarity_score": c.similarity_score,
                        "excerpt": c.excerpt,
                    }
                    for c in gen.citations
                ],
                insufficient_evidence=gen.insufficient_evidence,
                generation_mode=gen.generation_mode,
            ),
            message="Public citizen RAG guidance retrieved.",
        )
    except EmbeddingServiceError:
        return ResponseEnvelope(
            data=PublicCitizenGuidanceResponse(
                suggested_category=predicted_cat,
                suggested_department=suggested_dept,
                guidance_summary=(
                    f"Auto-routed to {suggested_dept} ({predicted_cat}). "
                    "Policy vector retrieval is currently offline; standard municipal SLA tracking applies."
                ),
                citations=[],
                insufficient_evidence=True,
                generation_mode="ml_routing_fallback",
            ),
            message="Fallback routing guidance returned.",
        )


@router.post("/ingest", response_model=ResponseEnvelope[KnowledgeIngestResult])
async def ingest_knowledge_document(
    file: UploadFile = File(...),
    document_type: str = Form(DocumentType.POLICY.value),
    department: str = Form("General Municipal"),
    source: str = Form("BMC Official Upload"),
    version: str = Form("1.0"),
    verification_status: str = Form(VerificationStatus.UNVERIFIED.value),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload and index a PDF, DOCX, or TXT municipal policy/SOP document."""
    _require_ingest_access(current_user)

    valid_types = {e.value for e in DocumentType}
    if document_type not in valid_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid document_type. Allowed: {', '.join(sorted(valid_types))}",
        )

    valid_verif = {e.value for e in VerificationStatus}
    if verification_status not in valid_verif:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid verification_status. Allowed: {', '.join(sorted(valid_verif))}",
        )

    raw_bytes = await file.read()
    actor = f"{current_user.full_name} ({current_user.designation})"

    try:
        result = await knowledge_service.ingest_document(
            db=db,
            filename=file.filename or "document.txt",
            content=raw_bytes,
            document_type=document_type,
            department=department.strip() or "General Municipal",
            source=source.strip() or "BMC Official Upload",
            version=version.strip() or "1.0",
            verification_status=verification_status,
            uploaded_by=actor,
        )
    except DocumentExtractionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    logger.info("Knowledge document ingested: doc_id=%s user=%s", result.document.document_id, current_user.id)
    return ResponseEnvelope(data=result, message=result.message)


@router.post("/query", response_model=ResponseEnvelope[KnowledgeQueryResponse])
async def query_knowledge_base(
    body: KnowledgeQueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Query indexed municipal policies and receive citation-grounded recommendations."""
    _require_officer_access(current_user)
    try:
        result = await knowledge_service.query_knowledge(db, body, current_user)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    return ResponseEnvelope(data=result, message="Knowledge query completed.")


@router.post("/explain-grievance/{grievance_id}", response_model=ResponseEnvelope[GrievanceExplainResponse])
async def explain_grievance_with_rag(
    grievance_id: int,
    body: Optional[GrievanceExplainRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Combine read-only ML SLA risk prediction with policy-grounded RAG explanation."""
    _require_officer_access(current_user)
    req = body or GrievanceExplainRequest()
    try:
        result = await knowledge_service.explain_grievance(
            db=db,
            grievance_id=grievance_id,
            question=req.question or "Why is this grievance classified at this SLA risk level?",
            include_similar=req.include_similar_grievances,
            current_user=current_user,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grievance not found.")
    return ResponseEnvelope(data=result, message="Grievance policy intelligence generated.")


@router.get("/documents", response_model=ResponseEnvelope[List[KnowledgeDocumentRead]])
async def list_knowledge_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all registered municipal knowledge documents and their ingestion/verification status."""
    _require_officer_access(current_user)
    docs = await knowledge_service.list_documents(db)
    return ResponseEnvelope(data=docs, message="Knowledge documents retrieved.")


@router.get("/documents/{document_id}", response_model=ResponseEnvelope[KnowledgeDocumentDetailRead])
async def get_knowledge_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve metadata and indexed chunks for a specific knowledge document."""
    _require_officer_access(current_user)
    doc = await knowledge_service.get_document(db, document_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found.")
    return ResponseEnvelope(data=doc, message="Knowledge document retrieved.")


@router.delete("/documents/{document_id}", response_model=ResponseEnvelope[dict])
async def delete_knowledge_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a knowledge document and rebuild the vector index."""
    _require_ingest_access(current_user)
    actor = f"{current_user.full_name} ({current_user.designation})"
    deleted = await knowledge_service.delete_document(db, document_id, actor=actor)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found.")
    return ResponseEnvelope(data={"document_id": document_id, "deleted": True}, message="Knowledge document removed.")
