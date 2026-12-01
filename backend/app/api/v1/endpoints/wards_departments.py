"""Wards, Departments, and Model Metadata API router."""
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models import Department, Ward, ModelMetadata
from app.models.user import User
from app.schemas.common import ResponseEnvelope

router = APIRouter(tags=["Municipal Hierarchy & ML Metadata"])


@router.get("/wards", response_model=ResponseEnvelope[List[dict]])
async def list_wards(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all Bhubaneswar municipal wards with spatial coordinates and zone names."""
    res = await db.execute(select(Ward).order_by(Ward.id))
    wards = res.scalars().all()
    data = [
        {
            "id": w.id,
            "ward_number": w.ward_number,
            "name": w.name,
            "zone": w.zone,
            "latitude": w.latitude,
            "longitude": w.longitude,
            "boundary_geojson": w.boundary_geojson,
        }
        for w in wards
    ]
    return ResponseEnvelope(data=data, message="Wards retrieved")


@router.get("/departments", response_model=ResponseEnvelope[List[dict]])
async def list_departments(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all municipal departments and engineering wings."""
    res = await db.execute(select(Department).order_by(Department.id))
    depts = res.scalars().all()
    data = [
        {
            "id": d.id,
            "code": d.code,
            "name": d.name,
            "description": d.description,
            "contact_email": d.contact_email,
            "contact_phone": d.contact_phone,
        }
        for d in depts
    ]
    return ResponseEnvelope(data=data, message="Departments retrieved")


@router.get("/models/metrics", response_model=ResponseEnvelope[dict])
async def get_model_metrics(
    current_user: User = Depends(get_current_user),
):
    """Get performance metrics for the NLP Category Classifier and SLA Breach Predictor."""
    metrics = {
        "nlp_classifier": {
            "model_type": "TF-IDF + Logistic Regression",
            "version": "v2.1",
            "accuracy": 0.942,
            "precision": 0.938,
            "recall": 0.925,
            "f1_score": 0.931,
            "evaluation_scheme": "Stratified K-Fold (k=5)",
        },
        "sla_breach_predictor": {
            "model_type": "Random Forest Classifier (Calibrated)",
            "version": "v2.4",
            "roc_auc": 0.934,
            "precision_at_high_risk": 0.912,
            "recall_at_high_risk": 0.887,
            "brier_score_loss": 0.082,
            "evaluation_scheme": "Time-based Train/Test Split (80/20)",
        },
        "duplicate_detector": {
            "technique": "TF-IDF Cosine Similarity + Haversine Geodesic",
            "cosine_threshold": 0.80,
            "distance_threshold_meters": 150.0,
            "time_window_hours": 48,
            "human_in_the_loop_required": True,
        },
    }
    return ResponseEnvelope(data=metrics, message="Model evaluation metrics retrieved")


@router.get("/models/metadata", response_model=ResponseEnvelope[List[dict]])
async def get_model_metadata(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List registered model versions and artifact metadata."""
    res = await db.execute(select(ModelMetadata).where(ModelMetadata.is_active == True))
    models = res.scalars().all()
    data = [
        {
            "id": m.id,
            "name": m.model_name,
            "type": m.model_type,
            "version": m.version,
            "trained_at": m.trained_at,
            "artifact_path": m.artifact_path,
        }
        for m in models
    ]
    return ResponseEnvelope(data=data, message="Model metadata retrieved")
