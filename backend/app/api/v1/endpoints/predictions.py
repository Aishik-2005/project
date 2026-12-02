
"""Predictions API router."""

import logging

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.database.session import get_db

from app.models.prediction_duplicate import PredictionHistory
from app.models.user import User, UserRole

from app.schemas.common import (
    PaginatedResponse,
    ResponseEnvelope,
)

from app.schemas.grievance import ContributingFactorSchema
from app.schemas.prediction_escalation import (
    PredictionRequest,
    PredictionResponse,
)

from app.ml.preprocessor import extract_severity_score
from app.ml.sla_predictor import sla_predictor_instance


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/predictions",
    tags=["Predictions"],
)

# Keep this synchronized with the deployed model artifact.
MODEL_VERSION = "v2.4-rf-calibrated"


class PredictionHistoryRead(BaseModel):
    """Public representation of a stored prediction."""

    id: int
    grievance_id: int
    model_version: str
    breach_probability: float
    risk_tier: str
    dynamic_priority_score: float
    predicted_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# REAL-TIME ML PREDICTION
# --------------------------------------------------

@router.post(
    "/predict",
    response_model=ResponseEnvelope[PredictionResponse],
)
async def run_prediction(
    body: PredictionRequest,
    current_user: User = Depends(get_current_user),
):
    """Predict SLA breach probability, risk tier and DPS."""

    now = datetime.now(timezone.utc)

    try:
        prob, tier, conf, dps, factors, action = (
            sla_predictor_instance.predict(
                category=body.category,
                description=body.description,
                sla_window_hours=body.sla_window_hours,
                elapsed_hours=body.elapsed_hours,
                nearby_duplicates_count=body.nearby_duplicates_count,
            )
        )

        severity_score = round(
            extract_severity_score(body.description),
            2,
        )

        if severity_score >= 0.75:
            severity_label = "Critical"
        elif severity_score >= 0.50:
            severity_label = "High"
        elif severity_score >= 0.25:
            severity_label = "Moderate"
        else:
            severity_label = "Low"

        factor_schemas = [
            ContributingFactorSchema(**factor)
            for factor in factors
        ]

        response = PredictionResponse(
            breach_probability=prob,
            risk_tier=tier,
            confidence_pct=conf,
            dynamic_priority_score=dps,
            severity_score=severity_score,
            severity_label=severity_label,
            contributing_factors=factor_schemas,
            recommended_action=action,
            model_version=MODEL_VERSION,
            predicted_at=now,
        )

        return ResponseEnvelope(
            data=response,
            message="Prediction completed successfully",
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "ML prediction failed for user_id=%s",
            current_user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Prediction service is temporarily unavailable",
        )


# --------------------------------------------------
# PREDICTION HISTORY
# --------------------------------------------------

@router.get(
    "",
    response_model=ResponseEnvelope[
        PaginatedResponse[PredictionHistoryRead]
    ],
)
async def list_predictions(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(
        require_roles([
            UserRole.SYSTEM_ADMIN,
            UserRole.MUNICIPAL_ADMIN,
        ])
    ),
):
    """Retrieve paginated prediction history for administrators."""

    count_query = select(
        func.count(PredictionHistory.id)
    )

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = (
        select(PredictionHistory)
        .order_by(desc(PredictionHistory.predicted_at))
        .offset((page - 1) * size)
        .limit(size)
    )

    result = await db.execute(query)
    predictions = result.scalars().all()

    items = [
        PredictionHistoryRead.model_validate(prediction)
        for prediction in predictions
    ]

    return ResponseEnvelope(
        data=PaginatedResponse(
            items=items,
            total=total,
            page=page,
            size=size,
            pages=max(1, (total + size - 1) // size),
        ),
        message="Prediction history retrieved successfully",
    )
