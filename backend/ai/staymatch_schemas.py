
"""
LocalStay - StayMatch AI Schemas

Defines the input, AI interpretation, property recommendation,
and final response structures for StayMatch AI.
"""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


# ========================================
# 1. GUEST SEARCH REQUEST
# ========================================

class StayMatchRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    # Natural-language description of the guest's requirements.
    query: str = Field(
        min_length=8,
        max_length=1200
    )

    # Optional explicit travel dates.
    check_in: date | None = None
    check_out: date | None = None

    # Optional guest count supplied separately.
    guests: int | None = Field(
        default=None,
        ge=1,
        le=50
    )

    # Number of recommendations to return.
    limit: int = Field(
        default=5,
        ge=1,
        le=10
    )

    @model_validator(mode="after")
    def validate_stay_dates(self):

        if (self.check_in is None) != (self.check_out is None):
            raise ValueError(
                "Both check-in and check-out dates must be provided together."
            )

        if (
            self.check_in is not None
            and self.check_out is not None
            and self.check_out <= self.check_in
        ):
            raise ValueError(
                "Check-out must be after check-in."
            )

        return self


# ========================================
# 2. AI-EXTRACTED SEARCH REQUIREMENTS
# ========================================

class StayMatchIntent(BaseModel):

    model_config = ConfigDict(extra="forbid")

    destination: str | None = None

    locality: str | None = None

    state: str | None = None

    max_budget: float | None = Field(
        default=None,
        ge=0
    )

    budget_basis: Literal[
        "per_night",
        "total_stay",
        "unspecified"
    ]

    requested_guests: int | None = Field(
        default=None,
        ge=1,
        le=50
    )

    required_amenities: list[str] = Field(
        default_factory=list
    )

    preferred_property_types: list[str] = Field(
        default_factory=list
    )

    accessibility_needs: list[str] = Field(
        default_factory=list
    )

    preferred_features: list[str] = Field(
        default_factory=list
    )

    avoid_features: list[str] = Field(
        default_factory=list
    )

    interpretation_summary: str


# ========================================
# 3. GROQ STRUCTURED OUTPUT SCHEMA
# ========================================

# Used to make Groq return predictable JSON.
# All fields are required for strict structured output.

STAY_MATCH_INTENT_JSON_SCHEMA = {

    "type": "object",

    "properties": {

        "destination": {
            "type": ["string", "null"]
        },

        "locality": {
            "type": ["string", "null"]
        },

        "state": {
            "type": ["string", "null"]
        },

        "max_budget": {
            "type": ["number", "null"]
        },

        "budget_basis": {
            "type": "string",
            "enum": [
                "per_night",
                "total_stay",
                "unspecified"
            ]
        },

        "requested_guests": {
            "type": ["integer", "null"]
        },

        "required_amenities": {
            "type": "array",
            "items": {"type": "string"}
        },

        "preferred_property_types": {
            "type": "array",
            "items": {"type": "string"}
        },

        "accessibility_needs": {
            "type": "array",
            "items": {"type": "string"}
        },

        "preferred_features": {
            "type": "array",
            "items": {"type": "string"}
        },

        "avoid_features": {
            "type": "array",
            "items": {"type": "string"}
        },

        "interpretation_summary": {
            "type": "string"
        }

    },

    "required": [
        "destination",
        "locality",
        "state",
        "max_budget",
        "budget_basis",
        "requested_guests",
        "required_amenities",
        "preferred_property_types",
        "accessibility_needs",
        "preferred_features",
        "avoid_features",
        "interpretation_summary"
    ],

    "additionalProperties": False

}


# ========================================
# 4. INDIVIDUAL PROPERTY RECOMMENDATION
# ========================================

class StayMatchPropertyResult(BaseModel):

    property_id: int

    slug: str

    name: str

    city: str

    state: str

    locality: str

    property_type: str

    description: str

    image_url: str | None

    base_nightly_rate: Decimal

    min_room_nightly_rate: Decimal | None
    recommended_room_id: int | None = None

    recommended_room_name: str | None = None

    recommended_room_nightly_rate: Decimal | None = None

    accommodation_subtotal: Decimal | None = None

    cleaning_fee: Decimal | None = None

    platform_fee: Decimal | None = None

    amenities: list[str]

    match_score: float = Field(
        ge=0,
        le=100
    )

    matching_reasons: list[str]

    available_room_count: int | None = None

    estimated_total_price: Decimal | None = None


# ========================================
# 5. FINAL STAYMATCH RESPONSE
# ========================================

class StayMatchResponse(BaseModel):

    query: str

    interpreted_intent: StayMatchIntent

    results: list[StayMatchPropertyResult]

    total_results: int

    availability_checked: bool

    message: str
