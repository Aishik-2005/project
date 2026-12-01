"""Duplicate Service: Incident deduplication and human-in-the-loop decision handling."""
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    AuditLog,
    DuplicateLink,
    DuplicateStatus,
    Grievance,
    GrievanceTimeline,
)
from app.schemas.duplicate_analytics import DuplicateCandidateRead


class DuplicateService:
    @staticmethod
    async def list_candidates(db: AsyncSession) -> List[DuplicateCandidateRead]:
        query = (
            select(DuplicateLink)
            .options(
                selectinload(DuplicateLink.master_grievance).selectinload(Grievance.ward),
                selectinload(DuplicateLink.duplicate_grievance).selectinload(Grievance.ward),
            )
            .where(DuplicateLink.status == DuplicateStatus.PENDING)
            .order_by(desc(DuplicateLink.similarity_score))
        )
        res = await db.execute(query)
        links = res.scalars().all()

        results = []
        for l in links:
            master_num = l.master_grievance.complaint_number if l.master_grievance else f"ID-{l.master_grievance_id}"
            dup_num = l.duplicate_grievance.complaint_number if l.duplicate_grievance else f"ID-{l.duplicate_grievance_id}"
            ward_name = l.master_grievance.ward.name if l.master_grievance and l.master_grievance.ward else "Bhubaneswar"
            submitted = l.duplicate_grievance.submitted_at if l.duplicate_grievance else l.created_at

            results.append(
                DuplicateCandidateRead(
                    id=l.id,
                    link_code=l.link_code,
                    master_grievance_id=l.master_grievance_id,
                    master_complaint_number=master_num,
                    duplicate_grievance_id=l.duplicate_grievance_id,
                    duplicate_complaint_number=dup_num,
                    similarity_pct=round(l.similarity_score * 100.0, 1),
                    distance_meters=round(l.distance_meters, 1),
                    summary=l.summary,
                    ward_name=ward_name,
                    submitted_at=submitted,
                    status=l.status,
                )
            )
        return results

    @staticmethod
    async def decide_link(
        db: AsyncSession,
        link_id: int,
        decision: DuplicateStatus,
        user_id: int,
        user_name: str,
        note: Optional[str] = None,
    ) -> Optional[DuplicateCandidateRead]:
        query = (
            select(DuplicateLink)
            .options(
                selectinload(DuplicateLink.master_grievance).selectinload(Grievance.ward),
                selectinload(DuplicateLink.duplicate_grievance).selectinload(Grievance.ward),
            )
            .where(DuplicateLink.id == link_id)
        )
        res = await db.execute(query)
        link = res.scalars().first()
        if not link:
            return None

        now = datetime.now(timezone.utc)
        link.status = decision
        link.decided_by_user_id = user_id
        link.decided_at = now

        decision_label = "Confirmed Duplicate" if decision == DuplicateStatus.LINKED else "Marked Distinct"
        audit_note = note or f"Officer {user_name} marked candidate {link.link_code} as {decision_label}."

        if link.master_grievance:
            t = GrievanceTimeline(
                grievance_id=link.master_grievance.id,
                title=f"Duplicate Evaluation: {decision_label}",
                detail=audit_note,
                actor=user_name,
                timestamp=now,
            )
            db.add(t)

        audit = AuditLog(
            log_code=f"AUD-{int(now.timestamp()) % 100000:05d}",
            actor=user_name,
            actor_type="Officer",
            action="DUPLICATE_DECISION",
            target_id=link.link_code,
            detail=audit_note,
            timestamp=now,
        )
        db.add(audit)

        await db.commit()

        master_num = link.master_grievance.complaint_number if link.master_grievance else ""
        dup_num = link.duplicate_grievance.complaint_number if link.duplicate_grievance else ""
        ward_name = link.master_grievance.ward.name if link.master_grievance and link.master_grievance.ward else ""

        return DuplicateCandidateRead(
            id=link.id,
            link_code=link.link_code,
            master_grievance_id=link.master_grievance_id,
            master_complaint_number=master_num,
            duplicate_grievance_id=link.duplicate_grievance_id,
            duplicate_complaint_number=dup_num,
            similarity_pct=round(link.similarity_score * 100.0, 1),
            distance_meters=round(link.distance_meters, 1),
            summary=link.summary,
            ward_name=ward_name,
            submitted_at=link.created_at,
            status=link.status,
        )
