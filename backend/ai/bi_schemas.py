from typing import Any, Literal

from pydantic import BaseModel, Field


# ========================================
# 1. ALLOWED ANALYTICS OPERATIONS
# ========================================

BIMetric = Literal[
    "booking_status_summary",
    "confirmed_booking_value",
    "property_listing_summary",
    "destination_booking_summary",
    "host_performance",
    "staytrust_summary",
    "unsupported"
]


# ========================================
# 2. ADMIN QUESTION REQUEST
# ========================================

class BIQuestionRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=500,
        description="Business question submitted by an administrator."
    )


# ========================================
# 3. GROQ INTENT CLASSIFICATION
# ========================================

class BIIntentResponse(BaseModel):

    metric: BIMetric

    reason: str = Field(
        max_length=300
    )


# ========================================
# 4. FINAL BI RESPONSE
# ========================================

class BIAnswerResponse(BaseModel):

    question: str

    metric: BIMetric

    title: str

    answer: str

    data: list[dict[str, Any]] = Field(
        default_factory=list
    )

    source_tables: list[str] = Field(
        default_factory=list
    )

    limitations: list[str] = Field(
        default_factory=list
    )

    read_only: bool = True