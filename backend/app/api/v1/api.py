"""API v1 master router aggregating all domain endpoints."""
from fastapi import APIRouter
from app.api.v1.endpoints import (
    analytics,
    auth,
    duplicates,
    escalations,
    governance,
    grievances,
    predictions,
    wards_departments,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(grievances.router)
api_router.include_router(predictions.router)
api_router.include_router(escalations.router)
api_router.include_router(duplicates.router)
api_router.include_router(analytics.router)
api_router.include_router(wards_departments.router)
api_router.include_router(governance.router)
