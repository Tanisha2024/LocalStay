
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import User
from backend.security import get_current_user

from backend.ai.staytrust_schemas import (
    StayTrustAnalyzeRequest,
    StayTrustAnalysisResponse,
)
from backend.ai.staytrust_service import generate_staytrust_analysis


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/admin",
    tags=["StayTrust AI"],
)


def get_db():
    """Provide a database session for this request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_admin(
    current_user: User = Depends(get_current_user),
):
    """Allow only authenticated administrators."""

    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access required.",
        )

    return current_user


@router.post(
    "/staytrust/analyze",
    response_model=StayTrustAnalysisResponse,
)
def analyze_staytrust_evidence(
    request: StayTrustAnalyzeRequest,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Run AI-assisted screening on one evidence submission."""

    try:
        return generate_staytrust_analysis(
            db=db,
            evidence_id=request.evidence_id,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

    except Exception:
        logger.exception(
            "StayTrust evidence analysis failed for evidence ID %s",
            request.evidence_id,
        )

        raise HTTPException(
            status_code=503,
            detail="StayTrust analysis is temporarily unavailable.",
        )
