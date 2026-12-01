"""Database Seeding Script for CivicPredict.
Loads municipal departments, Bhubaneswar wards, administrative officers,
SLA policies, and baseline municipal grievances.
"""
import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.database.session import AsyncSessionLocal, sync_engine
from app.database.base import Base
from app.core.security import get_password_hash
from app.models import (
    Department,
    Ward,
    User,
    UserRole,
    Grievance,
    GrievanceTimeline,
    OfficialStatus,
    PriorityTier,
    RiskTier,
    EscalationHistory,
    EscalationStatus,
    SlaPolicy,
    AuditLog,
    DuplicateLink,
    DuplicateStatus,
)

DEPARTMENTS = [
    {
        "code": "PHEO",
        "name": "Water Supply (PHEO)",
        "description": "Public Health Engineering Organization - Municipal Water Supply & Pipeline Maintenance",
        "contact_email": "water.pheo@bmc.gov.in",
        "contact_phone": "+91-674-2540123",
    },
    {
        "code": "SWM",
        "name": "Sanitation & SWM",
        "description": "Solid Waste Management, Door-to-Door Collection, and Urban Sanitation",
        "contact_email": "sanitation@bmc.gov.in",
        "contact_phone": "+91-674-2540124",
    },
    {
        "code": "RD",
        "name": "Roads & Drainage",
        "description": "Stormwater Culverts, Asphalt Maintenance, and Road Repair Division",
        "contact_email": "roads.drainage@bmc.gov.in",
        "contact_phone": "+91-674-2540125",
    },
    {
        "code": "LIGHT",
        "name": "Street Lighting",
        "description": "LED Street Lighting, Feeder Pillars, and High-Mast Illumination",
        "contact_email": "lighting@bmc.gov.in",
        "contact_phone": "+91-674-2540126",
    },
    {
        "code": "ENFORCE",
        "name": "Town Planning & Enforcement",
        "description": "Building Regulations, Encroachment Removal, and Urban Spatial Planning",
        "contact_email": "enforcement@bmc.gov.in",
        "contact_phone": "+91-674-2540127",
    },
]

WARDS = [
    {"ward_number": "Ward 07", "name": "Chandrasekharpur", "zone": "North Zone", "latitude": 20.3235, "longitude": 85.8175},
    {"ward_number": "Ward 11", "name": "Patia North", "zone": "North Zone", "latitude": 20.3533, "longitude": 85.8198},
    {"ward_number": "Ward 16", "name": "Nayapalli", "zone": "Central Zone", "latitude": 20.2982, "longitude": 85.8142},
    {"ward_number": "Ward 19", "name": "Rasulgarh", "zone": "East Zone", "latitude": 20.2936, "longitude": 85.8647},
    {"ward_number": "Ward 24", "name": "Saheed Nagar", "zone": "Central Zone", "latitude": 20.2882, "longitude": 85.8453},
    {"ward_number": "Ward 38", "name": "Unit-VI / Capital", "zone": "Central Zone", "latitude": 20.2687, "longitude": 85.8236},
    {"ward_number": "Ward 42", "name": "Khandagiri", "zone": "South-West Zone", "latitude": 20.2589, "longitude": 85.7831},
]

POLICIES = [
    {"policy_code": "POL-PHEO-PIPE", "dept_code": "PHEO", "category": "Water Pipeline", "statutory_hours": 24, "operational_target_hours": 18, "cutoff": 75.0},
    {"policy_code": "POL-PHEO-QUAL", "dept_code": "PHEO", "category": "Water Quality", "statutory_hours": 36, "operational_target_hours": 24, "cutoff": 70.0},
    {"policy_code": "POL-RD-DRAIN", "dept_code": "RD", "category": "Drainage", "statutory_hours": 24, "operational_target_hours": 16, "cutoff": 75.0},
    {"policy_code": "POL-RD-POTHOLE", "dept_code": "RD", "category": "Road Repair", "statutory_hours": 48, "operational_target_hours": 36, "cutoff": 80.0},
    {"policy_code": "POL-SWM-MISSED", "dept_code": "SWM", "category": "Solid Waste", "statutory_hours": 24, "operational_target_hours": 12, "cutoff": 70.0},
    {"policy_code": "POL-LIGHT-OUT", "dept_code": "LIGHT", "category": "Street Lighting", "statutory_hours": 48, "operational_target_hours": 24, "cutoff": 75.0},
    {"policy_code": "POL-ENF-ENCROACH", "dept_code": "ENFORCE", "category": "Encroachment", "statutory_hours": 48, "operational_target_hours": 36, "cutoff": 80.0},
]


async def seed_database():
    """Seed all baseline entities asynchronously."""
    async with AsyncSessionLocal() as session:
        # Check if already seeded
        res = await session.execute(select(Department))
        if res.scalars().first():
            print("Database already contains data; skipping seed.")
            return

        print("Seeding Departments...")
        dept_map = {}
        for d in DEPARTMENTS:
            dept = Department(**d)
            session.add(dept)
            await session.flush()
            dept_map[d["code"]] = dept

        print("Seeding Wards...")
        ward_map = {}
        for w in WARDS:
            ward = Ward(**w)
            session.add(ward)
            await session.flush()
            ward_map[w["ward_number"]] = ward

        print("Seeding Administrative Users...")
        default_pwd = get_password_hash("CivicPredict@2026")
        
        users_data = [
            {
                "email": "admin@bscc.gov.in",
                "phone_number": "+919437000001",
                "hashed_password": default_pwd,
                "full_name": "A. Mohanty",
                "designation": "Additional Commissioner (Admin)",
                "role": UserRole.SYSTEM_ADMIN,
                "is_superuser": True,
            },
            {
                "email": "demo@gmail.com",
                "phone_number": "+919876543210",
                "hashed_password": get_password_hash("Demo@2026"),
                "full_name": "Demo Officer",
                "designation": "Municipal Command Demo",
                "role": UserRole.MUNICIPAL_ADMIN,
                "is_superuser": False,
            },
            {
                "email": "nodal.pheo@bscc.gov.in",
                "phone_number": "+919437000002",
                "hashed_password": default_pwd,
                "full_name": "Er. S. Pattnaik",
                "designation": "Executive Engineer (PHEO)",
                "role": UserRole.DEPARTMENT_OFFICER,
                "department_id": dept_map["PHEO"].id,
            },
            {
                "email": "nodal.swm@bscc.gov.in",
                "hashed_password": default_pwd,
                "full_name": "S. Rout",
                "designation": "Sanitary Inspector Zone-I",
                "role": UserRole.DEPARTMENT_OFFICER,
                "department_id": dept_map["SWM"].id,
            },
            {
                "email": "nodal.roads@bscc.gov.in",
                "hashed_password": default_pwd,
                "full_name": "M. Behera",
                "designation": "Assistant Engineer (Roads & Drainage)",
                "role": UserRole.DEPARTMENT_OFFICER,
                "department_id": dept_map["RD"].id,
            },
            {
                "email": "nodal.lighting@bscc.gov.in",
                "hashed_password": default_pwd,
                "full_name": "K. Das",
                "designation": "Assistant Engineer (Street Lighting)",
                "role": UserRole.DEPARTMENT_OFFICER,
                "department_id": dept_map["LIGHT"].id,
            },
            {
                "email": "ward.officer@bscc.gov.in",
                "hashed_password": default_pwd,
                "full_name": "P. Nayak",
                "designation": "Ward Nodal Officer",
                "role": UserRole.WARD_OFFICER,
                "ward_id": ward_map["Ward 24"].id,
            },
        ]
        
        for u in users_data:
            user = User(**u)
            session.add(user)

        print("Seeding SLA Policies...")
        for p in POLICIES:
            policy = SlaPolicy(
                policy_code=p["policy_code"],
                department_id=dept_map[p["dept_code"]].id,
                category=p["category"],
                statutory_hours=p["statutory_hours"],
                operational_target_hours=p["operational_target_hours"],
                level1_risk_cutoff=p["cutoff"],
            )
            session.add(policy)

        print("Seeding Grievances...")
        now = datetime.now(timezone.utc)
        
        # 1. Main Water Pipeline Burst
        g1 = Grievance(
            complaint_number="BMC-2026-04812",
            title="Main Water Supply Pipeline Burst — Saheed Nagar",
            description="Major water supply pipeline leakage near Block B2 lane opposite primary school entrance. Potable water flooding road since 05:30 AM causing low pressure across 40+ households.",
            category="Water Pipeline",
            department_id=dept_map["PHEO"].id,
            ward_id=ward_map["Ward 24"].id,
            location_label="Ward 24 · Saheed Nagar B2",
            latitude=20.2882,
            longitude=85.8453,
            official_status=OfficialStatus.IN_PROGRESS,
            priority=PriorityTier.CRITICAL,
            risk_tier=RiskTier.HIGH,
            breach_probability=89.4,
            confidence_pct=92.6,
            dynamic_priority_score=92.0,
            sla_window_hours=24,
            submitted_at=now - timedelta(hours=22),
            assigned_at=now - timedelta(hours=21),
            sla_deadline=now + timedelta(hours=2),
            recommended_action="Issue immediate Level 1 Proactive Escalation to Executive Engineer (PHEO) and prioritize mobile repair crew dispatch.",
        )
        session.add(g1)
        await session.flush()

        g1_t1 = GrievanceTimeline(
            grievance_id=g1.id,
            title="Grievance registered via Citizen Portal",
            detail="Geo-tagged in Ward 24 · Saheed Nagar.",
            actor="Citizen Portal",
            timestamp=now - timedelta(hours=22),
        )
        g1_t2 = GrievanceTimeline(
            grievance_id=g1.id,
            title="Assigned to Nodal Wing: Water Supply (PHEO)",
            detail="Auto-routed via TF-IDF category classifier (96.2% confidence).",
            actor="ML Engine v2.4",
            timestamp=now - timedelta(hours=21),
        )
        g1_t3 = GrievanceTimeline(
            grievance_id=g1.id,
            title="Field inspection logged by Junior Engineer",
            detail="Valve shutoff requested; excavation crew pending availability.",
            actor="Er. S. Pattnaik",
            timestamp=now - timedelta(hours=2),
        )
        session.add_all([g1_t1, g1_t2, g1_t3])

        # Level 1 Escalation for g1
        esc1 = EscalationHistory(
            alert_code="ESC-902",
            grievance_id=g1.id,
            level=1,
            level_tag="Level 1 · Proactive",
            officer_name="R. Swain (Asst. Eng. PHEO)",
            breach_probability=89.4,
            status=EscalationStatus.ACTIVE,
            triggered_at=now - timedelta(minutes=45),
            notes="ML predicted 89.4% breach risk with < 2h 15m remaining.",
        )
        session.add(esc1)

        # 2. Turbid Water Supply
        g2 = Grievance(
            complaint_number="BMC-2026-04740",
            title="Turbid Water Supply — Patia North Sector 3",
            description="Turbid water supply in Sector 3 residential lane with foul odor reported by 18 households since yesterday evening.",
            category="Water Quality",
            department_id=dept_map["PHEO"].id,
            ward_id=ward_map["Ward 11"].id,
            location_label="Ward 11 · Patia Sector 3",
            latitude=20.3533,
            longitude=85.8198,
            official_status=OfficialStatus.ESCALATED,
            priority=PriorityTier.CRITICAL,
            risk_tier=RiskTier.HIGH,
            breach_probability=94.8,
            confidence_pct=95.2,
            dynamic_priority_score=96.0,
            sla_window_hours=36,
            submitted_at=now - timedelta(hours=40),
            assigned_at=now - timedelta(hours=39),
            sla_deadline=now - timedelta(hours=4),
            recommended_action="Maintain Level 2 escalation to Superintending Engineer (PHEO); dispatch mobile water quality testing unit and emergency tanker.",
        )
        session.add(g2)
        await session.flush()

        esc2 = EscalationHistory(
            alert_code="ESC-901",
            grievance_id=g2.id,
            level=2,
            level_tag="Level 2 · Overdue",
            officer_name="Er. S. Pattnaik (Exec. Eng.)",
            breach_probability=94.8,
            status=EscalationStatus.ACTIVE,
            triggered_at=now - timedelta(hours=4),
            notes="Statutory deadline elapsed by 4h 12m.",
        )
        session.add(esc2)

        # 3. Stormwater Culvert Overflow
        g3 = Grievance(
            complaint_number="BMC-2026-04799",
            title="Stormwater Culvert Overflow at KIIT Square Junction",
            description="Stormwater culvert overflow at KIIT Square junction causing knee-deep stagnation along service road and pedestrian crossing.",
            category="Drainage",
            department_id=dept_map["RD"].id,
            ward_id=ward_map["Ward 11"].id,
            location_label="Ward 11 · KIIT Square",
            latitude=20.3512,
            longitude=85.8170,
            official_status=OfficialStatus.ASSIGNED,
            priority=PriorityTier.HIGH,
            risk_tier=RiskTier.HIGH,
            breach_probability=84.1,
            confidence_pct=89.8,
            dynamic_priority_score=86.0,
            sla_window_hours=24,
            submitted_at=now - timedelta(hours=20),
            assigned_at=now - timedelta(hours=19),
            sla_deadline=now + timedelta(hours=4),
            recommended_action="Deploy desilting suction jetting machine to KIIT Square junction before afternoon peak traffic.",
        )
        session.add(g3)
        await session.flush()

        esc3 = EscalationHistory(
            alert_code="ESC-903",
            grievance_id=g3.id,
            level=1,
            level_tag="Level 1 · Proactive",
            officer_name="M. Behera (Drainage Div.)",
            breach_probability=84.1,
            status=EscalationStatus.ACTIVE,
            triggered_at=now - timedelta(hours=1),
        )
        session.add(esc3)

        # 4. Duplicate Grievance candidate for g1
        g4 = Grievance(
            complaint_number="BMC-2026-04809",
            title="Waterlogging and broken main pipe near Saheed Nagar B2 school gate",
            description="Water pipe broken opposite school gate on B2 lane, potable water gushing on road.",
            category="Water Pipeline",
            department_id=dept_map["PHEO"].id,
            ward_id=ward_map["Ward 24"].id,
            location_label="Ward 24 · Saheed Nagar B2 Gate",
            latitude=20.2885,
            longitude=85.8456,
            official_status=OfficialStatus.PENDING,
            priority=PriorityTier.HIGH,
            risk_tier=RiskTier.HIGH,
            breach_probability=86.2,
            confidence_pct=91.0,
            dynamic_priority_score=88.0,
            sla_window_hours=24,
            submitted_at=now - timedelta(hours=21),
            assigned_at=now - timedelta(hours=20),
            sla_deadline=now + timedelta(hours=3),
            recommended_action="Candidate duplicate of Master BMC-2026-04812 (91.4% similarity, 45m distance).",
        )
        session.add(g4)
        await session.flush()

        dup_link = DuplicateLink(
            link_code="DUP-101",
            master_grievance_id=g1.id,
            duplicate_grievance_id=g4.id,
            similarity_score=0.914,
            distance_meters=45.0,
            summary="Waterlogging and broken main pipe near Saheed Nagar Block B2 primary school gate since morning.",
            status=DuplicateStatus.PENDING,
        )
        session.add(dup_link)

        # 5. Audit Log
        audit = AuditLog(
            log_code="AUD-001",
            actor="A. Mohanty (Addl. Commissioner)",
            actor_type="Officer",
            action="WORKSPACE_INITIALIZED",
            target_id="BSCC-MUNICIPAL",
            detail="Initialized CivicPredict municipal data store with baseline departments, wards, and SLA policies.",
            timestamp=now - timedelta(minutes=15),
        )
        session.add(audit)

        await session.commit()
        print("Database successfully seeded with all initial entities!")


if __name__ == "__main__":
    asyncio.run(seed_database())
