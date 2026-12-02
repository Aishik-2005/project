"""Deterministic 10-scenario stress-testing module using existing CivicPredict ML & escalation rules."""
from typing import Dict, List

from app.core.config import settings
from app.ml.classifier import CATEGORY_TO_DEPT_CODE, classifier_instance
from app.ml.sla_predictor import sla_predictor_instance
from app.schemas.simulation import StressTestScenarioResult, StressTestSuiteResponse

_SCENARIOS = [
    {
        "id": "SCN-01",
        "name": "Normal Workload",
        "description": "Routine single residential waste pickup complaint with full 48h SLA buffer.",
        "title": "Missed door to door garbage collection in residential lane",
        "text": "Missed door to door garbage collection in residential lane this morning.",
        "sla_window_hours": 48,
        "elapsed_hours": 2.0,
        "dups": 0,
        "expected": "Assign to SWM routine shift queue; no proactive escalation.",
        "weakness": "Low-urgency complaints rely on manual shift discipline if backlog grows.",
    },
    {
        "id": "SCN-02",
        "name": "Sudden Complaint Surge",
        "description": "Multiple clustered water supply leaks reported within 2 hours in one ward.",
        "title": "Main water supply pipe leaking near market entrance",
        "text": "Main water supply pipe leaking heavily near market entrance causing stagnation.",
        "sla_window_hours": 24,
        "elapsed_hours": 10.0,
        "dups": 4,
        "expected": "Auto-route to PHEO, link duplicate cluster, elevate DPS & alert nodal officer.",
        "weakness": "Duplicate clustering still requires human officer confirmation before merging.",
    },
    {
        "id": "SCN-03",
        "name": "Drainage Complaint Backlog",
        "description": "Choked monsoon culvert with 75% SLA window already consumed.",
        "title": "Stormwater culvert overflow knee deep waterlogging on main road",
        "text": "Stormwater culvert overflow causing knee-deep waterlogging on main road.",
        "sla_window_hours": 24,
        "elapsed_hours": 18.5,
        "dups": 1,
        "expected": "Route to RD and trigger Level 1 Proactive Escalation before deadline.",
        "weakness": "Cross-department drainage/solid-waste overlap cannot split ownership.",
    },
    {
        "id": "SCN-04",
        "name": "Multiple Critical Complaints",
        "description": "Sewage-contaminated drinking water near hospital and school.",
        "title": "Contaminated tap water with foul smell near hospital",
        "text": "Contaminated yellow tap water with foul smell near hospital and primary school.",
        "sla_window_hours": 24,
        "elapsed_hours": 16.0,
        "dups": 2,
        "expected": "Route to PHEO with maximum severity & immediate Level 1 escalation.",
        "weakness": "High-consequence contamination relies on keyword weights in SEVERITY_KEYWORDS.",
    },
    {
        "id": "SCN-05",
        "name": "Delayed Complaint Assignment",
        "description": "Road pothole complaint sitting unassigned for 20 of 24 hours.",
        "title": "Deep pothole cluster on arterial road damaging vehicles",
        "text": "Deep pothole cluster on arterial road causing traffic accident hazard.",
        "sla_window_hours": 24,
        "elapsed_hours": 20.5,
        "dups": 0,
        "expected": "Flag High Risk & trigger Level 1 Proactive Escalation to RD.",
        "weakness": "No automated shift-reassignment if assigned officer is on leave.",
    },
    {
        "id": "SCN-06",
        "name": "SLA Deadline Approaching",
        "description": "Streetlight cable fault with <1 hour remaining on statutory SLA.",
        "title": "Underground cable fault 12 LED streetlights dark at night",
        "text": "Underground cable fault leaving 12 LED streetlights pitch dark safety hazard.",
        "sla_window_hours": 24,
        "elapsed_hours": 23.2,
        "dups": 1,
        "expected": "Trigger Level 1 Proactive Escalation to LIGHT electrical team.",
        "weakness": "Less than 1h buffer may not allow physical crew mobilization in time.",
    },
    {
        "id": "SCN-07",
        "name": "Department Resource Shortage",
        "description": "Overdue encroachment removal exceeding 24h SLA window by 6h.",
        "title": "Illegal roadside sheds blocking pedestrian footpath",
        "text": "Permanent iron shed and stalls obstructing public footpath near station.",
        "sla_window_hours": 24,
        "elapsed_hours": 30.0,
        "dups": 0,
        "expected": "Trigger Level 2 Overdue Escalation & activate Breach-Lock.",
        "weakness": "Enforcement drives require external police coordination not tracked in app.",
    },
    {
        "id": "SCN-08",
        "name": "Repeated Complaints",
        "description": "Citizen re-reporting unresolved water pipe burst with 3 nearby duplicates.",
        "title": "Drinking water pipe burst still leaking for three days",
        "text": "Burst drinking water pipe leaking continuously near school road.",
        "sla_window_hours": 24,
        "elapsed_hours": 26.0,
        "dups": 3,
        "expected": "Level 2 Overdue + Breach-Lock; requires Supervisor unlock after verification.",
        "weakness": "Repeated complaints may inflate DPS without deduplicating field crew dispatch.",
    },
    {
        "id": "SCN-09",
        "name": "Emergency Intervention",
        "description": "Sparking electrical pole hazard near school requiring urgent response.",
        "title": "Sparking electrical box on streetlight pole near school",
        "text": "Broken lamp fixture sparking electric shock hazard outside primary school.",
        "sla_window_hours": 12,
        "elapsed_hours": 9.5,
        "dups": 1,
        "expected": "Immediate Level 1 Proactive Escalation & emergency electrical squad dispatch.",
        "weakness": "Classifier routes to LIGHT even if utility grid (DISCOM) intervention is needed.",
    },
    {
        "id": "SCN-10",
        "name": "High-Priority w/ Limited Resources",
        "description": "Hospital approach road crater with elapsed time past 90% of SLA.",
        "title": "Crater on hospital approach road causing ambulance delay",
        "text": "Broken bitumen crater on hospital approach road causing severe hazard.",
        "sla_window_hours": 24,
        "elapsed_hours": 22.5,
        "dups": 2,
        "expected": "Trigger Level 1 Proactive Escalation & prioritize cold-mix repair crew.",
        "weakness": "Without real crew-capacity telemetry, priority queue cannot auto-balance shifts.",
    },
]


def run_deterministic_stress_test(policy_cutoffs: Dict[str, float] | None = None) -> StressTestSuiteResponse:
    """Run all 10 deterministic scenarios through existing classifier, SLA predictor, and escalation rules."""
    cutoffs = policy_cutoffs or {}
    results: List[StressTestScenarioResult] = []
    escalated_count = 0

    for sc in _SCENARIOS:
        category, _ = classifier_instance.predict(f"{sc['title']} {sc['text']}")
        dept_code = CATEGORY_TO_DEPT_CODE.get(category, "SWM")
        prob, tier, _, dps, _, _ = sla_predictor_instance.predict(
            category=category,
            description=sc["text"],
            sla_window_hours=sc["sla_window_hours"],
            elapsed_hours=sc["elapsed_hours"],
            nearby_duplicates_count=sc["dups"],
        )

        remaining = sc["sla_window_hours"] - sc["elapsed_hours"]
        cutoff = cutoffs.get(category, settings.ESCALATION_LEVEL1_RISK_CUTOFF)
        if remaining <= 0:
            decision = "Level 2 · Overdue Escalation + Breach-Lock"
            escalated_count += 1
        elif prob >= cutoff:
            decision = f"Level 1 · Proactive Escalation (>= {cutoff}%)"
            escalated_count += 1
        else:
            decision = "No Escalation (Standard Monitoring)"

        results.append(
            StressTestScenarioResult(
                scenario_id=sc["id"],
                scenario_name=sc["name"],
                description=sc["description"],
                input_conditions=(
                    f"SLA: {sc['sla_window_hours']}h | Elapsed: {sc['elapsed_hours']}h | Nearby Dups: {sc['dups']}"
                ),
                predicted_category=category,
                predicted_department=dept_code,
                breach_probability=prob,
                risk_tier=tier,
                dynamic_priority_score=dps,
                escalation_decision=decision,
                expected_operational_response=sc["expected"],
                identified_weakness=sc["weakness"],
            )
        )

    return StressTestSuiteResponse(
        total_scenarios=len(results),
        escalated_count=escalated_count,
        results=results,
    )
