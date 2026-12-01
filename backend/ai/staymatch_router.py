
"""
LocalStay - StayMatch AI API Router

Connects natural-language AI intent extraction
with the LocalStay property database.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import SessionLocal

from backend.ai.staymatch_schemas import (
    StayMatchRequest,
    StayMatchResponse
)

from backend.ai.staymatch_service import (
    extract_staymatch_intent
)

from backend.ai.staymatch_search import (
    search_staymatch_properties
)


# ========================================
# 1. CREATE API ROUTER
# ========================================

router = APIRouter(
    prefix="/api/ai",
    tags=["LocalStay AI"]
)


# ========================================
# 2. DATABASE SESSION
# ========================================

def get_ai_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ========================================
# 3. STAYMATCH AI ENDPOINT
# ========================================

@router.post(
    "/staymatch",
    response_model=StayMatchResponse
)
def staymatch_search(

    request: StayMatchRequest,

    db: Session = Depends(get_ai_db)

):

    # ------------------------------------
    # STEP 1: Extract guest requirements.
    # ------------------------------------

    try:

        intent = extract_staymatch_intent(
            query=request.query,
            guests=request.guests
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail=(
                "StayMatch AI is temporarily unavailable. "
                "Please try again."
            )
        )

    # ------------------------------------
    # STEP 2: Validate and search database.
    # ------------------------------------

    try:

        recommendations = search_staymatch_properties(
            db=db,
            request=request,
            intent=intent
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    # ------------------------------------
    # STEP 3: Prepare the final response.
    # ------------------------------------

    if recommendations:

        message = (
            f"Found {len(recommendations)} matching "
            "approved LocalStay properties."
        )

    else:

        message = (
            "No properties matched all your required "
            "filters. Try adjusting your preferences."
        )

    availability_checked = (
        request.check_in is not None
        and request.check_out is not None
    )

    return StayMatchResponse(

        query=request.query,

        interpreted_intent=intent,

        results=recommendations,

        total_results=len(recommendations),

        availability_checked=availability_checked,

        message=message

    )
