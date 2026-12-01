import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import User
from backend.security import get_current_user

from backend.ai.bi_schemas import (
    BIQuestionRequest,
    BIAnswerResponse,
)

from backend.ai.bi_service import answer_bi_question


logger = logging.getLogger(__name__)


# ========================================
# 1. ROUTER CONFIGURATION
# ========================================

router = APIRouter(
    prefix="/api/admin",
    tags=["Business Intelligence AI"],
)


# ========================================
# 2. DATABASE SESSION
# ========================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ========================================
# 3. ADMIN AUTHENTICATION
# ========================================

def get_current_admin(
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Administrator access required.",
        )

    return current_user


# ========================================
# 4. BUSINESS INTELLIGENCE ENDPOINT
# ========================================

@router.post(
    "/bi/ask",
    response_model=BIAnswerResponse,
)
def ask_business_intelligence(
    request: BIQuestionRequest,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Answer an administrator's business question
    using approved read-only database analytics.
    """

    try:

        return answer_bi_question(
            db=db,
            question=request.question.strip(),
        )

    except Exception:

        logger.exception(
            "Business Intelligence request failed."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Business Intelligence is temporarily unavailable. "
                "Please try again."
            ),
        )