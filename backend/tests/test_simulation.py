"""Integration test for deterministic 10-scenario stress testing."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_deterministic_10_scenario_stress_test(client: AsyncClient, auth_headers: dict):
    resp = await client.post("/api/v1/simulation/stress-test", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total_scenarios"] == 10
    assert len(data["results"]) == 10
    assert data["escalated_count"] >= 1
    for item in data["results"]:
        assert item["scenario_id"].startswith("SCN-")
        assert 0.0 <= item["breach_probability"] <= 100.0
        assert item["identified_weakness"]
