"""Unit tests for ML SLA Predictor, Dynamic Priority Scoring, and Proactive Escalations."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_run_realtime_prediction(client: AsyncClient, auth_headers: dict):
    payload = {
        "title": "Major Culvert Overflow near High Traffic Junction",
        "description": "Culvert blocked with silt causing severe waterlogging and hospital approach obstruction.",
        "category": "Drainage",
        "department_id": 3,
        "ward_id": 2,
        "sla_window_hours": 24,
        "elapsed_hours": 18.0,
        "nearby_duplicates_count": 2,
    }
    resp = await client.post("/api/v1/predictions/predict", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "breach_probability" in data
    assert data["breach_probability"] >= 50.0
    assert data["risk_tier"] in ["High", "Medium"]
    assert data["dynamic_priority_score"] >= 60.0
    assert len(data["contributing_factors"]) >= 2
    assert "recommended_action" in data


@pytest.mark.asyncio
async def test_list_active_escalations(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/escalations", headers=auth_headers)
    assert resp.status_code == 200
    alerts = resp.json()["data"]
    assert len(alerts) >= 2
    assert any(a["alert_code"] == "ESC-901" for a in alerts)
    assert any(a["level"] in [1, 2] for a in alerts)


@pytest.mark.asyncio
async def test_acknowledge_escalation(client: AsyncClient, auth_headers: dict):
    payload = {"note": "Dispatched emergency crew to Saheed Nagar."}
    resp = await client.post("/api/v1/escalations/1/acknowledge", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    alert = resp.json()["data"]
    assert alert["status"] == "acknowledged"


@pytest.mark.asyncio
async def test_resolve_escalation(client: AsyncClient, auth_headers: dict):
    payload = {"note": "Repaired and confirmed pressure restored."}
    resp = await client.post("/api/v1/escalations/1/resolve", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    alert = resp.json()["data"]
    assert alert["status"] == "resolved"


@pytest.mark.asyncio
async def test_manual_trigger_escalation(client: AsyncClient, auth_headers: dict):
    resp = await client.post("/api/v1/escalations/trigger?grievance_id=3", headers=auth_headers)
    assert resp.status_code == 200
    alert = resp.json()["data"]
    assert alert["status"] == "active"
    assert alert["level"] in [1, 2]
