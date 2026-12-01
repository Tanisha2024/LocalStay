
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# ========================================
# HOST COPILOT REQUEST
# ========================================

class HostCopilotRequest(BaseModel):

    property_slug: str = Field(
        min_length=1,
        max_length=200
    )

    task: Literal[
        "title",
        "description",
        "highlights",
        "listing_check",
        "guest_reply"
    ]

    guest_message: str | None = Field(
        default=None,
        max_length=2000
    )

    tone: Literal[
        "friendly",
        "professional",
        "warm"
    ] = "friendly"

    @field_validator("property_slug")
    @classmethod
    def clean_property_slug(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Property slug cannot be empty.")

        return value

    @field_validator("guest_message")
    @classmethod
    def clean_guest_message(cls, value):

        if value is not None:
            value = value.strip()

            if not value:
                return None

        return value


# ========================================
# HOST COPILOT RESPONSE
# ========================================

class HostCopilotResponse(BaseModel):

    property_slug: str

    property_name: str

    task: str

    result: str | None = None

    missing_information: list[str] = Field(
        default_factory=list
    )
