
import logging
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .concierge_service import answer_concierge_question


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/ai",
    tags=["AI Concierge"]
)


# ========================================
# REQUEST AND RESPONSE SCHEMAS 
# ========================================

class ConciergeMessage(BaseModel):

    role: Literal["user", "assistant"]

    content: str = Field(
        min_length=1,
        max_length=1200
    )


class ConciergeRequest(BaseModel):

    question: str = Field(
        min_length=2,
        max_length=1200
    )

    history: list[ConciergeMessage] = Field(
        default_factory=list,
        max_length=10
    )


class ConciergeSource(BaseModel):

    property_name: str | None = None

    document_type: str | None = None

    room_id: int | None = None


class ConciergeResponse(BaseModel):

    answer: str

    sources: list[ConciergeSource]


# ========================================
# ASK LOCALSTAY AI CONCIERGE
# ========================================

@router.post(
    "/concierge",
    response_model=ConciergeResponse
)
def ask_concierge(request: ConciergeRequest):

    try:

        # Convert conversation messages into dictionaries.
        conversation_history = [
            message.model_dump()
            for message in request.history
        ]

        result = answer_concierge_question(
            question=request.question,
            history=conversation_history
        )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception as error:

        logger.exception(
            "LocalStay AI Concierge request failed."
        )

        raise HTTPException(
            status_code=503,
            detail="LocalStay AI Concierge is temporarily unavailable."
        ) from error

