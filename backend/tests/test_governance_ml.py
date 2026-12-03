"""Unit tests for Governance (Audit Logs, SLA Policies, RBAC), ML Pipelines, and Escalation Worker."""
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.ml.classifier import classifier_instance
from app.ml.duplicate_detector import duplicate_detector_instance
from app.ml.sla_predictor import sla_predictor_instance
from app.services.escalation_service import EscalationService


@pytest.mark.asyncio
async def test_audit_logs_and_sla_policies(client: AsyncClient, auth_headers: dict):
    resp_logs = await client.get("/api/v1/audit-logs", headers=auth_headers)
    assert resp_logs.status_code == 200
    assert len(resp_logs.json()["data"]) >= 1

    resp_pol = await client.get("/api/v1/sla-policies", headers=auth_headers)
    assert resp_pol.status_code == 200
    policies = resp_pol.json()["data"]
    assert len(policies) >= 5

    # Update SLA policy as Admin
    policy_id = policies[0]["id"]
    upd_resp = await client.patch(
        f"/api/v1/sla-policies/{policy_id}",
        json={"level1_risk_cutoff": 78.0},
        headers=auth_headers,
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["data"]["level1_risk_cutoff"] == 78.0


@pytest.mark.asyncio
async def test_rbac_denies_ward_officer_on_sla_policy_update(client: AsyncClient):
    # User id 6 in seed_data is Ward Officer (not superuser/admin)
    ward_token = create_access_token(subject="6", role="Ward Officer", ward_id=5)
    headers = {"Authorization": f"Bearer {ward_token}"}

    resp = await client.patch(
        "/api/v1/sla-policies/1",
        json={"level1_risk_cutoff": 80.0},
        headers=headers,
    )
    assert resp.status_code == 403


def test_ml_classifier_and_duplicate_detector():
    cat, conf = classifier_instance.predict("Main drinking water pipeline burst near hospital road")
    assert cat in ["Water Pipeline", "Water Quality", "Drainage", "Road Repair", "Solid Waste", "Street Lighting", "Encroachment"]
    assert conf > 20.0

    now = datetime.now(timezone.utc)
    is_dup, sim_pct, dist_m, _ = duplicate_detector_instance.evaluate_pair(
        "Water pipe burst near Saheed Nagar primary school",
        20.2882,
        85.8453,
        now,
        "Water pipe burst near Saheed Nagar primary school",
        20.2883,
        85.8454,
        now - timedelta(hours=1),
    )
    assert is_dup is True
    assert sim_pct >= 95.0
    assert dist_m < 50.0


def test_ml_sla_predictor_dps_bounds():
    prob, tier, conf, dps, factors, action = sla_predictor_instance.predict(
        category="Water Pipeline",
        description="Burst water main flooding school entrance",
        sla_window_hours=24,
        elapsed_hours=20.0,
        nearby_duplicates_count=2,
    )
    assert 0.0 <= prob <= 100.0
    assert 10.0 <= dps <= 99.0
    assert tier in ("High", "Medium", "Low")
    assert len(factors) >= 2
    assert len(action) > 10


@pytest.mark.asyncio
async def test_proactive_escalation_worker_deduplication(db_session: AsyncSession):
    # First run evaluates open grievances
    count1 = await EscalationService.evaluate_and_dispatch_proactive_escalations(db_session)
    # Second immediate run should deduplicate and dispatch 0 new alerts for same state
    count2 = await EscalationService.evaluate_and_dispatch_proactive_escalations(db_session)
    assert count2 == 0


@pytest.mark.asyncio
async def test_list_wards_returns_string_ward_numbers(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/wards", headers=auth_headers)
    assert resp.status_code == 200
    wards = resp.json()["data"]
    assert len(wards) == 7
    ward_map = {w["ward_number"]: w["name"] for w in wards}
    assert ward_map["Ward 07"] == "Chandrasekharpur"
    assert ward_map["Ward 24"] == "Saheed Nagar"


@pytest.mark.asyncio
async def test_get_model_metadata_with_populated_record(
    client: AsyncClient, auth_headers: dict, db_session: AsyncSession
):
    from app.models.governance import ModelMetadata

    record = ModelMetadata(
        model_name="sla_breach_rf",
        model_type="sla_predictor",
        version="1.0.0",
        metrics_json='{"roc_auc": 0.894}',
        artifact_path="ml_artifacts/sla_breach_rf.joblib",
        is_active=True,
    )
    db_session.add(record)
    await db_session.commit()

    resp = await client.get("/api/v1/models/metadata", headers=auth_headers)
    assert resp.status_code == 200
    items = resp.json()["data"]
    assert len(items) == 1
    assert items[0]["model_name"] == "sla_breach_rf"
    assert items[0]["model_type"] == "sla_predictor"
    assert items[0]["version"] == "1.0.0"
    assert items[0]["is_active"] is True
