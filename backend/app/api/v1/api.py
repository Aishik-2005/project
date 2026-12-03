
"""API v1 master router aggregating all domain endpoints."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    analytics,
    auth,
    duplicates,
    escalations,
    governance,
    grievances,
    knowledge,
    predictions,
    simulation,
    wards_departments,
)


api_router = APIRouter()


# Authentication and identity
api_router.include_router(auth.router)


# Core grievance management
api_router.include_router(grievances.router)


# ML and intelligent processing
api_router.include_router(predictions.router)


# Operational management
api_router.include_router(escalations.router)
api_router.include_router(duplicates.router)


# Analytics and governance
api_router.include_router(analytics.router)
api_router.include_router(governance.router)


# Municipal hierarchy
api_router.include_router(wards_departments.router)


# Simulation and system evaluation
api_router.include_router(simulation.router)


# Municipal Knowledge Intelligence (RAG)
api_router.include_router(knowledge.router)
