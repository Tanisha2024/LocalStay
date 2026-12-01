from pydantic import BaseModel, Field, field_validator


# ========================================
# COMPARISON REQUEST
# ========================================

class ComparisonRequest(BaseModel):

    property_slugs: list[str] = Field(
        min_length=2,
        max_length=3,
        description="Select two or three approved properties."
    )

    preferences: str | None = Field(
        default=None,
        max_length=1000,
        description="Guest preferences for the recommendation."
    )

    @field_validator("property_slugs")
    @classmethod
    def validate_unique_properties(cls, values):

        cleaned = [value.strip() for value in values]

        if any(not value for value in cleaned):
            raise ValueError("Property slugs cannot be empty.")

        if len(set(cleaned)) != len(cleaned):
            raise ValueError("Please select different properties.")

        return cleaned


# ========================================
# ROOM COMPARISON DATA
# ========================================

class ComparisonRoom(BaseModel):

    room_name: str
    room_type: str

    max_guests: int

    nightly_rate: str
    cleaning_fee: str
    platform_fee: str


# ========================================
# PROPERTY COMPARISON DATA
# ========================================

class ComparisonProperty(BaseModel):

    slug: str
    name: str

    location: str
    property_type: str
    description: str

    image_url: str | None = None

    property_price_per_night: str
    cleaning_fee: str
    platform_fee: str

    max_guests: int

    bedrooms: int
    bathrooms: int

    amenities: list[str]

    cancellation_policy: str

    check_in_time: str
    check_out_time: str

    accessibility: dict[str, str]

    active_room_count: int

    active_rooms: list[ComparisonRoom]


# ========================================
# COMPARISON RESPONSE
# ========================================

class ComparisonResponse(BaseModel):

    analysis: str

    preferences: str | None

    properties: list[ComparisonProperty]