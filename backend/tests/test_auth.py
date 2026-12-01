"""Unit tests for Authentication & RBAC."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["service"] == "CivicPredict"


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    payload = {
        "email": "admin@bscc.gov.in",
        "password": "CivicPredict@2026",
    }
    resp = await client.post("/api/v1/auth/login", json=payload)
    assert resp.status_code == 200
    res = resp.json()
    assert res["success"] is True
    assert "access_token" in res["data"]
    assert res["data"]["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_password(client: AsyncClient):
    payload = {
        "email": "admin@bscc.gov.in",
        "password": "WrongPassword123",
    }
    resp = await client.post("/api/v1/auth/login", json=payload)
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me_protected(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["email"] == "admin@bscc.gov.in"
    assert data["role"] == "System Administrator"


@pytest.mark.asyncio
async def test_login_with_phone_number(client: AsyncClient):
    payload = {
        "identifier": "9876543210",
        "password": "Demo@2026",
    }
    resp = await client.post("/api/v1/auth/login", json=payload)
    assert resp.status_code == 200
    assert "access_token" in resp.json()["data"]


@pytest.mark.asyncio
async def test_demo_login(client: AsyncClient):
    resp = await client.post("/api/v1/auth/demo")
    assert resp.status_code == 200
    assert "access_token" in resp.json()["data"]


@pytest.mark.asyncio
async def test_get_me_unauthorized(client: AsyncClient):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401
