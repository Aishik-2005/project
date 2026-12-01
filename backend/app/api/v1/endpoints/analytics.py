"""Analytics API router."""
import time
from typing import Any, Dict, List, Tuple
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.duplicate_analytics import (
    DepartmentAnalyticsItem,
    ExecutiveMetrics,
    WardAnalyticsItem,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])

_CACHE_TTL_SECONDS = 15.0
_ANALYTICS_CACHE: Dict[str, Tuple[float, Any]] = {}


def invalidate_analytics_cache() -> None:
    """Clear cached analytics responses after grievance mutations."""
    _ANALYTICS_CACHE.clear()


def _get_cached(key: str) -> Any | None:
    entry = _ANALYTICS_CACHE.get(key)
    if entry and (time.monotonic() - entry[0]) < _CACHE_TTL_SECONDS:
        return entry[1]
    return None


def _set_cached(key: str, value: Any) -> Any:
    _ANALYTICS_CACHE[key] = (time.monotonic(), value)
    return value


@router.get("/overview", response_model=ResponseEnvelope[ExecutiveMetrics])
async def get_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve top-level executive municipal dashboard KPIs."""
    cached = _get_cached("overview")
    if cached is not None:
        return ResponseEnvelope(data=cached, message="Overview metrics retrieved")
    metrics = _set_cached("overview", await AnalyticsService.get_executive_overview(db))
    return ResponseEnvelope(data=metrics, message="Overview metrics retrieved")


@router.get("/departments", response_model=ResponseEnvelope[List[DepartmentAnalyticsItem]])
async def get_departments_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve workload, active backlogs, and SLA compliance per municipal department."""
    cached = _get_cached("departments")
    if cached is not None:
        return ResponseEnvelope(data=cached, message="Department analytics retrieved")
    items = _set_cached("departments", await AnalyticsService.get_department_analytics(db))
    return ResponseEnvelope(data=items, message="Department analytics retrieved")


@router.get("/wards", response_model=ResponseEnvelope[List[WardAnalyticsItem]])
async def get_wards_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve geospatial ward loads, high-risk counts, and coordinates for MapLibre GIS."""
    cached = _get_cached("wards")
    if cached is not None:
        return ResponseEnvelope(data=cached, message="Ward analytics retrieved")
    items = _set_cached("wards", await AnalyticsService.get_ward_analytics(db))
    return ResponseEnvelope(data=items, message="Ward analytics retrieved")
