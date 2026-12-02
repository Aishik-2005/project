
"""Stress Testing API router."""

import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from starlette.concurrency import run_in_threadpool

from app.api.deps import get_current_user, require_roles
from app.database.session import get_db

from app.models.governance import SlaPolicy
from app.models.user import User, UserRole

from app.schemas.common import ResponseEnvelope
from app.schemas.simulation import StressTestSuiteResponse

from app.services.stress_tester import (
    run_deterministic_stress_test,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/simulation",
    tags=["Stress Testing"],
)


@router.post(
    "/stress-test",
    response_model=ResponseEnvelope[StressTestSuiteResponse],
)
async def run_stress_test_suite(

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(
        require_roles([
            UserRole.SYSTEM_ADMIN,
            UserRole.MUNICIPAL_ADMIN,
        ])
    ),

):
    """
    Execute deterministic 10-scenario stress testing.

    This endpoint must remain simulation-only:
    - No grievance status changes.
    - No real escalation creation.
    - No SLA policy modifications.
    """

    try:

        # Fetch active SLA policies.
        result = await db.execute(
            select(SlaPolicy).where(
                SlaPolicy.is_active.is_(True)
            )
        )

        policies = result.scalars().all()

        if not policies:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No active SLA policies configured for simulation",
            )

        # Build category-to-cutoff mapping.
        cutoffs = {}

        for policy in policies:

            if policy.category in cutoffs:

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Multiple active SLA policies exist "
                        f"for category: {policy.category}"
                    ),
                )

            cutoff = float(policy.level1_risk_cutoff)

            if not 0 <= cutoff <= 100:

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Invalid SLA risk cutoff for "
                        f"category: {policy.category}"
                    ),
                )

            cutoffs[policy.category] = cutoff

        # Execute synchronous simulation outside the event loop.
        suite = await run_in_threadpool(
            run_deterministic_stress_test,
            cutoffs,
        )

        logger.info(
            "Stress test completed by user_id=%s policy_count=%s",
            current_user.id,
            len(policies),
        )

        return ResponseEnvelope(
            data=suite,
            message="10-scenario stress test completed successfully",
        )

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Stress test failed for user_id=%s",
            current_user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stress test execution failed",
        )
