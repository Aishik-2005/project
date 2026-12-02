
"""Production-ready Analytics API router."""

import asyncio
import logging
import time

from typing import Any, Dict, List, Tuple

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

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


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"]
)

# Cache configuration
_CACHE_TTL_SECONDS = 15.0

_ANALYTICS_CACHE: Dict[str, Tuple[float, Any]] = {}

_CACHE_LOCKS: Dict[str, asyncio.Lock] = {}


def _get_lock(key: str) -> asyncio.Lock:
    if key not in _CACHE_LOCKS:
        _CACHE_LOCKS[key] = asyncio.Lock()

    return _CACHE_LOCKS[key]


def invalidate_analytics_cache() -> None:
    """Invalidate analytics cache after grievance mutations."""

    _ANALYTICS_CACHE.clear()


def _get_cached(key: str) -> Any | None:

    entry = _ANALYTICS_CACHE.get(key)

    if entry is None:
        return None

    timestamp, value = entry

    if time.monotonic() - timestamp < _CACHE_TTL_SECONDS:
        return value

    _ANALYTICS_CACHE.pop(key, None)

    return None


def _set_cached(key: str, value: Any) -> Any:

    _ANALYTICS_CACHE[key] = (
        time.monotonic(),
        value
    )

    return value


async def _get_or_create(
    key: str,
    fetch_function
):

    cached = _get_cached(key)

    if cached is not None:
        return cached

    async with _get_lock(key):

        # Check again after acquiring lock
        cached = _get_cached(key)

        if cached is not None:
            return cached

        try:
            result = await fetch_function()

            return _set_cached(key, result)

        except SQLAlchemyError:

            logger.exception(
                "Database error while fetching analytics: %s",
                key
            )

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Analytics service temporarily unavailable"
            )


@router.get(
    "/overview",
    response_model=ResponseEnvelope[ExecutiveMetrics]
)
async def get_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    """Retrieve executive municipal dashboard KPIs."""

    metrics = await _get_or_create(
        "overview",
        lambda: AnalyticsService.get_executive_overview(db)
    )

    return ResponseEnvelope(
        data=metrics,
        message="Overview metrics retrieved"
    )


@router.get(
    "/departments",
    response_model=ResponseEnvelope[List[DepartmentAnalyticsItem]]
)
async def get_departments_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    """Retrieve municipal department analytics."""

    items = await _get_or_create(
        "departments",
        lambda: AnalyticsService.get_department_analytics(db)
    )

    return ResponseEnvelope(
        data=items,
        message="Department analytics retrieved"
    )


@router.get(
    "/wards",
    response_model=ResponseEnvelope[List[WardAnalyticsItem]]
)
async def get_wards_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    """Retrieve ward-level GIS analytics."""

    items = await _get_or_create(
        "wards",
        lambda: AnalyticsService.get_ward_analytics(db)
    )

    return ResponseEnvelope(
        data=items,
        message="Ward analytics retrieved"
    )
