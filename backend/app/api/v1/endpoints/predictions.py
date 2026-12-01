"""Predictions API router."""
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.prediction_duplicate import PredictionHistory
from app.models.user import User
from app.schemas.common import ResponseEnvelope
from app.schemas.grievance import ContributingFactorSchema
from app.schemas.prediction_escalation import PredictionRequest, PredictionResponse
from app.ml.sla_predictor import sla_predictor_instance

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.post("/predict", response_model=ResponseEnvelope[PredictionResponse])
async def run_prediction(
    body: PredictionRequest,
    current_user: User = Depends(get_current_user),
):
    """Run real-time ML inference for predicted breach probability, risk tier, and DPS."""
    now = datetime.now(timezone.utc)
    prob, tier, conf, dps, factors, action = sla_predictor_instance.predict(
        category=body.category,
        description=body.description,
        sla_window_hours=body.sla_window_hours,
        elapsed_hours=body.elapsed_hours,
        nearby_duplicates_count=body.nearby_duplicates_count,
    )
    factor_schemas = [ContributingFactorSchema(**f) for f in factors]

    response = PredictionResponse(
        breach_probability=prob,
        risk_tier=tier,
        confidence_pct=conf,
        dynamic_priority_score=dps,
        contributing_factors=factor_schemas,
        recommended_action=action,
        model_version="v2.4-rf-calibrated",
        predicted_at=now,
    )
    return ResponseEnvelope(data=response, message="Inference completed")


@router.get("", response_model=ResponseEnvelope[List[dict]])
async def list_predictions(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List historical prediction logs."""
    query = select(PredictionHistory).order_by(desc(PredictionHistory.predicted_at)).limit(limit)
    res = await db.execute(query)
    preds = res.scalars().all()

    items = [
        {
            "id": p.id,
            "grievance_id": p.grievance_id,
            "model_version": p.model_version,
            "breach_probability": p.breach_probability,
            "risk_tier": p.risk_tier,
            "dynamic_priority_score": p.dynamic_priority_score,
            "predicted_at": p.predicted_at,
        }
        for p in preds
    ]
    return ResponseEnvelope(data=items, message="Predictions history fetched")
