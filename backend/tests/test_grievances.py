"""Unit tests for Grievance Management CRUD, Filtering, and Scoring."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_grievances(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/grievances", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert "items" in body["data"]
    assert body["data"]["total"] >= 4
    items = body["data"]["items"]
    assert any(g["complaint_number"] == "BMC-2026-04812" for g in items)


@pytest.mark.asyncio
async def test_filter_grievances_by_status(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/grievances?official_status=In Progress", headers=auth_headers)
    assert resp.status_code == 200
    items = resp.json()["data"]["items"]
    assert len(items) >= 1
    assert all(g["official_status"] == "In Progress" for g in items)


@pytest.mark.asyncio
async def test_get_grievance_by_complaint_number(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/grievances/BMC-2026-04812", headers=auth_headers)
    assert resp.status_code == 200
    g = resp.json()["data"]
    assert g["complaint_number"] == "BMC-2026-04812"
    assert g["department_code"] == "PHEO"
    assert g["ward_number"] == "Ward 24"
    assert "sla_left_label" in g
    assert len(g["timeline"]) >= 1


@pytest.mark.asyncio
async def test_create_grievance(client: AsyncClient, auth_headers: dict):
    payload = {
        "title": "Severe Water Main Burst Opposite Capital Hospital",
        "description": "Potable water pipeline burst causing severe flooding on main road and zero pressure to hospital wards.",
        "category": "Water Pipeline",
        "ward_id": 1,
        "department_id": 1,
        "location_label": "Ward 07 · Capital Gate",
        "latitude": 20.3235,
        "longitude": 85.8175,
        "priority": "Critical",
        "sla_window_hours": 24,
    }
    resp = await client.post("/api/v1/grievances", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    g = resp.json()["data"]
    assert g["title"] == payload["title"]
    assert g["official_status"] == "Assigned"
    assert 0.0 < g["breach_probability"] <= 100.0
    assert 10.0 <= g["dynamic_priority_score"] <= 99.0


@pytest.mark.asyncio
async def test_update_grievance_status(client: AsyncClient, auth_headers: dict):
    payload = {
        "official_status": "Resolved",
        "note": "Repaired pipeline valve with mobile crew.",
    }
    resp = await client.patch("/api/v1/grievances/1", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    g = resp.json()["data"]
    assert g["official_status"] == "Resolved"
    assert g["sla_left_label"] == "Met (Closed)"


@pytest.mark.asyncio
async def test_ml_auto_routes_to_correct_department(client: AsyncClient, auth_headers: dict):
    cases = [
        (
            "12 LED Streetlight Poles Dark on Hospital Road",
            "Underground cable fault leaving 12 LED street lights dark at night.",
            "LIGHT",
        ),
        (
            "Overflowing Garbage Dustbin and Missed Collection",
            "Door to door garbage collection missed for 3 days, compactor bin overflowing.",
            "SWM",
        ),
        (
            "Deep Pothole Cluster on Flyover Road",
            "Broken bitumen and deep pothole causing traffic hazard.",
            "RD",
        ),
    ]
    for title, desc, expected_dept_code in cases:
        resp = await client.post(
            "/api/v1/grievances",
            json={
                "title": title,
                "description": desc,
                "category": "Auto",
                "ward_id": 5,
                "location_label": "Ward 24 · Saheed Nagar",
                "latitude": 20.2882,
                "longitude": 85.8453,
                "priority": "High",
                "sla_window_hours": 24,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["department_code"] == expected_dept_code


@pytest.mark.asyncio
async def test_public_citizen_submit_track_and_dashboard_reflection(
    client: AsyncClient, auth_headers: dict
):
    before_ov = (await client.get("/api/v1/analytics/overview", headers=auth_headers)).json()["data"]

    submit_resp = await client.post(
        "/api/v1/grievances/public/submit",
        json={
            "title": "Sewage contaminated tap water in Nayapalli",
            "description": "Foul smelling yellow drinking water from municipal pipeline causing illness.",
            "category": "Auto",
            "ward_id": 3,
            "location_label": "Ward 16 · Nayapalli",
            "latitude": 20.2982,
            "longitude": 85.8142,
            "priority": "Critical",
            "sla_window_hours": 24,
        },
    )
    assert submit_resp.status_code == 201
    created = submit_resp.json()["data"]
    assert created["category"] in ("Water Quality", "Water Pipeline")
    assert "breach_locked" not in created

    track_resp = await client.get("/api/v1/grievances/public/track")
    assert track_resp.status_code == 200
    tracked = track_resp.json()["data"]
    assert any(item["complaint_number"] == created["complaint_number"] for item in tracked)
    assert all("breach_locked" not in item for item in tracked)

    after_ov = (await client.get("/api/v1/analytics/overview", headers=auth_headers)).json()["data"]
    assert after_ov["total_grievances"] == before_ov["total_grievances"] + 1
