"""Unit tests for Duplicate Detection and Executive Dashboard Analytics."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_duplicate_candidates(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/duplicates", headers=auth_headers)
    assert resp.status_code == 200
    candidates = resp.json()["data"]
    assert len(candidates) >= 1
    assert candidates[0]["status"] == "pending"
    assert candidates[0]["similarity_pct"] >= 80.0


@pytest.mark.asyncio
async def test_decide_duplicate_link(client: AsyncClient, auth_headers: dict):
    payload = {
        "decision": "linked",
        "note": "Verified duplicate complaint for same water pipe leak.",
    }
    resp = await client.post("/api/v1/duplicates/1/decision", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["status"] == "linked"


@pytest.mark.asyncio
async def test_get_executive_analytics_overview(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/analytics/overview", headers=auth_headers)
    assert resp.status_code == 200
    metrics = resp.json()["data"]
    assert metrics["total_grievances"] >= 4
    assert metrics["pending_grievances"] >= 1
    assert metrics["sla_compliance_pct"] > 0.0


@pytest.mark.asyncio
async def test_get_department_analytics(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/analytics/departments", headers=auth_headers)
    assert resp.status_code == 200
    depts = resp.json()["data"]
    assert len(depts) >= 5
    assert any(d["code"] == "PHEO" for d in depts)


@pytest.mark.asyncio
async def test_get_ward_analytics(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/analytics/wards", headers=auth_headers)
    assert resp.status_code == 200
    wards = resp.json()["data"]
    assert len(wards) >= 7
    assert any(w["ward_number"] == "Ward 24" for w in wards)
