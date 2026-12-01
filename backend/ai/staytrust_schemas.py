
from typing import Literal

from pydantic import BaseModel, Field


EvidenceCategory = Literal[
    "owner_identity",
    "contact",
    "address",
    "property_photo",
]


class StayTrustAnalyzeRequest(BaseModel):
    """Admin request to analyse one submitted evidence file."""

    evidence_id: int = Field(gt=0)


class StayTrustIssue(BaseModel):
    """An issue detected during evidence analysis."""

    code: str
    severity: Literal["info", "warning", "high"]
    message: str


class StayTrustAnalysisResponse(BaseModel):
    """AI-assisted evidence review findings."""

    evidence_id: int
    property_id: int
    property_name: str

    uploaded_category: EvidenceCategory

    suggested_category: EvidenceCategory | None = None

    category_assessment: Literal[
        "matches",
        "possible_mismatch",
        "uncertain",
        "not_assessable",
    ]

    readability_status: Literal[
        "readable",
        "low_quality",
        "scanned_or_no_text",
        "unreadable",
        "not_assessable",
    ]

    duplicate_evidence_ids: list[int] = Field(
        default_factory=list
    )

    missing_categories: list[EvidenceCategory] = Field(
        default_factory=list
    )

    inconsistency_flags: list[str] = Field(
        default_factory=list
    )

    issues: list[StayTrustIssue] = Field(
        default_factory=list
    )

    manual_review_required: bool = True

    summary: str
