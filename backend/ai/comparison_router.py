import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import SessionLocal

from .comparison_schemas import (
    ComparisonRequest,
    ComparisonResponse
)

from .comparison_service import compare_properties


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/ai",
    tags=["AI Property Comparison"]
)


# ========================================
# DATABASE SESSION
# ========================================

def get_comparison_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ========================================
# COMPARE LOCALSTAY PROPERTIES
# ========================================

@router.post(
    "/compare",
    response_model=ComparisonResponse
)
def compare_localstay_properties(
    request: ComparisonRequest,
    db: Session = Depends(get_comparison_db)
):

    try:

        return compare_properties(
            db=db,
            request=request
        )

    except LookupError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception as error:

        logger.exception(
            "LocalStay property comparison failed."
        )

        raise HTTPException(
            status_code=503,
            detail="Property comparison is temporarily unavailable."
        ) from error