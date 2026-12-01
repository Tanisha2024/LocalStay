from fastapi import FastAPI, Depends,Query,HTTPException,File,Form,UploadFile,BackgroundTasks
from sqlalchemy import select,text,func
from sqlalchemy.orm import Session
import re 
import logging
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from pathlib import Path
from uuid import uuid4
from backend.ai.bi_router import router as bi_router
from backend.ai.staytrust_router import router as staytrust_ai_router
from backend.ai.smartprice_router import router as smartprice_router
from .ai.host_copilot_router import router as host_copilot_router
from .ai.comparison_router import router as comparison_router
from fastapi.responses import FileResponse
from .ai.staymatch_router import router as staymatch_router
from .database import SessionLocal
from .ai.concierge_router import router as concierge_router
from .models import Property,Booking,Room,User,PropertyEvidence,Amenity 
from .schemas import (
    PropertyResponse,
    BookingCreate,
    BookingResponse,
    RoomCreate,
    RoomUpdate,
    RoomResponse,
    UserRegister,
    UserResponse,
    UserLogin,
    TokenResponse,
    BookingStatusUpdate,
    HostBookingResponse,
    GuestBookingResponse,
    AdminPropertyReview,
    AdminPropertyResponse,
    AdminUserResponse,
    AdminUserStatusUpdate,
    PropertyEvidenceUploadResponse,
    AdminEvidenceResponse,
    AdminEvidenceReview,
    HostEvidenceItemResponse,
    HostEvidenceDashboardResponse,
    PropertyCreate
)
from .security import(
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    get_current_owner,
    get_optional_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from datetime import date,datetime,timezone 
logger=logging.getLogger(__name__)
# ========================================
# PRIVATE STAYTRUST FILE STORAGE
# ========================================

EVIDENCE_STORAGE_DIR = (
    Path.home()
    / ".localstay"
    / "private_storage"
    / "property_evidence"
)

MAX_EVIDENCE_FILE_SIZE = 5 * 1024 * 1024

# Content types and server-generated extensions.
DOCUMENT_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp"
}

EVIDENCE_TYPE_FIELDS = {
    "owner_identity": "owner_identity_status",
    "contact": "contact_status",
    "address": "address_status",
    "property_photo": "photo_review_status"
}
# ========================================
# BACKGROUND CONCIERGE KNOWLEDGE REFRESH
# ========================================

def refresh_concierge_knowledge_background():

    db = SessionLocal()

    try:

        from .ai.concierge_knowledge import (
            sync_concierge_knowledge
        )

        result = sync_concierge_knowledge(db)

        logger.info(
            "Concierge knowledge refreshed successfully. "
            "Properties: %s, Rooms: %s, "
            "Removed documents: %s",
            result["properties"],
            result["rooms"],
            result["removed"]
        )

    except Exception:

        logger.exception(
            "Background Concierge knowledge refresh failed."
        )

    finally:

        db.close()

# ========================================
# VALIDATE ACTUAL FILE CONTENT
# ========================================

def validate_evidence_signature(content, content_type):

    if content_type == "application/pdf":
        return content.startswith(b"%PDF-")

    if content_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")

    if content_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")

    if content_type == "image/webp":
        return (
            len(content) >= 12
            and content[:4] == b"RIFF"
            and content[8:12] == b"WEBP"
        )

    return False

app = FastAPI(
    title="LocalStay API",
    description="Backend API for the LocalStay accommodation marketplace",
    version="1.0.0",
    swagger_ui_parameters={
        "persistAuthorization": True
    }
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["GET","POST","PATCH"],
    allow_headers=["Authorization","Content-Type","Accept"],
)
# ========================================
# REGISTER LOCALSTAY AI ROUTES
# ========================================

app.include_router(staymatch_router)
# Database connection for API requests
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
app.include_router(concierge_router)
app.include_router(comparison_router)
app.include_router(host_copilot_router)
app.include_router(smartprice_router)
app.include_router(staytrust_ai_router)
app.include_router(bi_router)





# ========================================
# VERIFY ADMIN ACCESS
# ========================================

def get_current_admin(
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "admin":

        raise HTTPException(
            status_code=403,
            detail="Administrator access required."
        )

    return current_user


@app.get("/")
def home():
    return {
        "message": "Welcome to LocalStay API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "project": "LocalStay"
    }


# Retrieve all properties from SQLite
@app.get("/api/properties", response_model=list[PropertyResponse])
def get_properties(
    destination: str | None = Query(default=None),
    guests: int = Query(default=1, ge=1),
    max_price: float | None = Query(default=None, gt=0),
    db: Session = Depends(get_db)
):
    query = select(Property).where(
        Property.is_active == True,
        Property.listing_status == "approved"
    )

    # Destination filter
    if destination:
        search_term = f"%{destination}%"

        query = query.where(
            Property.city.ilike(search_term) |
            Property.state.ilike(search_term) |
            Property.locality.ilike(search_term)
        )

    # Guest capacity filter
    query = query.where(Property.max_guests >= guests)

    # Maximum nightly price filter
    if max_price is not None:
        query = query.where(
            Property.price_per_night <= max_price
        )

    properties = db.scalars(
        query.order_by(Property.price_per_night)
    ).all()

    return properties

# ========================================
# GET ONE PROPERTY USING ITS SLUG
# ========================================

@app.get("/api/properties/{slug}", response_model=PropertyResponse)
def get_property_by_slug(
    slug: str,
    db: Session = Depends(get_db)
):

    # Find the requested property in the database.
    query = select(Property).where(
        Property.slug == slug,
        Property.is_active == True,
        Property.listing_status == "approved"
    )

    property_record = db.scalar(query)

    # Return an error if the property does not exist.
    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    return property_record

# ========================================
# CHECK PROPERTY AVAILABILITY
# ========================================


# ========================================
# CHECK AVAILABLE ROOMS IN A PROPERTY
# ========================================

@app.get("/api/properties/{slug}/availability")
def check_property_availability(
    slug: str,
    check_in: date,
    check_out: date,
    guests: int = Query(default=1, ge=1),
    db: Session = Depends(get_db)
):

    # 1. Validate dates.

    if check_out <= check_in:

        raise HTTPException(
            status_code=400,
            detail="Check-out must be after check-in."
        )

    if check_in < date.today():

        raise HTTPException(
            status_code=400,
            detail="Check-in date cannot be in the past."
        )


    # 2. Find the property.

    property_record = db.scalar(
        select(Property).where(
            Property.slug == slug,
            Property.is_active.is_(True),
            Property.listing_status == "approved"
        )
    )

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found."
        )


    # 3. Find active rooms that can accommodate the guests.

    room_query = select(Room).where(
        Room.property_id == property_record.id,
        Room.is_active.is_(True),
        Room.max_guests >= guests
    ).order_by(Room.nightly_rate)

    rooms = db.scalars(room_query).all()

    available_rooms = []


    # 4. Check availability separately for each room.

    for room in rooms:

        overlap_query = select(Booking.id).where(

            Booking.room_id == room.id,

            Booking.status.in_([
                "requested",
                "confirmed"
            ]),

            Booking.check_in < check_out,

            Booking.check_out > check_in

        ).limit(1)

        overlapping_booking = db.scalar(overlap_query)


        # Add only rooms without overlapping bookings.
        if overlapping_booking is None:

            available_rooms.append({

                "room_id": room.id,

                "room_name": room.room_name,

                "room_type": room.room_type,

                "max_guests": room.max_guests,

                "nightly_rate": str(room.nightly_rate),

                "cleaning_fee": str(room.cleaning_fee),

                "platform_fee": str(room.platform_fee)

            })


    # 5. Return the available room inventory.

    return {

        "property_slug": property_record.slug,

        "property_name": property_record.name,

        "check_in": check_in.isoformat(),

        "check_out": check_out.isoformat(),

        "guests": guests,

        "available": len(available_rooms) > 0,

        "available_room_count": len(available_rooms),

        "available_rooms": available_rooms,

        "message": (
            "Available rooms found."
            if available_rooms
            else "No rooms are available for the selected dates."
        )

    }

# ========================================
# CREATE A NEW BOOKING REQUEST
# ========================================

@app.post(
    "/api/bookings",
    response_model=BookingResponse,
    status_code=201
)
def create_booking(
    booking_data: BookingCreate,
    current_user: User = Depends(get_current_user),
    db:Session=Depends(get_db)
):
    if current_user is not None and current_user.role!='guest':
        raise HTTPException(
            status_code=403,
            detail='Please use a guest account to book accomodation'
        )
    
    # 1. Validate dates.

    if booking_data.check_out <= booking_data.check_in:

        raise HTTPException(
            status_code=400,
            detail="Check-out must be after check-in."
        )

    if booking_data.check_in < date.today():

        raise HTTPException(
            status_code=400,
            detail="Check-in date cannot be in the past."
        )

    try:

        # 2. Acquire SQLite write lock before checking availability.

        db.execute(text("BEGIN IMMEDIATE"))


        # 3. Find the property.

        property_record = db.scalar(
            select(Property).where(
                Property.slug == booking_data.property_slug,
                Property.is_active.is_(True),
                Property.listing_status == "approved"
            )
        )

        if property_record is None:

            raise HTTPException(
                status_code=404,
                detail="Property not found or unavailable."
            )


        # 4. Find the selected room.
        # Make sure it belongs to the requested property.

        room = db.scalar(
            select(Room).where(
                Room.id == booking_data.room_id,
                Room.property_id == property_record.id,
                Room.is_active.is_(True)
            )
        )

        if room is None:

            raise HTTPException(
                status_code=404,
                detail="Selected room not found or unavailable."
            )


        # 5. Verify guest capacity.

        if booking_data.guest_count > room.max_guests:

            raise HTTPException(
                status_code=400,
                detail=(
                    f"This room accommodates a maximum "
                    f"of {room.max_guests} guests."
                )
            )


        # 6. Check overlapping bookings for THIS ROOM only.

        overlap_query = select(Booking.id).where(

            Booking.room_id == room.id,

            Booking.status.in_([
                "requested",
                "confirmed"
            ]),

            Booking.check_in < booking_data.check_out,

            Booking.check_out > booking_data.check_in

        ).limit(1)

        overlapping_booking = db.scalar(overlap_query)

        if overlapping_booking is not None:

            raise HTTPException(
                status_code=409,
                detail=(
                    "This room is already requested or booked "
                    "for the selected dates. Please select another room."
                )
            )


        # 7. Calculate number of nights.

        number_of_nights = (
            booking_data.check_out - booking_data.check_in
        ).days


        # 8. Read prices from the selected room.

        nightly_rate = room.nightly_rate

        cleaning_fee = room.cleaning_fee

        platform_fee = room.platform_fee


        # 9. Calculate TruePrice.

        accommodation_subtotal = (
            nightly_rate * number_of_nights
        )

        total_amount = (
            accommodation_subtotal
            + cleaning_fee
            + platform_fee
        )


        # 10. Generate booking reference.

        booking_reference = (
            f"LS-{uuid4().hex[:12].upper()}"
        )


        # 11. Create booking record.

        new_booking = Booking(

            booking_reference=booking_reference,
            user_id=current_user.id,
            guest_name=current_user.full_name,
            guest_email=current_user.email,
            property_id=property_record.id,
            room_id=room.id,
    

            check_in=booking_data.check_in,

            check_out=booking_data.check_out,

            guest_count=booking_data.guest_count,

            nights=number_of_nights,

            nightly_rate=nightly_rate,

            cleaning_fee=cleaning_fee,

            platform_fee=platform_fee,

            total_amount=total_amount,

            status="requested"

        )


        # 12. Save booking.

        db.add(new_booking)

        db.flush()

        db.commit()

        db.refresh(new_booking)

        return new_booking


    except HTTPException:

        db.rollback()
        raise


    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Booking could not be saved due to a database conflict."
        )


    except Exception:

        db.rollback()
        raise


# ========================================
# GET ALL ACTIVE ROOMS FOR A PROPERTY
# ========================================

@app.get(
    "/api/properties/{slug}/rooms",
    response_model=list[RoomResponse]
)
def get_property_rooms(
    slug: str,
    db: Session = Depends(get_db)
):

    # 1. Find the property.

    property_record = db.scalar(
        select(Property).where(
            Property.slug == slug,
            Property.is_active.is_(True),
            Property.listing_status == "approved"
        )
    )

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found."
        )


    # 2. Find its active rooms.

    rooms = db.scalars(
        select(Room).where(
            Room.property_id == property_record.id,
            Room.is_active.is_(True)
        ).order_by(Room.nightly_rate)
    ).all()


    # 3. Return the room inventory.

    return rooms


# ========================================
# REGISTER A NEW GUEST OR PROPERTY OWNER
# ========================================

@app.post(
    "/api/auth/register",
    response_model=UserResponse,
    status_code=201
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):

    # 1. Normalize the email address.
    email = user_data.email.strip().lower()

    # 2. Check whether this email already exists.
    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:

        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    # 3. Hash the password before saving it.
    hashed_password = hash_password(user_data.password)

    # 4. Create the new user.
    new_user = User(
        full_name=user_data.full_name.strip(),
        email=email,
        hashed_password=hashed_password,
        role=user_data.role,
        is_active=True
    )

    # 5. Save the account.
    try:

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return new_user

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )


# ========================================
# USER LOGIN
# ========================================

@app.post(
    "/api/auth/login",
    response_model=TokenResponse
)
def login_user(
    login_data: UserLogin,
    db: Session = Depends(get_db)
):

    # 1. Find the user by email.
    email = login_data.email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    # 2. Verify the password.
    if (
        user is None
        or user.hashed_password is None
        or not verify_password(
            login_data.password,
            user.hashed_password
        )
    ):

        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 3. Check account status.
    if not user.is_active:

        raise HTTPException(
            status_code=403,
            detail="Your account is inactive."
        )

    # 4. Generate a JWT access token.
    access_token = create_access_token(user.id)

    # 5. Return the token and public user information.
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": user
    }


# ========================================
# GET CURRENT LOGGED-IN USER
# ========================================

@app.get(
    "/api/auth/me",
    response_model=UserResponse
)
def get_my_account(
    current_user: User = Depends(get_current_user)
):

    return current_user


# ========================================
# GET PROPERTIES OWNED BY CURRENT HOST
# ========================================

# ========================================
# GET PROPERTIES OWNED BY CURRENT HOST
# ========================================

@app.get(
    "/api/host/properties",
    response_model=list[PropertyResponse]
)
def get_host_properties(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_owner)
):
    properties = db.scalars(
        select(Property)
        .where(Property.owner_id == current_user.id)
        .order_by(Property.created_at.desc())
    ).all()

    return properties

@app.post(
    "/api/host/properties",
    response_model=PropertyResponse,
    status_code=201
)
def create_host_property(
    payload: PropertyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_owner)
):
    # 1. Check that every submitted amenity ID exists.
    requested_amenity_ids = set(payload.amenity_ids)

    amenity_rows = []

    if requested_amenity_ids:
        amenity_rows = db.scalars(
            select(Amenity).where(
                Amenity.id.in_(requested_amenity_ids)
            )
        ).all()

        if len(amenity_rows) != len(requested_amenity_ids):
            raise HTTPException(
                status_code=422,
                detail="One or more selected amenities are invalid."
            )

    # 2. Generate a unique URL-friendly property slug.
    slug_base = re.sub(
        r"[^a-z0-9]+",
        "-",
        f"{payload.name}-{payload.city}".lower()
    ).strip("-")

    property_slug = f"{slug_base}-{uuid4().hex[:8]}"

    # 3. Prepare the property data.
    property_data = payload.model_dump(
        exclude={"amenity_ids"}
    )

    new_property = Property(
        **property_data,
        slug=property_slug,
        owner_id=current_user.id,

        # Every new listing must pass admin review.
        listing_status="pending",
        is_active=False,

        # StayTrust verification starts unreviewed.
        owner_identity_status="not_reviewed",
        contact_status="not_reviewed",
        address_status="not_reviewed",
        photo_review_status="not_reviewed",

        last_verified_at=None
    )

    # 4. Connect the selected existing amenities.
    new_property.amenities = amenity_rows

    # 5. Save the property.
    try:
        db.add(new_property)
        db.commit()
        db.refresh(new_property)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The property could not be created because of a database constraint."
        )

    return new_property


# ========================================
# GET ROOMS OWNED BY CURRENT HOST
# ========================================

@app.get(
    "/api/host/properties/{slug}/rooms",
    response_model=list[RoomResponse]
)
def get_host_property_rooms(
    slug: str,
    current_user: User = Depends(get_current_owner),
    db: Session = Depends(get_db)
):

    # 1. Find the property belonging to this host.

    property_record = db.scalar(
        select(Property).where(
            Property.slug == slug,
            Property.owner_id == current_user.id
        )
    )

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found in your account."
        )


    # 2. Retrieve all rooms belonging to this property.
    # Include inactive rooms so the host can manage them.

    rooms = db.scalars(
        select(Room).where(
            Room.property_id == property_record.id
        ).order_by(Room.id)
    ).all()


    # 3. Return the owner's room inventory.

    return rooms

# ========================================
# ADD A NEW ROOM TO HOST PROPERTY
# ========================================

@app.post(
    "/api/host/properties/{slug}/rooms",
    response_model=RoomResponse,
    status_code=201
)
def create_host_room(
    slug: str,
    room_data: RoomCreate,
    current_user: User = Depends(get_current_owner),
    db: Session = Depends(get_db)
):

    # 1. Find the property owned by the logged-in host.

    property_record = db.scalar(
        select(Property).where(
            Property.slug == slug,
            Property.owner_id == current_user.id
        )
    )

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found in your account."
        )


    # 2. Validate room name and type.

    room_name = room_data.room_name.strip()
    room_type = room_data.room_type.strip()

    if not room_name or not room_type:

        raise HTTPException(
            status_code=422,
            detail="Room name and room type cannot be empty."
        )


    # 3. Create the new room.

    new_room = Room(

        property_id=property_record.id,

        room_name=room_name,

        room_type=room_type,

        max_guests=room_data.max_guests,

        nightly_rate=room_data.nightly_rate,

        cleaning_fee=room_data.cleaning_fee,

        platform_fee=room_data.platform_fee,

        is_active=True

    )


    # 4. Save the room.

    try:

        db.add(new_room)

        db.commit()

        db.refresh(new_room)

        return new_room

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="A room with this name already exists in this property."
        )

# ========================================
# UPDATE A ROOM OWNED BY CURRENT HOST
# ========================================

@app.patch(
    "/api/host/rooms/{room_id}",
    response_model=RoomResponse
)
def update_host_room(
    room_id: int,
    room_data: RoomUpdate,
    current_user: User = Depends(get_current_owner),
    db: Session = Depends(get_db)
):

    # 1. Find the room and verify its property ownership.

    room = db.scalar(
        select(Room)
        .join(Property, Room.property_id == Property.id)
        .where(
            Room.id == room_id,
            Property.owner_id == current_user.id
        )
    )

    if room is None:

        raise HTTPException(
            status_code=404,
            detail="Room not found in your account."
        )


    # 2. Get only fields submitted by the host.

    updates = room_data.model_dump(exclude_unset=True)

    if not updates:

        raise HTTPException(
            status_code=400,
            detail="Please provide at least one field to update."
        )


    # 3. Reject null values.

    if any(value is None for value in updates.values()):

        raise HTTPException(
            status_code=422,
            detail="Room fields cannot be null."
        )


    # 4. Clean text fields.

    for field in ("room_name", "room_type"):

        if field in updates:

            updates[field] = updates[field].strip()

            if not updates[field]:

                raise HTTPException(
                    status_code=422,
                    detail=f"{field} cannot be empty."
                )


    # 5. Protect existing reservations from capacity changes.

    if "max_guests" in updates:

        conflicting_booking = db.scalar(
            select(Booking.id).where(
                Booking.room_id == room.id,
                Booking.status.in_(["requested", "confirmed"]),
                Booking.check_out > date.today(),
                Booking.guest_count > updates["max_guests"]
            ).limit(1)
        )

        if conflicting_booking is not None:

            raise HTTPException(
                status_code=409,
                detail=(
                    "Capacity cannot be reduced below the guest "
                    "count of an existing active booking."
                )
            )


    # 6. Do not deactivate a room with active reservations.

    if updates.get("is_active") is False:

        active_booking = db.scalar(
            select(Booking.id).where(
                Booking.room_id == room.id,
                Booking.status.in_(["requested", "confirmed"]),
                Booking.check_out > date.today()
            ).limit(1)
        )

        if active_booking is not None:

            raise HTTPException(
                status_code=409,
                detail=(
                    "This room has an active reservation. "
                    "It cannot be deactivated yet."
                )
            )


    # 7. Apply the changes.

    for field, value in updates.items():

        setattr(room, field, value)


    # 8. Save the changes.

    try:

        db.commit()

        db.refresh(room)

        return room

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="A room with this name already exists in this property."
        )


# ========================================
# GET BOOKINGS FOR CURRENT HOST
# ========================================

@app.get(
    "/api/host/bookings",
    response_model=list[HostBookingResponse]
)
def get_host_bookings(
    current_user: User = Depends(get_current_owner),
    db: Session = Depends(get_db)
):

    # Find bookings belonging to the host's properties.
    rows = db.execute(
        select(
            Booking,
            Property.name,
            Room.room_name
        )
        .join(
            Property,
            Booking.property_id == Property.id
        )
        .join(
            Room,
            Booking.room_id == Room.id
        )
        .where(
            Property.owner_id == current_user.id
        )
        .order_by(Booking.created_at.desc())
    ).all()

    # Prepare the response.
    return [
        {
            "id": booking.id,
            "booking_reference": booking.booking_reference,
            "property_id": booking.property_id,
            "property_name": property_name,
            "room_id": booking.room_id,
            "room_name": room_name,
            "guest_name": booking.guest_name,
            "guest_email": booking.guest_email,
            "check_in": booking.check_in,
            "check_out": booking.check_out,
            "guest_count": booking.guest_count,
            "nights": booking.nights,
            "nightly_rate": booking.nightly_rate,
            "cleaning_fee": booking.cleaning_fee,
            "platform_fee": booking.platform_fee,
            "total_amount": booking.total_amount,
            "status": booking.status,
            "created_at": booking.created_at
        }
        for booking, property_name, room_name in rows
    ]


# ========================================
# CONFIRM OR REJECT A BOOKING REQUEST
# ========================================

@app.patch(
    "/api/host/bookings/{booking_id}/status",
    response_model=HostBookingResponse
)
def update_host_booking_status(
    booking_id: int,
    booking_data: BookingStatusUpdate,
    current_user: User = Depends(get_current_owner),
    db: Session = Depends(get_db)
):

    try:

        # Start a write transaction.
        db.execute(text("BEGIN IMMEDIATE"))

        # 1. Find the booking and verify ownership.
        booking = db.scalar(
            select(Booking)
            .join(
                Property,
                Booking.property_id == Property.id
            )
            .where(
                Booking.id == booking_id,
                Property.owner_id == current_user.id
            )
        )

        if booking is None:

            raise HTTPException(
                status_code=404,
                detail="Booking not found in your account."
            )

        # 2. Only requested bookings can be processed.
        if booking.status != "requested":

            raise HTTPException(
                status_code=409,
                detail=(
                    "Only requested bookings can be confirmed or rejected."
                )
            )

        # 3. Check for conflicting active bookings before confirmation.
        if booking_data.status == "confirmed":

            overlapping_booking = db.scalar(
                select(Booking.id).where(
                    Booking.id != booking.id,
                    Booking.room_id == booking.room_id,
                    Booking.status.in_([
                        "requested",
                        "confirmed"
                    ]),
                    Booking.check_in < booking.check_out,
                    Booking.check_out > booking.check_in
                ).limit(1)
            )

            if overlapping_booking is not None:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Another active booking overlaps these dates. "
                        "This request cannot be confirmed."
                    )
                )

        # 4. Update the booking status.
        booking.status = booking_data.status

        # 5. Save the change.
        db.commit()
        db.refresh(booking)

        # 6. Prepare the detailed response.
        property_record = db.get(
            Property,
            booking.property_id
        )

        room_record = db.get(
            Room,
            booking.room_id
        )

        return {
            "id": booking.id,
            "booking_reference": booking.booking_reference,
            "property_id": booking.property_id,
            "property_name": property_record.name,
            "room_id": booking.room_id,
            "room_name": room_record.room_name,
            "guest_name": booking.guest_name,
            "guest_email": booking.guest_email,
            "check_in": booking.check_in,
            "check_out": booking.check_out,
            "guest_count": booking.guest_count,
            "nights": booking.nights,
            "nightly_rate": booking.nightly_rate,
            "cleaning_fee": booking.cleaning_fee,
            "platform_fee": booking.platform_fee,
            "total_amount": booking.total_amount,
            "status": booking.status,
            "created_at": booking.created_at
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()
        raise

# ========================================
# GET BOOKINGS FOR LOGGED-IN GUEST
# ========================================

@app.get(
    "/api/guest/bookings",
    response_model=list[GuestBookingResponse]
)
def get_guest_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # 1. Allow only registered guest accounts.

    if current_user.role != "guest":

        raise HTTPException(
            status_code=403,
            detail="Please log in using a guest account to book accomodation."
        )

    # 2. Retrieve bookings associated with this guest.
    # Outer join also supports bookings without a room record.

    rows = db.execute(
        select(
            Booking,
            Property.name,
            Room.room_name
        )
        .join(
            Property,
            Booking.property_id == Property.id
        )
        .outerjoin(
            Room,
            Booking.room_id == Room.id
        )
        .where(
            Booking.user_id == current_user.id
        )
        .order_by(Booking.created_at.desc())
    ).all()

    # 3. Format the response.

    return [
        {
            "id": booking.id,
            "booking_reference": booking.booking_reference,
            "property_id": booking.property_id,
            "property_name": property_name,
            "room_id": booking.room_id,
            "room_name": room_name,
            "guest_name": booking.guest_name,
            "guest_email": booking.guest_email,
            "check_in": booking.check_in,
            "check_out": booking.check_out,
            "guest_count": booking.guest_count,
            "nights": booking.nights,
            "nightly_rate": booking.nightly_rate,
            "cleaning_fee": booking.cleaning_fee,
            "platform_fee": booking.platform_fee,
            "total_amount": booking.total_amount,
            "status": booking.status,
            "created_at": booking.created_at
        }
        for booking, property_name, room_name in rows
    ]

# ========================================
# CANCEL A GUEST'S OWN BOOKING
# ========================================

@app.post(
    "/api/guest/bookings/{booking_id}/cancel",
    response_model=GuestBookingResponse
)
def cancel_guest_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    try:

        # 1. Allow only registered guest accounts.

        if current_user.role != "guest":

            raise HTTPException(
                status_code=403,
                detail="Only guest accounts can cancel guest bookings."
            )

        # 2. Start a database write transaction.

        db.execute(text("BEGIN IMMEDIATE"))

        # 3. Find the booking belonging to this guest.

        booking = db.scalar(
            select(Booking).where(
                Booking.id == booking_id,
                Booking.user_id == current_user.id
            )
        )

        if booking is None:

            raise HTTPException(
                status_code=404,
                detail="Booking not found in your account."
            )

        # 4. Only requested or confirmed bookings can be cancelled.

        if booking.status not in ["requested", "confirmed"]:

            raise HTTPException(
                status_code=409,
                detail="This booking cannot be cancelled."
            )

        # 5. Prevent cancellation on or after check-in.

        if booking.check_in <= date.today():

            raise HTTPException(
                status_code=409,
                detail="Bookings cannot be cancelled on or after check-in."
            )

        # 6. Update booking status.

        booking.status = "cancelled"

        # 7. Save the changes.

        db.commit()

        db.refresh(booking)

        # 8. Retrieve property and room information.

        property_record = db.get(
            Property,
            booking.property_id
        )

        room_record = (
            db.get(Room, booking.room_id)
            if booking.room_id is not None
            else None
        )

        # 9. Return updated booking details.

        return {
            "id": booking.id,
            "booking_reference": booking.booking_reference,
            "property_id": booking.property_id,
            "property_name": property_record.name,
            "room_id": booking.room_id,
            "room_name": (
                room_record.room_name
                if room_record is not None
                else None
            ),
            "guest_name": booking.guest_name,
            "guest_email": booking.guest_email,
            "check_in": booking.check_in,
            "check_out": booking.check_out,
            "guest_count": booking.guest_count,
            "nights": booking.nights,
            "nightly_rate": booking.nightly_rate,
            "cleaning_fee": booking.cleaning_fee,
            "platform_fee": booking.platform_fee,
            "total_amount": booking.total_amount,
            "status": booking.status,
            "created_at": booking.created_at
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()
        raise


# ========================================
# GET PROPERTIES FOR ADMIN REVIEW
# ========================================

@app.get(
    "/api/admin/properties",
    response_model=list[AdminPropertyResponse]
)
def get_admin_properties(
    listing_status: str | None = Query(default=None),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):

    # Validate the optional listing filter.
    allowed_statuses = [
        "draft",
        "pending",
        "approved",
        "rejected"
    ]

    if (
        listing_status is not None
        and listing_status not in allowed_statuses
    ):

        raise HTTPException(
            status_code=422,
            detail="Invalid listing status filter."
        )

    # Retrieve properties with their owner information.
    query = (
        select(
            Property,
            User.full_name,
            User.email
        )
        .join(
            User,
            Property.owner_id == User.id
        )
    )

    if listing_status is not None:

        query = query.where(
            Property.listing_status == listing_status
        )

    rows = db.execute(
        query.order_by(Property.created_at.desc())
    ).all()

    # Return property and StayTrust information.
    return [
        {
            "id": property_record.id,
            "slug": property_record.slug,
            "name": property_record.name,

            "owner_id": property_record.owner_id,
            "owner_name": owner_name,
            "owner_email": owner_email,

            "city": property_record.city,
            "state": property_record.state,
            "locality": property_record.locality,

            "property_type": property_record.property_type,
            "description": property_record.description,

            "price_per_night": property_record.price_per_night,
            "cleaning_fee": property_record.cleaning_fee,
            "platform_fee": property_record.platform_fee,

            "max_guests": property_record.max_guests,
            "bedrooms": property_record.bedrooms,
            "bathrooms": property_record.bathrooms,

            "image_url": property_record.image_url,

            "listing_status": property_record.listing_status,
            "is_active": property_record.is_active,

            "owner_identity_status": property_record.owner_identity_status,
            "contact_status": property_record.contact_status,
            "address_status": property_record.address_status,
            "photo_review_status": property_record.photo_review_status,

            "last_verified_at": property_record.last_verified_at,
            "created_at": property_record.created_at
        }
        for property_record, owner_name, owner_email in rows
    ]

# ========================================
# REVIEW AND APPROVE A PROPERTY
# ========================================

@app.patch(
    "/api/admin/properties/{property_id}/review",
    response_model=AdminPropertyResponse
)
def review_admin_property(
    property_id: int,
    review_data: AdminPropertyReview,
    background_tasks:BackgroundTasks,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):

    # 1. Find the property.
    property_record = db.get(Property, property_id)

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found."
        )

    # 2. Read only submitted fields.
    updates = review_data.model_dump(exclude_unset=True)

    if not updates:

        raise HTTPException(
            status_code=400,
            detail="Provide at least one review field."
        )

    if any(value is None for value in updates.values()):

        raise HTTPException(
            status_code=422,
            detail="Review fields cannot be null."
        )

    # 3. Determine the proposed verification statuses.
    verification_fields = [
        "owner_identity_status",
        "contact_status",
        "address_status",
        "photo_review_status"
    ]

    proposed_statuses = {
        field: updates.get(field, getattr(property_record, field))
        for field in verification_fields
    }

    all_verified = all(
        value == "verified"
        for value in proposed_statuses.values()
    )

    any_rejected = any(
        value == "rejected"
        for value in proposed_statuses.values()
    )

    # 4. Do not allow approval before all four checks pass.
    if (
        updates.get("listing_status") == "approved"
        and not all_verified
    ):

        raise HTTPException(
            status_code=409,
            detail=(
                "Listing cannot be approved until owner identity, "
                "contact, address and photo verification are all verified."
            )
        )

    # 5. Apply verification updates.
    for field in verification_fields:

        if field in updates:

            setattr(
                property_record,
                field,
                updates[field]
            )

    # 6. Apply requested listing status.
    if "listing_status" in updates:

        property_record.listing_status = updates["listing_status"]

    # 7. Enforce verification rules.
    if any_rejected:

        property_record.listing_status = "rejected"
        property_record.is_active = False

    elif not all_verified:

        # Prevent an already approved listing from remaining
        # publicly active after a verification downgrade.
        if property_record.listing_status == "approved":

            property_record.listing_status = "pending"
            property_record.is_active = False

    elif property_record.listing_status == "approved":

        property_record.is_active = True

    else:

        property_record.is_active = False

    # 8. Record completion of all verification checks.
    if all_verified:

        property_record.last_verified_at = datetime.now(timezone.utc)

    # 9. Save changes.
    try:

        db.commit()
        db.refresh(property_record)

    except Exception:

        db.rollback()
        raise
    # Refresh Concierge knowledge after the database commit.
    background_tasks.add_task(
        refresh_concierge_knowledge_background
)

    # 10. Include the property owner's details.
    owner = db.get(User, property_record.owner_id)

    return {
        "id": property_record.id,
        "slug": property_record.slug,
        "name": property_record.name,

        "owner_id": property_record.owner_id,
        "owner_name": owner.full_name,
        "owner_email": owner.email,

        "city": property_record.city,
        "state": property_record.state,
        "locality": property_record.locality,

        "property_type": property_record.property_type,
        "description": property_record.description,

        "price_per_night": property_record.price_per_night,
        "cleaning_fee": property_record.cleaning_fee,
        "platform_fee": property_record.platform_fee,

        "max_guests": property_record.max_guests,
        "bedrooms": property_record.bedrooms,
        "bathrooms": property_record.bathrooms,

        "image_url": property_record.image_url,

        "listing_status": property_record.listing_status,
        "is_active": property_record.is_active,

        "owner_identity_status": property_record.owner_identity_status,
        "contact_status": property_record.contact_status,
        "address_status": property_record.address_status,
        "photo_review_status": property_record.photo_review_status,

        "last_verified_at": property_record.last_verified_at,
        "created_at": property_record.created_at
    }

# ========================================
# GET ALL USERS FOR ADMIN MANAGEMENT
# ========================================

@app.get(
    "/api/admin/users",
    response_model=list[AdminUserResponse]
)
def get_admin_users(
    role: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):

    # 1. Validate the optional role filter.
    allowed_roles = ["guest", "owner", "admin"]

    if role is not None and role not in allowed_roles:

        raise HTTPException(
            status_code=422,
            detail="Invalid user role filter."
        )

    # 2. Build the user query.
    query = select(User)

    if role is not None:
        query = query.where(User.role == role)

    if is_active is not None:
        query = query.where(User.is_active == is_active)

    # 3. Retrieve users.
    users = db.scalars(
        query.order_by(User.created_at.desc())
    ).all()

    # 4. Return only safe public account information.
    return [
        {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at
        }
        for user in users
    ]

# ========================================
# ACTIVATE OR DEACTIVATE A USER ACCOUNT
# ========================================

@app.patch(
    "/api/admin/users/{user_id}/status",
    response_model=AdminUserResponse
)
def update_admin_user_status(
    user_id: int,
    status_data: AdminUserStatusUpdate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):

    try:

        # 1. Start a write transaction.
        db.execute(text("BEGIN IMMEDIATE"))

        # 2. Find the target account.
        target_user = db.get(User, user_id)

        if target_user is None:

            raise HTTPException(
                status_code=404,
                detail="User account not found."
            )

        # 3. Prevent self-deactivation.
        if (
            target_user.id == current_admin.id
            and status_data.is_active is False
        ):

            raise HTTPException(
                status_code=409,
                detail="You cannot deactivate your own admin account."
            )

        # 4. Protect the last active administrator.
        if (
            target_user.role == "admin"
            and target_user.is_active
            and status_data.is_active is False
        ):

            active_admin_count = db.scalar(
                select(func.count())
                .select_from(User)
                .where(
                    User.role == "admin",
                    User.is_active.is_(True)
                )
            )

            if active_admin_count <= 1:

                raise HTTPException(
                    status_code=409,
                    detail="The last active administrator cannot be deactivated."
                )

        # 5. Update the account status.
        target_user.is_active = status_data.is_active

        db.commit()

        db.refresh(target_user)

        # 6. Return safe account information.
        return {
            "id": target_user.id,
            "full_name": target_user.full_name,
            "email": target_user.email,
            "role": target_user.role,
            "is_active": target_user.is_active,
            "created_at": target_user.created_at
        }

    except HTTPException:

        db.rollback()
        raise

    except Exception:

        db.rollback()
        raise


# ========================================
# HOST UPLOAD PROPERTY VERIFICATION EVIDENCE
# ========================================

@app.post(
    "/api/host/properties/{property_id}/evidence",
    response_model=PropertyEvidenceUploadResponse,
    status_code=201
)
async def upload_property_evidence(

    property_id: int,

    evidence_type: str = Form(...),

    file: UploadFile = File(...),

    current_user: User = Depends(get_current_owner),

    db: Session = Depends(get_db)

):

    # 1. Validate evidence category.

    if evidence_type not in EVIDENCE_TYPE_FIELDS:

        raise HTTPException(
            status_code=422,
            detail="Invalid evidence type."
        )

    # 2. Confirm property ownership.

    property_record = db.scalar(
        select(Property).where(
            Property.id == property_id,
            Property.owner_id == current_user.id
        )
    )

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found in your account."
        )

    # 3. Validate file type.

    content_type = (
        (file.content_type or "")
        .split(";")[0]
        .strip()
        .lower()
    )

    allowed_types = DOCUMENT_TYPES.copy()

    if evidence_type == "property_photo":

        allowed_types = {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp"
        }

    if content_type not in allowed_types:

        raise HTTPException(
            status_code=415,
            detail="Unsupported file format."
        )

    # 4. Read only up to the allowed limit plus one byte.

    content = await file.read(
        MAX_EVIDENCE_FILE_SIZE + 1
    )

    await file.close()

    if not content:

        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(content) > MAX_EVIDENCE_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="File size cannot exceed 5 MB."
        )

    # 5. Verify actual file content.

    if not validate_evidence_signature(content, content_type):

        raise HTTPException(
            status_code=415,
            detail="File content does not match its declared format."
        )

    # 6. Sanitize the original filename.

    original_filename = (
        (file.filename or "upload")
        .replace("\\", "/")
        .split("/")[-1]
    )

    original_filename = "".join(
        character
        for character in original_filename
        if character.isprintable()
    )[:255]

    if not original_filename:

        original_filename = "upload"

    # 7. Generate a private random storage key.

    extension = allowed_types[content_type]

    storage_key = f"{uuid4().hex}{extension}"

    EVIDENCE_STORAGE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    stored_path = EVIDENCE_STORAGE_DIR / storage_key

    # 8. Save the file and its database record.

    try:

        stored_path.write_bytes(content)

        evidence = PropertyEvidence(

            property_id=property_record.id,

            uploaded_by=current_user.id,

            evidence_type=evidence_type,

            original_filename=original_filename,

            storage_key=storage_key,

            content_type=content_type,

            file_size=len(content),

            review_status="pending"

        )

        db.add(evidence)

        # 9. Set the relevant StayTrust status to pending.

        verification_field = (
            EVIDENCE_TYPE_FIELDS[evidence_type]
        )

        setattr(
            property_record,
            verification_field,
            "pending"
        )

        property_record.last_verified_at = None

        # Previously approved or rejected listings must
        # return to the review queue after new evidence.
        if property_record.listing_status in [
            "approved",
            "rejected"
        ]:

            property_record.listing_status = "pending"

            property_record.is_active = False

        db.commit()

    except Exception:

        db.rollback()

        # Remove the physical file if the database
        # operation fails.
        stored_path.unlink(missing_ok=True)

        raise
    db.refresh(evidence)

    return {
        "id": evidence.id,
        "property_id": evidence.property_id,
        "uploaded_by": evidence.uploaded_by,
        "evidence_type": evidence.evidence_type,
        "original_filename": evidence.original_filename,
        "content_type": evidence.content_type,
        "file_size": evidence.file_size,
        "review_status": evidence.review_status,
        "uploaded_at": evidence.uploaded_at
    }

# ========================================
# GET PROPERTY EVIDENCE FOR ADMIN REVIEW
# ========================================

@app.get(
    "/api/admin/evidence",
    response_model=list[AdminEvidenceResponse]
)
def get_admin_evidence(

    review_status: str | None = Query(default=None),

    property_id: int | None = Query(default=None),

    evidence_type: str | None = Query(default=None),

    current_admin: User = Depends(get_current_admin),

    db: Session = Depends(get_db)

):

    # Validate review status.
    allowed_statuses = [
        "pending",
        "verified",
        "rejected"
    ]

    if (
        review_status is not None
        and review_status not in allowed_statuses
    ):

        raise HTTPException(
            status_code=422,
            detail="Invalid evidence review status."
        )

    # Validate evidence category.
    if (
        evidence_type is not None
        and evidence_type not in EVIDENCE_TYPE_FIELDS
    ):

        raise HTTPException(
            status_code=422,
            detail="Invalid evidence category."
        )

    # Retrieve evidence with property owner information.
    query = (
        select(
            PropertyEvidence,
            Property.name,
            User.full_name,
            User.email
        )
        .join(
            Property,
            PropertyEvidence.property_id == Property.id
        )
        .join(
            User,
            Property.owner_id == User.id
        )
    )

    if review_status is not None:

        query = query.where(
            PropertyEvidence.review_status == review_status
        )

    if property_id is not None:

        query = query.where(
            PropertyEvidence.property_id == property_id
        )

    if evidence_type is not None:

        query = query.where(
            PropertyEvidence.evidence_type == evidence_type
        )

    rows = db.execute(
        query.order_by(
            PropertyEvidence.uploaded_at.desc(),
            PropertyEvidence.id.desc()
        )
    ).all()

    return [
        {
            "id": evidence.id,
            "property_id": evidence.property_id,
            "property_name": property_name,
            "owner_name": owner_name,
            "owner_email": owner_email,
            "uploaded_by": evidence.uploaded_by,
            "evidence_type": evidence.evidence_type,
            "original_filename": evidence.original_filename,
            "content_type": evidence.content_type,
            "file_size": evidence.file_size,
            "review_status": evidence.review_status,
            "review_note": evidence.review_note,
            "reviewed_by": evidence.reviewed_by,
            "reviewed_at": evidence.reviewed_at,
            "uploaded_at": evidence.uploaded_at
        }
        for evidence, property_name, owner_name, owner_email in rows
    ]

# ========================================
# SECURE ADMIN EVIDENCE FILE RETRIEVAL
# ========================================

@app.get(
    "/api/admin/evidence/{evidence_id}/file"
)
def get_admin_evidence_file(

    evidence_id: int,

    current_admin: User = Depends(get_current_admin),

    db: Session = Depends(get_db)

):

    # 1. Find the evidence record.
    evidence = db.get(
        PropertyEvidence,
        evidence_id
    )

    if evidence is None:

        raise HTTPException(
            status_code=404,
            detail="Evidence record not found."
        )

    # 2. Resolve the private file path.
    storage_root = EVIDENCE_STORAGE_DIR.resolve()

    file_path = (
        storage_root / evidence.storage_key
    ).resolve()

    # 3. Prevent path traversal.
    if (
        file_path.parent != storage_root
        or Path(evidence.storage_key).name != evidence.storage_key
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid evidence storage reference."
        )

    # 4. Check that the physical file exists.
    if not file_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Evidence file not found in private storage."
        )

    # 5. Return the file as an authenticated download.
    return FileResponse(
        path=file_path,
        media_type=evidence.content_type,
        filename=evidence.original_filename,
        content_disposition_type="attachment"
    )

# ========================================
# REVIEW PROPERTY VERIFICATION EVIDENCE
# ========================================

@app.patch(
    "/api/admin/evidence/{evidence_id}/review",
    response_model=AdminEvidenceResponse
)
def review_property_evidence(

    evidence_id: int,

    review_data: AdminEvidenceReview,

    current_admin: User = Depends(get_current_admin),

    db: Session = Depends(get_db)

):

    # 1. Find the evidence.
    evidence = db.get(
        PropertyEvidence,
        evidence_id
    )

    if evidence is None:

        raise HTTPException(
            status_code=404,
            detail="Evidence record not found."
        )

    # 2. Only pending evidence can be reviewed.
    if evidence.review_status != "pending":

        raise HTTPException(
            status_code=409,
            detail="This evidence has already been reviewed."
        )

    # 3. Validate the review note.
    review_note = (
        review_data.review_note.strip()
        if review_data.review_note
        else None
    )

    if review_note and len(review_note) > 1000:

        raise HTTPException(
            status_code=422,
            detail="Review note cannot exceed 1000 characters."
        )

    # 4. Update evidence review information.
    evidence.review_status = review_data.review_status

    evidence.review_note = review_note

    evidence.reviewed_by = current_admin.id

    evidence.reviewed_at = datetime.now(timezone.utc)

    # 5. Synchronize the corresponding StayTrust category.
    property_record = db.get(
        Property,
        evidence.property_id
    )

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Associated property not found."
        )

    verification_field = (
        EVIDENCE_TYPE_FIELDS[evidence.evidence_type]
    )

    # Only the newest evidence submission for this category
    # determines the current category status.
    latest_evidence = db.scalar(
        select(PropertyEvidence)
        .where(
            PropertyEvidence.property_id == evidence.property_id,
            PropertyEvidence.evidence_type == evidence.evidence_type
        )
        .order_by(
            PropertyEvidence.id.desc()
        )
        .limit(1)
    )
    
    # Determine whether this is the newest submission.
    is_latest_evidence = (
        latest_evidence is not None
        and latest_evidence.id == evidence.id
    )

    if is_latest_evidence:

        setattr(
            property_record,
            verification_field,
            evidence.review_status
        )

        property_record.last_verified_at = None

        # Only the newest rejected evidence
        # should reject the listing.
        if evidence.review_status == "rejected":

            property_record.listing_status = "rejected"

            property_record.is_active = False


    # 7. Save everything together.
    try:

        db.commit()

        db.refresh(evidence)

    except Exception:

        db.rollback()
        raise

    # 8. Retrieve owner information for the response.
    owner = db.get(
        User,
        property_record.owner_id
    )

    # 9. Return the updated evidence.
    return {
        "id": evidence.id,
        "property_id": evidence.property_id,
        "property_name": property_record.name,
        "owner_name": owner.full_name,
        "owner_email": owner.email,
        "uploaded_by": evidence.uploaded_by,
        "evidence_type": evidence.evidence_type,
        "original_filename": evidence.original_filename,
        "content_type": evidence.content_type,
        "file_size": evidence.file_size,
        "review_status": evidence.review_status,
        "review_note": evidence.review_note,
        "reviewed_by": evidence.reviewed_by,
        "reviewed_at": evidence.reviewed_at,
        "uploaded_at": evidence.uploaded_at
    }

# ========================================
# GET EVIDENCE FOR A HOST'S OWN PROPERTY
# ========================================

@app.get(
    "/api/host/properties/{property_id}/evidence",
    response_model=HostEvidenceDashboardResponse
)
def get_host_property_evidence(

    property_id: int,

    current_user: User = Depends(get_current_owner),

    db: Session = Depends(get_db)

):

    # 1. Verify that the property belongs to this host.

    property_record = db.scalar(
        select(Property).where(
            Property.id == property_id,
            Property.owner_id == current_user.id
        )
    )

    if property_record is None:

        raise HTTPException(
            status_code=404,
            detail="Property not found in your account."
        )

    # 2. Retrieve evidence for this property only.

    evidence_records = db.scalars(
        select(PropertyEvidence)
        .where(
            PropertyEvidence.property_id == property_id
        )
        .order_by(
            PropertyEvidence.uploaded_at.desc(),
            PropertyEvidence.id.desc()
        )
    ).all()

    # 3. Return verification progress and submission history.

    return {

        "property_id": property_record.id,

        "property_name": property_record.name,

        "listing_status": property_record.listing_status,

        "owner_identity_status":
            property_record.owner_identity_status,

        "contact_status":
            property_record.contact_status,

        "address_status":
            property_record.address_status,

        "photo_review_status":
            property_record.photo_review_status,

        "evidence": [

            {
                "id": item.id,

                "property_id": item.property_id,

                "evidence_type": item.evidence_type,

                "original_filename": item.original_filename,

                "content_type": item.content_type,

                "file_size": item.file_size,

                "review_status": item.review_status,

                "review_note": item.review_note,

                "uploaded_at": item.uploaded_at,

                "reviewed_at": item.reviewed_at

            }

            for item in evidence_records

        ]

    }
