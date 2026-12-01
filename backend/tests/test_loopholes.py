"""Unit tests for Security/Accountability Loophole Fixes:
1. Terminal state lock (non-privileged officer cannot reopen/mutate Resolved grievance)
2. Breach-lock enforcement & Supervisor unlock
3. Citizen resolution confirmation & dispute auto-reopen
4. Department/Ward RBAC scoping on list_grievances
"""
import pytest
from httpx import AsyncClient
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_terminal_state_locked_for_department_officer(client: AsyncClient, auth_headers: dict):
    # Admin resolves grievance 1
    res = await client.patch(
        "/api/v1/grievances/1",
        json={"official_status": "Resolved", "note": "Closed by admin"},
        headers=auth_headers,
    )
    assert res.status_code == 200

    # Department officer (user 3, not admin/supervisor) tries to mutate resolved grievance 1
    dept_token = create_access_token(subject="3", role="Department Officer", department_id=1)
    dept_headers = {"Authorization": f"Bearer {dept_token}"}
    denied = await client.patch(
        "/api/v1/grievances/1",
        json={"official_status": "In Progress", "note": "Attempted tamper"},
        headers=dept_headers,
    )
    assert denied.status_code == 403
    assert "Terminal state locked" in denied.json()["detail"]


@pytest.mark.asyncio
async def test_breach_lock_and_supervisor_unlock(client: AsyncClient, auth_headers: dict):
    # Grievance 2 in seed_data is overdue (-4h)
    dept_token = create_access_token(subject="3", role="Department Officer", department_id=1)
    dept_headers = {"Authorization": f"Bearer {dept_token}"}

    # Department officer is blocked by breach-lock
    blocked = await client.patch(
        "/api/v1/grievances/2",
        json={"official_status": "Resolved", "note": "Trying to close overdue ticket"},
        headers=dept_headers,
    )
    assert blocked.status_code == 403
    assert "Breach-locked" in blocked.json()["detail"]

    # Admin/Supervisor unlocks grievance 2
    unlock = await client.post(
        "/api/v1/grievances/2/unlock",
        json={"note": "Supervisor verified emergency tanker dispatch"},
        headers=auth_headers,
    )
    assert unlock.status_code == 200
    assert unlock.json()["data"]["supervisor_unlocked"] is True

    # Now department officer can update grievance 2
    ok = await client.patch(
        "/api/v1/grievances/2",
        json={"official_status": "Resolved", "note": "Closed after supervisor unlock"},
        headers=dept_headers,
    )
    assert ok.status_code == 200
    assert ok.json()["data"]["official_status"] == "Resolved"


@pytest.mark.asyncio
async def test_citizen_dispute_reopens_resolved_grievance(client: AsyncClient, auth_headers: dict):
    # Resolve grievance 1
    await client.patch(
        "/api/v1/grievances/1",
        json={"official_status": "Resolved", "note": "Marked resolved"},
        headers=auth_headers,
    )

    # Citizen disputes resolution via public feedback endpoint
    dispute = await client.post(
        "/api/v1/grievances/1/citizen-feedback",
        json={"confirmed_resolved": False, "comment": "Water pipe is still leaking"},
    )
    assert dispute.status_code == 200
    data = dispute.json()["data"]
    assert data["citizen_confirmed_resolved"] is False
    assert data["official_status"] == "Escalated"


@pytest.mark.asyncio
async def test_ward_officer_scoped_to_assigned_ward(client: AsyncClient):
    # Login as seeded Ward Officer (assigned to Ward 24, id=5)
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"identifier": "ward.officer@bscc.gov.in", "password": "CivicPredict@2026"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["data"]["access_token"]
    ward_headers = {"Authorization": f"Bearer {token}"}

    resp = await client.get("/api/v1/grievances", headers=ward_headers)
    assert resp.status_code == 200
    items = resp.json()["data"]["items"]
    assert len(items) >= 1
    assert all(g["ward_id"] == 5 for g in items)
