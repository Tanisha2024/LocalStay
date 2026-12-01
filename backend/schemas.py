from decimal import Decimal
from pydantic import BaseModel, ConfigDict,Field 
from datetime import date,datetime,time 
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AmenityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class PropertyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    city: str
    state: str
    locality: str
    property_type: str
    description: str
    price_per_night: Decimal
    cleaning_fee: Decimal
    platform_fee: Decimal
    max_guests: int
    bedrooms: int
    bathrooms: int
    image_url: str | None
    listing_status: str
    is_active: bool
    amenities: list[AmenityResponse]



class BookingResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_reference: str
    property_id: int
    room_id: int | None

    check_in: date
    check_out: date
    guest_count: int
    nights: int

    nightly_rate: Decimal
    cleaning_fee: Decimal
    platform_fee: Decimal
    total_amount: Decimal

    status: str
    created_at: datetime

# ========================================
# CREATE ROOM SCHEMA
# ========================================

class RoomCreate(BaseModel):

    room_name: str = Field(
        min_length=2,
        max_length=100
    )

    room_type: str = Field(
        min_length=2,
        max_length=60
    )

    max_guests: int = Field(
        ge=1,
        le=50
    )

    nightly_rate: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    cleaning_fee: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    platform_fee: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2
    )
class PropertyCreate(BaseModel):
    name: str = Field(min_length=3, max_length=200)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    locality: str = Field(min_length=2, max_length=150)

    property_type: Literal[
        "Apartment",
    "Boutique Stay",
    "Cabin",
    "Cottage",
    "Guesthouse",
    "Homestay",
    "Houseboat",
    "Resort",
    "Villa"
]
    
    description: str = Field(min_length=20)

    price_per_night: Decimal = Field(
        gt=0, max_digits=10, decimal_places=2
    )
    cleaning_fee: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=10, decimal_places=2
    )
    platform_fee: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=10, decimal_places=2
    )

    max_guests: int = Field(ge=1, le=50)
    bedrooms: int = Field(ge=0, le=50)
    bathrooms: int = Field(ge=0, le=50)

    check_in_time: time = time(15, 0)
    check_out_time: time = time(11, 0)
    cancellation_policy: Literal[
        "flexible",
    "moderate",
    "strict"
] = "moderate"
    

    image_url: str | None = Field(default=None, max_length=1000)

    amenity_ids: list[int] = Field(default_factory=list)

    step_free_entrance: Literal["yes", "no", "unknown"] = "unknown"
    lift_available: Literal["yes", "no", "unknown"] = "unknown"
    wheelchair_accessible_room: Literal["yes", "no", "unknown"] = "unknown"
    accessible_bathroom: Literal["yes", "no", "unknown"] = "unknown"
    accessible_parking: Literal["yes", "no", "unknown"] = "unknown"
# ========================================
# UPDATE ROOM SCHEMA
# ========================================

class RoomUpdate(BaseModel):

    room_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    room_type: str | None = Field(
        default=None,
        min_length=2,
        max_length=60
    )

    max_guests: int | None = Field(
        default=None,
        ge=1,
        le=50
    )

    nightly_rate: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    cleaning_fee: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    platform_fee: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    is_active: bool | None = None


# ========================================
# ROOM RESPONSE SCHEMA
# ========================================

class RoomResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    property_id: int
    room_name: str
    room_type: str
    max_guests: int

    nightly_rate: Decimal
    cleaning_fee: Decimal
    platform_fee: Decimal

    is_active: bool


# ========================================
# USER REGISTRATION SCHEMA
# ========================================

class UserRegister(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    email: str = Field(
        min_length=5,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    password: str = Field(
        min_length=8,
        max_length=128
    )

    role: Literal["guest", "owner"] = "guest"


# ========================================
# USER LOGIN SCHEMA
# ========================================

class UserLogin(BaseModel):

    email: str = Field(
        min_length=5,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    password: str = Field(
        min_length=8,
        max_length=128
    )


# ========================================
# PUBLIC USER RESPONSE
# ========================================

class UserResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


# ========================================
# JWT TOKEN RESPONSE
# ========================================

class TokenResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"

    expires_in: int

    user: UserResponse
# ========================================
# BOOKING REQUEST SCHEMA
# ========================================

class BookingCreate(BaseModel):

    property_slug: str = Field(
        min_length=1,
        max_length=100
    )

    room_id: int = Field(gt=0)

    guest_name: str = Field(
        min_length=2,
        max_length=150
    )

    guest_email: str = Field(
        min_length=5,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    check_in: date
    check_out: date

    guest_count: int = Field(
        ge=1,
        le=50
    )


from typing import Literal

# ========================================
# HOST BOOKING STATUS UPDATE
# ========================================

class BookingStatusUpdate(BaseModel):

    status: Literal["confirmed", "rejected"]


# ========================================
# HOST BOOKING RESPONSE
# ========================================

class HostBookingResponse(BaseModel):

    id: int
    booking_reference: str

    property_id: int
    property_name: str

    room_id: int
    room_name: str

    guest_name: str
    guest_email: str

    check_in: date
    check_out: date

    guest_count: int
    nights: int

    nightly_rate: Decimal
    cleaning_fee: Decimal
    platform_fee: Decimal

    total_amount: Decimal
    status: str

    created_at: datetime

# ========================================
# GUEST BOOKING RESPONSE
# ========================================

class GuestBookingResponse(BaseModel):

    id: int
    booking_reference: str

    property_id: int
    property_name: str

    room_id: int | None
    room_name: str | None

    guest_name: str
    guest_email: str

    check_in: date
    check_out: date

    guest_count: int
    nights: int

    nightly_rate: Decimal
    cleaning_fee: Decimal
    platform_fee: Decimal
    total_amount: Decimal

    status: str
    created_at: datetime

# ========================================
# ADMIN PROPERTY REVIEW SCHEMA
# ========================================

class AdminPropertyReview(BaseModel):

    owner_identity_status: Literal[
        "not_reviewed",
        "pending",
        "verified",
        "rejected"
    ] | None = None

    contact_status: Literal[
        "not_reviewed",
        "pending",
        "verified",
        "rejected"
    ] | None = None

    address_status: Literal[
        "not_reviewed",
        "pending",
        "verified",
        "rejected"
    ] | None = None

    photo_review_status: Literal[
        "not_reviewed",
        "pending",
        "verified",
        "rejected"
    ] | None = None

    listing_status: Literal[
        "pending",
        "approved",
        "rejected"
    ] | None = None

# ========================================
# ADMIN PROPERTY RESPONSE
# ========================================

class AdminPropertyResponse(BaseModel):

    id: int
    slug: str
    name: str

    owner_id: int
    owner_name: str
    owner_email: str

    city: str
    state: str
    locality: str

    property_type: str
    description: str

    price_per_night: Decimal
    cleaning_fee: Decimal
    platform_fee: Decimal

    max_guests: int
    bedrooms: int
    bathrooms: int

    image_url: str | None

    listing_status: str
    is_active: bool

    # StayTrust verification
    owner_identity_status: str
    contact_status: str
    address_status: str
    photo_review_status: str

    last_verified_at: datetime | None

    created_at: datetime


# ========================================
# ADMIN USER RESPONSE
# ========================================

class AdminUserResponse(BaseModel):

    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


# ========================================
# ADMIN USER STATUS UPDATE
# ========================================

class AdminUserStatusUpdate(BaseModel):

    is_active: bool

# ========================================
# PROPERTY EVIDENCE UPLOAD RESPONSE
# ========================================

class PropertyEvidenceUploadResponse(BaseModel):

    id: int
    property_id: int
    uploaded_by: int

    evidence_type: str

    original_filename: str
    content_type: str
    file_size: int

    review_status: str
    uploaded_at: datetime

# ========================================
# ADMIN EVIDENCE RESPONSE
# ========================================

class AdminEvidenceResponse(BaseModel):

    id: int
    property_id: int

    property_name: str
    owner_name: str
    owner_email: str

    uploaded_by: int

    evidence_type: str
    original_filename: str
    content_type: str
    file_size: int

    review_status: str
    review_note: str | None

    reviewed_by: int | None
    reviewed_at: datetime | None

    uploaded_at: datetime


# ========================================
# ADMIN EVIDENCE REVIEW REQUEST
# ========================================

class AdminEvidenceReview(BaseModel):

    review_status: Literal[
        "verified",
        "rejected"
    ]

    review_note: str | None = None

# ========================================
# HOST EVIDENCE ITEM RESPONSE
# ========================================

class HostEvidenceItemResponse(BaseModel):

    id: int
    property_id: int

    evidence_type: str
    original_filename: str

    content_type: str
    file_size: int

    review_status: str
    review_note: str | None

    uploaded_at: datetime
    reviewed_at: datetime | None


# ========================================
# HOST EVIDENCE DASHBOARD RESPONSE
# ========================================

class HostEvidenceDashboardResponse(BaseModel):

    property_id: int
    property_name: str
    listing_status: str

    owner_identity_status: str
    contact_status: str
    address_status: str
    photo_review_status: str

    evidence: list[HostEvidenceItemResponse]
