
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.security import get_current_owner

from backend.ai.smartprice_schemas import (
    SmartPriceRequest,
    SmartPriceResponse,
)
from backend.ai.smartprice_service import generate_smartprice_insights


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/host",
    tags=["SmartPrice AI"],
)


def get_db():
    """Provide a database session for this request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post(
    "/smartprice",
    response_model=SmartPriceResponse,
)
def get_smartprice_insights(
    request: SmartPriceRequest,
    db: Session = Depends(get_db),
    current_owner=Depends(get_current_owner),
):
    """Generate pricing insights for the logged-in host's property."""

    try:
        return generate_smartprice_insights(
            db=db,
            owner_id=current_owner.id,
            request=request,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

    except Exception:
        logger.exception("SmartPrice analysis failed")

        raise HTTPException(
            status_code=503,
            detail="SmartPrice analysis is temporarily unavailable.",
        )
