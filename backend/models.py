from __future__ import annotations
from datetime import datetime,time,date 
from decimal import Decimal 
from sqlalchemy import(
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    Time,
    func,
    Date,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped,mapped_column,relationship
from .database import Base

#======================================
#PROPERTY-AMENITY RELATIONSHIP TABLE
#====================================
property_amenities=Table(
    'property_amenities',
    Base.metadata,
    Column(
        'property_id',
        Integer,
        ForeignKey("properties.id",ondelete="CASCADE"),
        primary_key=True
    ),
    Column(
        'amenity_id',
        Integer,
        ForeignKey('amenities.id',ondelete="CASCADE"),
        primary_key=True
    )

)
#======================
#USER MODEL
#=====================
class User(Base):
    __tablename__="users"
    __table_args__=(
        CheckConstraint(
            "role IN ('guest','owner','admin')",
            name="ck_users_role"
        ),
    )
    #primary key
    id:Mapped[int]=mapped_column(
        primary_key=True,
        index=True
    )
    #reference
    external_ref:Mapped[str | None]=mapped_column(
        String(50),
        unique=True,
        nullable=True
    )
    #users full name
    full_name:Mapped[str]=mapped_column(
        String(150),
        nullable=False
    )
    #unique email address
    email:Mapped[str]=mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )
    #stores hashed passwords
    hashed_password:Mapped[str | None]=mapped_column(
        String(255),
        nullable=True
    )
    #user role
    role:Mapped[str]=mapped_column(
        String(20),
        default='guest',
        nullable=False
    )
    #account status
    is_active:Mapped[bool]=mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    #account creation timestamp
    created_at:Mapped[datetime]=mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    #realtionship with properties
    properties:Mapped[list[Property]]=relationship(
        back_populates='owner'
    )
    bookings:Mapped[list['Booking']]=relationship(
        back_populates='guest'
    )
#======================
#PROPERTY MODEL
#======================
class Property(Base):
    __tablename__='properties'
    __table_args__=(
        CheckConstraint(
            'price_per_night > 0',
            name='ck_properties_positive_price'
        ),
        CheckConstraint(
            'cleaning_fee >=0 AND platform_fee>=0',
            name='ck_properties_nonnegative_fees'
        ),
        CheckConstraint(
            'max_guests >0',
            name='ck_properties_positive_capacity'
        ),
        CheckConstraint(
            'bedrooms>=0 AND bathrooms>=0',
            name='ck_properties_nonnegative_rooms'
        ),
        CheckConstraint(
            "listing_status IN ('draft','pending','approved','rejected')",
            name="ck_properties_listing_status"
        ),
        CheckConstraint(
            """
            owner_identity_status IN ('not_reviewed', 'pending', 'verified', 'rejected')
            AND contact_status IN ('not_reviewed', 'pending', 'verified', 'rejected')
            AND address_status IN ('not_reviewed', 'pending', 'verified', 'rejected')
            AND photo_review_status IN ('not_reviewed', 'pending', 'verified', 'rejected')
            """,
            name="ck_properties_verification_status"
        ),

        CheckConstraint(
            """
            step_free_entrance IN ('yes', 'no', 'unknown')
            AND lift_available IN ('yes', 'no', 'unknown')
            AND wheelchair_accessible_room IN ('yes', 'no', 'unknown')
            AND accessible_bathroom IN ('yes', 'no', 'unknown')
            AND accessible_parking IN ('yes', 'no', 'unknown')
            """,
            name="ck_properties_accessibility"
        )
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    # Unique property identifier
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False
    )

    # Property name
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    # Foreign key connecting property to its owner
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    # Location details
    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    state: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    locality: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    # Property category
    property_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    # Property description
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    # Pricing information
    price_per_night: Mapped[Decimal]=mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    cleaning_fee: Mapped[Decimal]=mapped_column(
        Numeric(10, 2),
        default=Decimal("0.00"),
        nullable=False
    )

    platform_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=Decimal("0.00"),
        nullable=False
    )

    # Capacity and room details
    max_guests: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    bedrooms: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    bathrooms: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Main property image
    image_url: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True
    )

    # Check-in and check-out times
    check_in_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    check_out_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    # Cancellation policy
    cancellation_policy: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    # Listing approval information
    listing_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # StayTrust verification information
    owner_identity_status: Mapped[str] = mapped_column(
        String(20),
        default="not_reviewed",
        nullable=False
    )

    contact_status: Mapped[str] = mapped_column(
        String(20),
        default="not_reviewed",
        nullable=False
    )

    address_status: Mapped[str] = mapped_column(
        String(20),
        default="not_reviewed",
        nullable=False
    )

    photo_review_status: Mapped[str] = mapped_column(
        String(20),
        default="not_reviewed",
        nullable=False
    )

    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Accessibility information
    step_free_entrance: Mapped[str] = mapped_column(
        String(10),
        default="unknown",
        nullable=False
    )

    lift_available: Mapped[str] = mapped_column(
        String(10),
        default="unknown",
        nullable=False
    )

    wheelchair_accessible_room: Mapped[str] = mapped_column(
        String(10),
        default="unknown",
        nullable=False
    )

    accessible_bathroom: Mapped[str] = mapped_column(
        String(10),
        default="unknown",
        nullable=False
    )

    accessible_parking: Mapped[str] = mapped_column(
        String(10),
        default="unknown",
        nullable=False
    )

    # Record creation and modification timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Relationship with User
    owner: Mapped[User] = relationship(
        back_populates="properties"
    )

    # Relationship with amenities
    amenities: Mapped[list[Amenity]] = relationship(
        secondary=property_amenities,
        back_populates="properties"
    )
    rooms:Mapped[list[Room]]=relationship(
        back_populates='property'
    )
    

# ========================================
# ROOM MODEL
# ========================================

class Room(Base):

    __tablename__ = "rooms"

    __table_args__ = (

        UniqueConstraint(
            "property_id",
            "room_name",
            name="uq_rooms_property_name"
        ),

        CheckConstraint(
            "max_guests > 0",
            name="ck_rooms_positive_capacity"
        ),

        CheckConstraint(
            "nightly_rate > 0",
            name="ck_rooms_positive_price"
        ),

        CheckConstraint(
            "cleaning_fee >= 0 AND platform_fee >= 0",
            name="ck_rooms_nonnegative_fees"
        ),

    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    property_id: Mapped[int] = mapped_column(
        ForeignKey("properties.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    room_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    room_type: Mapped[str] = mapped_column(
        String(60),
        nullable=False
    )

    max_guests: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    nightly_rate: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    cleaning_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=0,
        nullable=False
    )

    platform_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=0,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    property: Mapped[Property] = relationship(
        back_populates="rooms"
    )

    bookings: Mapped[list[Booking]] = relationship(
        back_populates="room"
    )


    
# ==========================================
# AMENITY MODEL
# ==========================================

class Amenity(Base):

    __tablename__ = "amenities"

    # Primary key
    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    # Amenity name must be unique
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    # Relationship with properties
    properties: Mapped[list[Property]] = relationship(
        secondary=property_amenities,
        back_populates="amenities"
    )

# ========================================
# BOOKING MODEL
# ========================================

class Booking(Base):

    __tablename__ = "bookings"

    __table_args__ = (

        CheckConstraint(
            "check_out > check_in",
            name="ck_bookings_valid_dates"
        ),

        CheckConstraint(
            "guest_count > 0",
            name="ck_bookings_positive_guests"
        ),

        CheckConstraint(
            "nights > 0",
            name="ck_bookings_positive_nights"
        ),

        CheckConstraint(
            "total_amount >= 0",
            name="ck_bookings_nonnegative_total"
        ),

        CheckConstraint(
            "status IN ('requested', 'confirmed', 'rejected', 'cancelled')",
            name="ck_bookings_valid_status"
        ),

    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    booking_reference: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True
    )

    property_id: Mapped[int] = mapped_column(
        ForeignKey("properties.id", ondelete="RESTRICT"),
        nullable=False
    )
    user_id:Mapped[int | None]=mapped_column(
        ForeignKey('users.id',ondelete='SET NULL'),
        nullable=True,
        index=True
    )
    room_id: Mapped[int | None] = mapped_column(
    ForeignKey("rooms.id", ondelete="RESTRICT"),
    nullable=True,
    index=True
)

    guest_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    guest_email: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    check_in: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    check_out: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    guest_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    nights: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    nightly_rate: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    cleaning_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=0,
        nullable=False
    )

    platform_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=0,
        nullable=False
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="requested",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    property: Mapped[Property] = relationship()
    room: Mapped[Room | None] = relationship(
    back_populates="bookings"
)
    guest:Mapped[User | None]=relationship(
        back_populates='bookings'
    )


# ========================================
# PROPERTY VERIFICATION EVIDENCE MODEL
# ========================================

class PropertyEvidence(Base):

    __tablename__ = "property_evidence"

    __table_args__ = (

        CheckConstraint(
            """
            evidence_type IN (
                'owner_identity',
                'contact',
                'address',
                'property_photo'
            )
            """,
            name="ck_property_evidence_type"
        ),

        CheckConstraint(
            """
            review_status IN (
                'pending',
                'verified',
                'rejected'
            )
            """,
            name="ck_property_evidence_status"
        ),

    )

    # Primary key
    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    # Related property
    property_id: Mapped[int] = mapped_column(
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Host who submitted the evidence
    uploaded_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    # Evidence category
    evidence_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True
    )

    # Original filename for display
    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Randomized filename used in private storage
    storage_key: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    # MIME type and file size
    content_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Admin review
    review_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    review_note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    reviewed_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Upload timestamp
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
