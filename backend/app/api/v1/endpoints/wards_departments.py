
"""Wards, Departments, and Model Metadata API router."""

import logging

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db

from app.models import Department, Ward, ModelMetadata
from app.models.user import User

from app.schemas.common import ResponseEnvelope


logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Municipal Hierarchy & ML Metadata"]
)


# --------------------------------------------------
# RESPONSE SCHEMAS
# --------------------------------------------------

class WardRead(BaseModel):
    id: int
    ward_number: int
    name: str
    zone: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    boundary_geojson: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)


class DepartmentRead(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ModelMetadataRead(BaseModel):
    id: int
    name: str
    type: str
    version: str
    trained_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ModelMetricsAvailability(BaseModel):
    available: bool
    message: str
    metrics_source: Optional[str] = None


# --------------------------------------------------
# WARDS
# --------------------------------------------------

@router.get(
    "/wards",
    response_model=ResponseEnvelope[List[WardRead]],
)
async def list_wards(
    zone: Optional[str] = Query(None, max_length=100),

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """List municipal wards and their public spatial information."""

    query = select(Ward)

    if zone:
        query = query.where(Ward.zone == zone)

    query = query.order_by(Ward.ward_number, Ward.id)

    result = await db.execute(query)

    wards = result.scalars().all()

    return ResponseEnvelope(
        data=[
            WardRead.model_validate(ward)
            for ward in wards
        ],
        message="Wards retrieved successfully",
    )


# --------------------------------------------------
# DEPARTMENTS
# --------------------------------------------------

@router.get(
    "/departments",
    response_model=ResponseEnvelope[List[DepartmentRead]],
)
async def list_departments(
    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """List municipal departments."""

    query = select(Department).order_by(
        Department.name,
        Department.id,
    )

    result = await db.execute(query)

    departments = result.scalars().all()

    return ResponseEnvelope(
        data=[
            DepartmentRead.model_validate(department)
            for department in departments
        ],
        message="Departments retrieved successfully",
    )


# --------------------------------------------------
# MODEL METRICS
# --------------------------------------------------

@router.get(
    "/models/metrics",
    response_model=ResponseEnvelope[ModelMetricsAvailability],
)
async def get_model_metrics(
    current_user: User = Depends(get_current_user),
):
    """
    Report whether verified evaluation metrics are available.

    Replace this placeholder with metrics loaded from a
    verified model evaluation registry or database table.
    """

    return ResponseEnvelope(
        data=ModelMetricsAvailability(
            available=False,
            message=(
                "Verified evaluation metrics are not currently "
                "available through the model registry."
            ),
            metrics_source=None,
        ),
        message="Model metrics availability retrieved",
    )


# --------------------------------------------------
# MODEL METADATA
# --------------------------------------------------

@router.get(
    "/models/metadata",
    response_model=ResponseEnvelope[List[ModelMetadataRead]],
)
async def get_model_metadata(
    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """List active registered ML model versions."""

    query = (
        select(ModelMetadata)
        .where(ModelMetadata.is_active.is_(True))
        .order_by(
            ModelMetadata.model_name,
            ModelMetadata.trained_at.desc(),
        )
    )

    result = await db.execute(query)

    models = result.scalars().all()

    return ResponseEnvelope(
        data=[
            ModelMetadataRead(
                id=model.id,
                name=model.model_name,
                type=model.model_type,
                version=model.version,
                trained_at=model.trained_at,
            )
            for model in models
        ],
        message="Model metadata retrieved successfully",
    )
