
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models import User
from ..security import get_current_owner

from .host_copilot_schemas import (
    HostCopilotRequest,
    HostCopilotResponse
)

from .host_copilot_service import generate_host_copilot


logger = logging.getLogger(__name__)


# ========================================
# 1. CREATE AI ROUTER
# ========================================

router = APIRouter(
    prefix="/api/host",
    tags=["Host Copilot"]
)


# ========================================
# 2. DATABASE SESSION
# ========================================

def get_copilot_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ========================================
# 3. HOST COPILOT API
# ========================================

@router.post(
    "/copilot",
    response_model=HostCopilotResponse
)
def run_host_copilot(

    request: HostCopilotRequest,

    current_user: User = Depends(get_current_owner),

    db: Session = Depends(get_copilot_db)

):

    try:

        return generate_host_copilot(
            db=db,
            owner_id=current_user.id,
            request=request
        )

    except LookupError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "LocalStay Host Copilot failed."
        )

        raise HTTPException(
            status_code=503,
            detail="Host Copilot is temporarily unavailable."
        )
