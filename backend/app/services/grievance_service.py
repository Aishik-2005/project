"""Grievance Service: Business logic for Grievance CRUD, SLA scoring, and timeline."""
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models import (
    AuditLog,
    Department,
    DuplicateLink,
    DuplicateStatus,
    EscalationHistory,
    EscalationStatus,
    Grievance,
    GrievanceAssignment,
    GrievanceTimeline,
    OfficialStatus,
    PriorityTier,
    RiskTier,
    Ward,
)
from app.schemas.grievance import (
    ContributingFactorSchema,
    DuplicateRefSchema,
    GrievanceCreate,
    GrievanceFilterParams,
    GrievanceRead,
    GrievanceUpdate,
    TimelineEventRead,
)
from app.ml.classifier import CATEGORY_TO_DEPT_CODE, classifier_instance
from app.ml.duplicate_detector import duplicate_detector_instance
from app.ml.sla_predictor import sla_predictor_instance


def compute_sla_remaining(sla_deadline: datetime) -> Tuple[str, int]:
    """Compute remaining SLA label (e.g. '02h 14m' or '-04h 12m') and remaining minutes."""
    now = datetime.now(timezone.utc)
    # Ensure deadline is timezone-aware
    if sla_deadline.tzinfo is None:
        sla_deadline = sla_deadline.replace(tzinfo=timezone.utc)

    diff = sla_deadline - now
    total_minutes = int(diff.total_seconds() / 60)

    if total_minutes >= 0:
        hours = total_minutes // 60
        mins = total_minutes % 60
        label = f"{hours:02d}h {mins:02d}m"
    else:
        abs_mins = abs(total_minutes)
        hours = abs_mins // 60
        mins = abs_mins % 60
        label = f"-{hours:02d}h {mins:02d}m"

    return label, total_minutes


def map_grievance_to_schema(g: Grievance) -> GrievanceRead:
    """Format SQLAlchemy Grievance into detailed GrievanceRead Pydantic model."""
    sla_label, sla_mins = compute_sla_remaining(g.sla_deadline)
    if g.official_status == OfficialStatus.RESOLVED:
        sla_label = "Met (Closed)"

    # Timeline
    timeline_items = [
        TimelineEventRead(
            id=t.id,
            title=t.title,
            detail=t.detail,
            actor=t.actor,
            timestamp=t.timestamp,
        )
        for t in sorted(
            g.timeline,
            key=lambda x: x.timestamp.replace(tzinfo=timezone.utc) if x.timestamp.tzinfo is None else x.timestamp,
            reverse=True,
        )
    ]

    # Duplicate Refs
    duplicate_refs = []
    if hasattr(g, "duplicate_candidates"):
        for d in g.duplicate_candidates:
            dup_target = d.duplicate_grievance
            if dup_target:
                duplicate_refs.append(
                    DuplicateRefSchema(
                        linkId=d.link_code,
                        complaintId=dup_target.complaint_number,
                        similarityPct=round(d.similarity_score * 100.0, 1),
                        distanceMeters=round(d.distance_meters, 1),
                        summary=d.summary,
                        submittedAt=dup_target.submitted_at.strftime("%d %b, %H:%M IST"),
                        ward=dup_target.ward.ward_number if dup_target.ward else "Ward",
                        status=d.status.value,
                    )
                )

    # Contributing factors
    factors = []
    if hasattr(g, "predictions") and g.predictions:
        latest_pred = g.predictions[-1]
        try:
            raw_factors = json.loads(latest_pred.contributing_factors_json)
            factors = [ContributingFactorSchema(**f) for f in raw_factors]
        except Exception:
            factors = []

    return GrievanceRead(
        id=g.id,
        complaint_number=g.complaint_number,
        title=g.title,
        description=g.description,
        category=g.category,
        department_id=g.department_id,
        department_name=g.department.name if g.department else "Municipal Wing",
        department_code=g.department.code if g.department else "BMC",
        ward_id=g.ward_id,
        ward_number=g.ward.ward_number if g.ward else "Ward",
        ward_name=g.ward.name if g.ward else "Bhubaneswar",
        location_label=g.location_label,
        latitude=g.latitude,
        longitude=g.longitude,
        official_status=g.official_status,
        priority=g.priority,
        risk_tier=g.risk_tier,
        breach_probability=g.breach_probability,
        confidence_pct=g.confidence_pct,
        dynamic_priority_score=g.dynamic_priority_score,
        sla_window_hours=g.sla_window_hours,
        submitted_at=g.submitted_at,
        assigned_at=g.assigned_at,
        sla_deadline=g.sla_deadline,
        resolved_at=g.resolved_at,
        sla_left_label=sla_label,
        sla_left_minutes=sla_mins,
        recommended_action=g.recommended_action,
        breach_locked=bool(getattr(g, "breach_locked", False)),
        supervisor_unlocked=bool(getattr(g, "supervisor_unlocked", False)),
        citizen_confirmed_resolved=getattr(g, "citizen_confirmed_resolved", None),
        citizen_feedback_note=getattr(g, "citizen_feedback_note", None),
        is_simulated=bool(getattr(g, "is_simulated", False)),
        simulation_run_id=getattr(g, "simulation_run_id", None),
        contributing_factors=factors,
        timeline=timeline_items,
        duplicate_refs=duplicate_refs,
    )


class GrievanceService:
    @staticmethod
    async def get_by_id(db: AsyncSession, grievance_id: int) -> Optional[GrievanceRead]:
        query = (
            select(Grievance)
            .options(
                selectinload(Grievance.department),
                selectinload(Grievance.ward),
                selectinload(Grievance.timeline),
                selectinload(Grievance.predictions),
                selectinload(Grievance.duplicate_candidates).selectinload(DuplicateLink.duplicate_grievance).selectinload(Grievance.ward),
            )
            .where(Grievance.id == grievance_id)
        )
        res = await db.execute(query)
        grievance = res.scalars().first()
        if not grievance:
            return None
        return map_grievance_to_schema(grievance)

    @staticmethod
    async def get_by_complaint_number(db: AsyncSession, complaint_number: str) -> Optional[GrievanceRead]:
        query = (
            select(Grievance)
            .options(
                selectinload(Grievance.department),
                selectinload(Grievance.ward),
                selectinload(Grievance.timeline),
                selectinload(Grievance.predictions),
                selectinload(Grievance.duplicate_candidates).selectinload(DuplicateLink.duplicate_grievance).selectinload(Grievance.ward),
            )
            .where(Grievance.complaint_number == complaint_number)
        )
        res = await db.execute(query)
        grievance = res.scalars().first()
        if not grievance:
            return None
        return map_grievance_to_schema(grievance)

    @staticmethod
    async def list_grievances(
        db: AsyncSession, filters: GrievanceFilterParams
    ) -> Tuple[List[GrievanceRead], int]:
        query = select(Grievance).options(
            selectinload(Grievance.department),
            selectinload(Grievance.ward),
            selectinload(Grievance.timeline),
            selectinload(Grievance.predictions),
            selectinload(Grievance.duplicate_candidates).selectinload(DuplicateLink.duplicate_grievance).selectinload(Grievance.ward),
        )

        conditions = []
        if not getattr(filters, "include_simulated", False):
            conditions.append(Grievance.is_simulated.is_(False))
        if filters.search:
            search_pattern = f"%{filters.search}%"
            conditions.append(
                or_(
                    Grievance.complaint_number.ilike(search_pattern),
                    Grievance.title.ilike(search_pattern),
                    Grievance.description.ilike(search_pattern),
                    Grievance.category.ilike(search_pattern),
                    Grievance.location_label.ilike(search_pattern),
                )
            )
        if filters.department_id:
            conditions.append(Grievance.department_id == filters.department_id)
        if filters.ward_id:
            conditions.append(Grievance.ward_id == filters.ward_id)
        if filters.official_status:
            conditions.append(Grievance.official_status == filters.official_status)
        if filters.priority:
            conditions.append(Grievance.priority == filters.priority)
        if filters.risk_tier:
            conditions.append(Grievance.risk_tier == filters.risk_tier)

        if conditions:
            query = query.where(*conditions)

        # Count total
        count_query = select(func.count(Grievance.id))
        if conditions:
            count_query = count_query.where(*conditions)
        total_res = await db.execute(count_query)
        total = total_res.scalar() or 0

        # Sort (whitelist columns to prevent relationship attribute 500s)
        allowed_sort_cols = {
            "id",
            "submitted_at",
            "sla_deadline",
            "breach_probability",
            "dynamic_priority_score",
            "official_status",
            "priority",
        }
        sort_col = filters.sort_by if filters.sort_by in allowed_sort_cols else "dynamic_priority_score"
        sort_attr = getattr(Grievance, sort_col, Grievance.dynamic_priority_score)
        if filters.sort_desc:
            query = query.order_by(desc(sort_attr))
        else:
            query = query.order_by(sort_attr)

        # Pagination
        offset = (filters.page - 1) * filters.size
        query = query.offset(offset).limit(filters.size)

        res = await db.execute(query)
        grievances = res.scalars().all()

        return [map_grievance_to_schema(g) for g in grievances], total

    @staticmethod
    async def create_grievance(
        db: AsyncSession, data: GrievanceCreate, actor_name: str = "Citizen"
    ) -> GrievanceRead:
        now = datetime.now(timezone.utc)
        deadline = now + timedelta(hours=data.sla_window_hours)

        # Auto-classify category if omitted or set to Auto/General
        predicted_cat, cat_conf = classifier_instance.predict(f"{data.title} {data.description}")
        is_auto = not data.category or data.category.strip().lower() in ("auto", "general")
        category = predicted_cat if is_auto else data.category.strip()

        # Resolve department_id from category mapping when not explicitly provided (or when Auto-classified)
        resolved_department_id = data.department_id
        if resolved_department_id is None or is_auto:
            dept_code = CATEGORY_TO_DEPT_CODE.get(category, "SWM")
            dept_res = await db.execute(select(Department).where(Department.code == dept_code))
            dept_obj = dept_res.scalars().first()
            if dept_obj:
                resolved_department_id = dept_obj.id
            elif resolved_department_id is None:
                fallback_res = await db.execute(select(Department).order_by(Department.id))
                fallback_dept = fallback_res.scalars().first()
                resolved_department_id = fallback_dept.id if fallback_dept else 1

        # Predict breach probability & dynamic priority
        breach_prob, risk_tier, conf, dps, factors, action = sla_predictor_instance.predict(
            category=category,
            description=data.description,
            sla_window_hours=data.sla_window_hours,
            elapsed_hours=0.0,
            nearby_duplicates_count=0,
        )

        # Generate Unique Complaint Number
        count_res = await db.execute(select(func.count(Grievance.id)))
        next_num = (count_res.scalar() or 0) + 4830
        complaint_number = f"BMC-2026-{next_num:05d}"

        grievance = Grievance(
            complaint_number=complaint_number,
            title=data.title,
            description=data.description,
            category=category,
            department_id=resolved_department_id,
            ward_id=data.ward_id,
            location_label=data.location_label,
            latitude=data.latitude,
            longitude=data.longitude,
            official_status=OfficialStatus.ASSIGNED,
            priority=data.priority,
            risk_tier=RiskTier(risk_tier),
            breach_probability=breach_prob,
            confidence_pct=conf,
            dynamic_priority_score=dps,
            sla_window_hours=data.sla_window_hours,
            is_simulated=bool(getattr(data, "is_simulated", False)),
            simulation_run_id=getattr(data, "simulation_run_id", None),
            submitted_at=now,
            assigned_at=now,
            sla_deadline=deadline,
            recommended_action=action,
        )
        db.add(grievance)
        await db.flush()

        # Add initial timeline event
        t1 = GrievanceTimeline(
            grievance_id=grievance.id,
            title="Grievance Registered & Scored",
            detail=f"Auto-routed to Department (Category: {category}, AI Breach Risk: {breach_prob}%).",
            actor=actor_name,
            timestamp=now,
        )
        db.add(t1)

        # Audit log
        audit = AuditLog(
            log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
            actor=actor_name,
            actor_type="Officer" if actor_name != "Citizen" else "Citizen",
            action="GRIEVANCE_CREATED",
            target_id=complaint_number,
            detail=f"Registered complaint {complaint_number} with {breach_prob}% breach risk and DPS {dps}.",
            timestamp=now,
        )
        db.add(audit)

        # Pre-filter duplicate candidates in SQL by 48h temporal window and ~550m bounding box
        cutoff_time = now - timedelta(hours=settings.DUPLICATE_TIME_WINDOW_HOURS)
        bbox_deg = 0.005
        active_grievances_query = select(Grievance).where(
            Grievance.id != grievance.id,
            Grievance.official_status != OfficialStatus.RESOLVED,
            Grievance.submitted_at >= cutoff_time,
            Grievance.latitude.between(grievance.latitude - bbox_deg, grievance.latitude + bbox_deg),
            Grievance.longitude.between(grievance.longitude - bbox_deg, grievance.longitude + bbox_deg),
        )
        active_res = await db.execute(active_grievances_query)
        existing_list = active_res.scalars().all()

        dup_idx = 1
        for exist in existing_list:
            is_dup, sim_pct, dist_m, summary = duplicate_detector_instance.evaluate_pair(
                f"{exist.title} {exist.description}",
                exist.latitude,
                exist.longitude,
                exist.submitted_at,
                f"{grievance.title} {grievance.description}",
                grievance.latitude,
                grievance.longitude,
                grievance.submitted_at,
            )
            if is_dup:
                dup_link = DuplicateLink(
                    link_code=f"DUP-{int(now.timestamp()) % 10000}-{dup_idx}",
                    master_grievance_id=exist.id,
                    duplicate_grievance_id=grievance.id,
                    similarity_score=sim_pct / 100.0,
                    distance_meters=dist_m,
                    summary=summary,
                    status=DuplicateStatus.PENDING,
                )
                db.add(dup_link)
                dup_idx += 1

        await db.commit()
        from app.api.v1.endpoints.analytics import invalidate_analytics_cache
        invalidate_analytics_cache()
        return await GrievanceService.get_by_id(db, grievance.id)

    @staticmethod
    async def update_grievance(
        db: AsyncSession,
        grievance_id: int,
        data: GrievanceUpdate,
        actor_name: str,
        actor_role: str = "System Administrator",
    ) -> Optional[GrievanceRead]:
        query = select(Grievance).where(Grievance.id == grievance_id)
        res = await db.execute(query)
        grievance = res.scalars().first()
        if not grievance:
            return None

        privileged_roles = {"System Administrator", "Municipal Administrator", "Supervisor"}
        is_privileged = actor_role in privileged_roles

        # Loophole 1a: Terminal State Protection
        if grievance.official_status == OfficialStatus.RESOLVED and not is_privileged:
            raise PermissionError(
                "Terminal state locked: Resolved grievances can only be modified by a Supervisor or Administrator."
            )

        # Loophole 1b: Breach-Lock Protection
        _, sla_mins = compute_sla_remaining(grievance.sla_deadline)
        if sla_mins <= 0 and not grievance.supervisor_unlocked and not is_privileged:
            grievance.breach_locked = True
            await db.commit()
            raise PermissionError(
                "Breach-locked: Overdue grievance requires Supervisor unlock before status modification."
            )

        now = datetime.now(timezone.utc)
        note_detail = data.note or "Status updated by officer."

        if data.official_status and data.official_status != grievance.official_status:
            old_status = grievance.official_status
            grievance.official_status = data.official_status

            if data.official_status == OfficialStatus.RESOLVED:
                grievance.resolved_at = now
                # Automatically resolve active escalations for this grievance
                esc_query = select(EscalationHistory).where(
                    EscalationHistory.grievance_id == grievance_id,
                    EscalationHistory.status != EscalationStatus.RESOLVED,
                )
                esc_res = await db.execute(esc_query)
                for esc in esc_res.scalars().all():
                    esc.status = EscalationStatus.RESOLVED
                    esc.resolved_at = now

            timeline_event = GrievanceTimeline(
                grievance_id=grievance.id,
                title=f"Official Status Updated to {data.official_status.value}",
                detail=f"Changed from {old_status.value} to {data.official_status.value}: {note_detail}",
                actor=actor_name,
                timestamp=now,
            )
            db.add(timeline_event)

        if data.priority and data.priority != grievance.priority:
            grievance.priority = data.priority

        if data.recommended_action:
            grievance.recommended_action = data.recommended_action

        audit = AuditLog(
            log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
            actor=actor_name,
            actor_type="Officer",
            action="GRIEVANCE_UPDATED",
            target_id=grievance.complaint_number,
            detail=f"Updated status to {grievance.official_status.value}: {note_detail}",
            timestamp=now,
        )
        db.add(audit)

        await db.commit()
        from app.api.v1.endpoints.analytics import invalidate_analytics_cache
        invalidate_analytics_cache()
        return await GrievanceService.get_by_id(db, grievance.id)


    @staticmethod
    async def unlock_breach_lock(
        db: AsyncSession, grievance_id: int, supervisor_name: str, note: str
    ) -> Optional[GrievanceRead]:
        query = select(Grievance).where(Grievance.id == grievance_id)
        res = await db.execute(query)
        grievance = res.scalars().first()
        if not grievance:
            return None

        now = datetime.now(timezone.utc)
        grievance.breach_locked = False
        grievance.supervisor_unlocked = True

        db.add(
            GrievanceTimeline(
                grievance_id=grievance.id,
                title="Supervisor Breach-Lock Released",
                detail=note,
                actor=supervisor_name,
                timestamp=now,
            )
        )
        db.add(
            AuditLog(
                log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
                actor=supervisor_name,
                actor_type="Officer",
                action="SUPERVISOR_BREACH_UNLOCK",
                target_id=grievance.complaint_number,
                detail=note,
                timestamp=now,
            )
        )
        await db.commit()
        from app.api.v1.endpoints.analytics import invalidate_analytics_cache
        invalidate_analytics_cache()
        return await GrievanceService.get_by_id(db, grievance.id)

    @staticmethod
    async def submit_citizen_feedback(
        db: AsyncSession,
        grievance_id: int,
        confirmed_resolved: bool,
        comment: Optional[str],
        rating: Optional[int] = None,
    ) -> Optional[GrievanceRead]:
        query = select(Grievance).where(Grievance.id == grievance_id)
        res = await db.execute(query)
        grievance = res.scalars().first()
        if not grievance:
            return None

        now = datetime.now(timezone.utc)
        grievance.citizen_confirmed_resolved = confirmed_resolved
        base_note = comment or (
            "Citizen confirmed on-ground resolution." if confirmed_resolved else "Citizen reported issue still unresolved."
        )
        grievance.citizen_feedback_note = (
            f"[Website Rating: {rating}/5] {base_note}" if rating is not None else base_note
        )

        # If citizen disputes resolution, automatically reopen to Escalated
        if not confirmed_resolved and grievance.official_status == OfficialStatus.RESOLVED:
            grievance.official_status = OfficialStatus.ESCALATED
            grievance.resolved_at = None

        db.add(
            GrievanceTimeline(
                grievance_id=grievance.id,
                title="Citizen Confirmation: Verified Resolved" if confirmed_resolved else "Citizen Disputed Resolution (Reopened)",
                detail=grievance.citizen_feedback_note,
                actor="Citizen Portal",
                timestamp=now,
            )
        )
        db.add(
            AuditLog(
                log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
                actor="Citizen Portal",
                actor_type="Citizen",
                action="CITIZEN_CONFIRMED_RESOLUTION" if confirmed_resolved else "CITIZEN_DISPUTED_RESOLUTION",
                target_id=grievance.complaint_number,
                detail=grievance.citizen_feedback_note,
                timestamp=now,
            )
        )
        await db.commit()
        from app.api.v1.endpoints.analytics import invalidate_analytics_cache
        invalidate_analytics_cache()
        return await GrievanceService.get_by_id(db, grievance.id)
