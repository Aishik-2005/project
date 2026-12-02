"""Escalation Service: Proactive alert generation, deduplication, and lifecycle transitions."""
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models import (
    AuditLog,
    EscalationHistory,
    EscalationStatus,
    Grievance,
    GrievanceTimeline,
    OfficialStatus,
    SlaPolicy,
)
from app.schemas.prediction_escalation import (
    EscalationAlertRead,
    EscalationHistoryItemRead,
)
from app.services.grievance_service import compute_sla_remaining


def format_alert_schema(e: EscalationHistory) -> EscalationAlertRead:
    remaining_label = "Active"
    dept_name = "Department"
    ward_name = "Ward"
    complaint_num = f"BMC-G-{e.grievance_id}"
    title = f"Grievance #{e.grievance_id}"

    if e.grievance:
        complaint_num = e.grievance.complaint_number
        title = e.grievance.title
        sla_label, sla_mins = compute_sla_remaining(e.grievance.sla_deadline)
        remaining_label = f"{sla_label} remaining" if e.level == 1 else f"Overdue ({sla_label})"
        if e.grievance.department:
            dept_name = e.grievance.department.name
        if e.grievance.ward:
            ward_name = f"{e.grievance.ward.ward_number} ({e.grievance.ward.name})"
        recommended_action = e.grievance.recommended_action or (
            "Dispatch emergency field squad immediately." if e.level == 2 else "Prioritize assignment before SLA expiry."
        )
    else:
        sla_mins = 0
        recommended_action = "Review complaint dossier and assign field crew."

    if e.level == 2:
        escalation_reason = "Statutory SLA deadline expired prior to resolution."
        threshold_crossed = "SLA Overdue (<= 0m remaining)"
    else:
        escalation_reason = f"Predicted breach probability ({e.breach_probability}%) crossed proactive risk threshold."
        threshold_crossed = f"Proactive Risk >= {settings.ESCALATION_LEVEL1_RISK_CUTOFF}%"

    return EscalationAlertRead(
        id=e.id,
        alert_code=e.alert_code,
        grievance_id=e.grievance_id,
        complaint_number=complaint_num,
        level=e.level,
        level_tag=e.level_tag,
        title=title,
        officer_name=e.officer_name,
        department_name=dept_name,
        ward_name=ward_name,
        breach_probability=e.breach_probability,
        remaining_label=remaining_label,
        status=e.status,
        triggered_at=e.triggered_at,
        notes=e.notes,
        escalation_reason=escalation_reason,
        threshold_crossed=threshold_crossed,
        recommended_action=recommended_action,
    )


class EscalationService:
    @staticmethod
    async def list_active_alerts(db: AsyncSession) -> List[EscalationAlertRead]:
        query = (
            select(EscalationHistory)
            .options(
                selectinload(EscalationHistory.grievance)
                .selectinload(Grievance.department),
                selectinload(EscalationHistory.grievance)
                .selectinload(Grievance.ward),
            )
            .where(EscalationHistory.status == EscalationStatus.ACTIVE)
            .order_by(desc(EscalationHistory.level), desc(EscalationHistory.breach_probability))
        )
        res = await db.execute(query)
        alerts = res.scalars().all()
        return [format_alert_schema(a) for a in alerts]

    @staticmethod
    async def list_history(db: AsyncSession, limit: int = 50) -> List[EscalationHistoryItemRead]:
        query = (
            select(EscalationHistory)
            .options(selectinload(EscalationHistory.grievance))
            .where(EscalationHistory.status != EscalationStatus.ACTIVE)
            .order_by(desc(EscalationHistory.triggered_at))
            .limit(limit)
        )
        res = await db.execute(query)
        items = res.scalars().all()

        return [
            EscalationHistoryItemRead(
                id=item.id,
                alert_code=item.alert_code,
                complaint_number=item.grievance.complaint_number if item.grievance else f"ID-{item.grievance_id}",
                status=item.status.value.capitalize(),
                summary=item.notes or f"Level {item.level} alert handled by {item.officer_name}.",
                timestamp=item.resolved_at or item.acknowledged_at or item.triggered_at,
            )
            for item in items
        ]

    @staticmethod
    async def acknowledge_alert(
        db: AsyncSession, alert_id: int, officer_name: str, note: Optional[str] = None
    ) -> Optional[EscalationAlertRead]:
        query = (
            select(EscalationHistory)
            .options(
                selectinload(EscalationHistory.grievance).selectinload(Grievance.department),
                selectinload(EscalationHistory.grievance).selectinload(Grievance.ward),
            )
            .where(EscalationHistory.id == alert_id)
        )
        res = await db.execute(query)
        alert = res.scalars().first()
        if not alert:
            return None

        now = datetime.now(timezone.utc)
        alert.status = EscalationStatus.ACKNOWLEDGED
        alert.acknowledged_at = now
        ack_note = note or f"Acknowledged by {officer_name}."
        alert.notes = f"{alert.notes or ''} [ACK: {ack_note}]".strip()

        # Add timeline event to grievance
        if alert.grievance:
            t = GrievanceTimeline(
                grievance_id=alert.grievance.id,
                title=f"Escalation {alert.alert_code} Acknowledged",
                detail=ack_note,
                actor=officer_name,
                timestamp=now,
            )
            db.add(t)

        audit = AuditLog(
            log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
            actor=officer_name,
            actor_type="Officer",
            action="ESCALATION_ACKNOWLEDGED",
            target_id=alert.alert_code,
            detail=ack_note,
            timestamp=now,
        )
        db.add(audit)

        await db.commit()
        return format_alert_schema(alert)

    @staticmethod
    async def resolve_alert(
        db: AsyncSession, alert_id: int, officer_name: str, note: Optional[str] = None
    ) -> Optional[EscalationAlertRead]:
        query = (
            select(EscalationHistory)
            .options(
                selectinload(EscalationHistory.grievance).selectinload(Grievance.department),
                selectinload(EscalationHistory.grievance).selectinload(Grievance.ward),
            )
            .where(EscalationHistory.id == alert_id)
        )
        res = await db.execute(query)
        alert = res.scalars().first()
        if not alert:
            return None

        now = datetime.now(timezone.utc)
        alert.status = EscalationStatus.RESOLVED
        alert.resolved_at = now
        res_note = note or f"Resolved and closed by {officer_name}."
        alert.notes = f"{alert.notes or ''} [RESOLVED: {res_note}]".strip()

        # Mark underlying grievance resolved
        if alert.grievance:
            alert.grievance.official_status = OfficialStatus.RESOLVED
            alert.grievance.resolved_at = now

            t = GrievanceTimeline(
                grievance_id=alert.grievance.id,
                title="Escalation Resolved & Grievance Closed",
                detail=res_note,
                actor=officer_name,
                timestamp=now,
            )
            db.add(t)

        audit = AuditLog(
            log_code=f"AUD-{uuid.uuid4().hex[:8].upper()}",
            actor=officer_name,
            actor_type="Officer",
            action="ESCALATION_RESOLVED",
            target_id=alert.alert_code,
            detail=res_note,
            timestamp=now,
        )
        db.add(audit)

        await db.commit()
        from app.api.v1.endpoints.analytics import invalidate_analytics_cache
        invalidate_analytics_cache()
        return format_alert_schema(alert)

    @staticmethod
    async def trigger_proactive_escalation(
        db: AsyncSession, grievance_id: int, officer_name: str
    ) -> Optional[EscalationAlertRead]:
        query = (
            select(Grievance)
            .options(
                selectinload(Grievance.department),
                selectinload(Grievance.ward),
            )
            .where(Grievance.id == grievance_id)
        )
        res = await db.execute(query)
        grievance = res.scalars().first()
        if not grievance:
            return None

        now = datetime.now(timezone.utc)
        _, sla_mins = compute_sla_remaining(grievance.sla_deadline)

        # Check existing active alert to deduplicate
        existing_res = await db.execute(
            select(EscalationHistory).where(
                EscalationHistory.grievance_id == grievance_id,
                EscalationHistory.status == EscalationStatus.ACTIVE,
            )
        )
        existing_alert = existing_res.scalars().first()
        if existing_alert:
            return format_alert_schema(existing_alert)

        is_overdue = sla_mins <= 0
        level = 2 if is_overdue else 1
        level_tag = "Level 2 · Overdue" if is_overdue else "Level 1 · Proactive"
        target_officer = (
            f"Er. S. Pattnaik (Exec. Eng. {grievance.department.name})"
            if grievance.department
            else "Nodal Officer"
        )

        alert_code = f"ESC-{int(now.timestamp()) % 100000:05d}"
        alert = EscalationHistory(
            alert_code=alert_code,
            grievance_id=grievance.id,
            level=level,
            level_tag=level_tag,
            officer_name=target_officer,
            breach_probability=grievance.breach_probability,
            status=EscalationStatus.ACTIVE,
            triggered_at=now,
            notes=f"Dispatched priority alert to {target_officer}.",
        )
        db.add(alert)

        grievance.official_status = OfficialStatus.ESCALATED

        t = GrievanceTimeline(
            grievance_id=grievance.id,
            title=f"Proactive Escalation ({level_tag}) Dispatched",
            detail=f"Dispatched priority alert to {target_officer}.",
            actor=officer_name,
            timestamp=now,
        )
        db.add(t)

        audit = AuditLog(
            log_code=f"AUD-{int(now.timestamp()) % 100000:05d}",
            actor=officer_name,
            actor_type="Officer",
            action="MANUAL_ESCALATION_TRIGGERED",
            target_id=grievance.complaint_number,
            detail=f"Escalated to {target_officer} ({level_tag}).",
            timestamp=now,
        )
        db.add(audit)

        await db.commit()
        return format_alert_schema(alert)

    @staticmethod
    async def evaluate_and_dispatch_proactive_escalations(db: AsyncSession) -> int:
        """Background job function (called by Celery Beat or cron):
        Evaluates open grievances against SLA deadlines & risk probabilities,
        creating deduplicated Level 1 and Level 2 escalations.
        """
        now = datetime.now(timezone.utc)
        policy_res = await db.execute(select(SlaPolicy).where(SlaPolicy.is_active.is_(True)))
        policy_cutoffs = {p.category: p.level1_risk_cutoff for p in policy_res.scalars().all()}

        query = select(Grievance).options(
            selectinload(Grievance.department),
            selectinload(Grievance.ward),
        ).where(
            Grievance.official_status != OfficialStatus.RESOLVED,
            Grievance.is_simulated.is_(False),
        )

        res = await db.execute(query)
        open_grievances = res.scalars().all()

        # Batch-load all active escalation alerts to eliminate N+1 loop queries
        active_alerts_res = await db.execute(
            select(EscalationHistory).where(EscalationHistory.status == EscalationStatus.ACTIVE)
        )
        active_by_grievance = {a.grievance_id: a for a in active_alerts_res.scalars().all()}

        dispatched_count = 0
        for g in open_grievances:
            _, sla_mins = compute_sla_remaining(g.sla_deadline)
            is_overdue = sla_mins <= 0
            cutoff = policy_cutoffs.get(g.category, settings.ESCALATION_LEVEL1_RISK_CUTOFF)
            is_high_risk = g.breach_probability >= cutoff

            if not (is_overdue or is_high_risk):
                continue

            target_level = 2 if is_overdue else 1
            existing = active_by_grievance.get(g.id)

            if existing:
                # If already at target level or higher, skip (deduplicate)
                if existing.level >= target_level:
                    continue
                # If promoting from Level 1 to Level 2 (overdue transition)
                existing.level = 2
                existing.level_tag = "Level 2 · Overdue"
                existing.notes = f"{existing.notes or ''} [Promoted to Level 2 Overdue at {now.isoformat()}]"
                g.official_status = OfficialStatus.ESCALATED
                dispatched_count += 1
            else:
                level_tag = "Level 2 · Overdue" if target_level == 2 else "Level 1 · Proactive"
                target_officer = (
                    f"Nodal Officer ({g.department.name})" if g.department else "Municipal Officer"
                )
                alert = EscalationHistory(
                    alert_code=f"ESC-{int(now.timestamp()) % 100000:05d}-{g.id}",
                    grievance_id=g.id,
                    level=target_level,
                    level_tag=level_tag,
                    officer_name=target_officer,
                    breach_probability=g.breach_probability,
                    status=EscalationStatus.ACTIVE,
                    triggered_at=now,
                    notes=f"Auto-escalated by Proactive SLA Monitor ({level_tag}).",
                )
                db.add(alert)
                g.official_status = OfficialStatus.ESCALATED

                t = GrievanceTimeline(
                    grievance_id=g.id,
                    title=f"Proactive Escalation ({level_tag}) Generated",
                    detail=f"Auto-escalated to {target_officer} due to {g.breach_probability}% risk.",
                    actor="Escalation Worker",
                    timestamp=now,
                )
                db.add(t)
                dispatched_count += 1

        if dispatched_count > 0:
            await db.commit()
        return dispatched_count
