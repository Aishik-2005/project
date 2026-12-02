"""Schemas for deterministic 10-scenario stress testing."""
from typing import List
from pydantic import BaseModel


class StressTestScenarioResult(BaseModel):
    scenario_id: str
    scenario_name: str
    description: str
    input_conditions: str
    predicted_category: str
    predicted_department: str
    breach_probability: float
    risk_tier: str
    dynamic_priority_score: float
    escalation_decision: str
    expected_operational_response: str
    identified_weakness: str


class StressTestSuiteResponse(BaseModel):
    total_scenarios: int
    escalated_count: int
    results: List[StressTestScenarioResult]
    disclaimer: str = (
        "Deterministic synthetic stress-test evaluation using existing CivicPredict models; does not prove real-world municipal accuracy."
    )
