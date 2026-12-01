
from typing import Literal

from pydantic import BaseModel, Field


class SmartPriceRequest(BaseModel):
    """Input sent by a host to request pricing insights."""

    property_slug: str = Field(
        min_length=1,
        max_length=100,
        description="Slug of the host's property",
    )


class SmartPriceComparable(BaseModel):
    """Details of a similar approved property used for comparison."""

    property_name: str
    city: str
    property_type: str
    nightly_rate: float = Field(gt=0)
    max_guests: int = Field(ge=1)
    bedrooms: int = Field(ge=0)


class SmartPriceResponse(BaseModel):
    """Pricing insights returned to the host."""

    property_slug: str
    property_name: str

    currency: Literal["INR"] = "INR"

    # Current property pricing
    current_nightly_rate: float = Field(ge=0)
    cleaning_fee: float = Field(ge=0)
    platform_fee: float = Field(ge=0)

    # Comparable listing information
    pricing_status: Literal["available", "insufficient_data"]
    comparable_count: int = Field(ge=0)
    comparables: list[SmartPriceComparable] = Field(default_factory=list)
    comparison_scope:Literal[
        "same_city_same_type",
        "same_state_same_type",
        "same_state_all_types",
        'none',
    ]
    same_type_comparable_count:int=Field(ge=0)
    # Summary of comparable nightly rates
    market_min_rate: float | None = None
    market_median_rate: float | None = None
    market_max_rate: float | None = None

    # Suggested nightly price range
    suggested_min_rate: float | None = None
    suggested_max_rate: float | None = None

    # Explanation and data limitations
    explanation: str
    limitations: list[str] = Field(default_factory=list)
