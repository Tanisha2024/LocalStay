
"""
LocalStay - StayMatch Property Search Engine

Retrieves approved properties from SQLite, applies
guest requirements, checks room availability and
ranks suitable properties.
"""

import re

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.models import Property, Room, Booking

from backend.ai.staymatch_schemas import (
    StayMatchRequest,
    StayMatchIntent,
    StayMatchPropertyResult
)
from backend.ai.embedding_service import(
    calculate_semantic_similarity
)


# ========================================
# 1. TEXT NORMALIZATION
# ========================================

def normalize_text(value: str) -> str:
    """Normalize text for case-insensitive comparisons."""

    return re.sub(
        r"[^a-z0-9]",
        "",
        value.lower().strip()
    )


#=====================
#2. AMENITY MATCHING
#=====================
AMENITY_ALIASES={
     "wirelessinternet": "wifi",
    "wifi": "wifi",
    "wireless": "wifi",

    "carparking": "parking",
    "freeparking": "parking",
    "parking": "parking",

    "kitchenette": "kitchen",
    "kitchen": "kitchen",

    "swimmingpool": "swimmingpool",
    "privatepool": "privatepool",
    "pool": "swimmingpool",

    "garden": "garden"
}


def canonical_amenity(value: str) -> str:

    normalized = normalize_text(value)

    return AMENITY_ALIASES.get(
        normalized,
        normalized
    )


def has_required_amenities(
    required: list[str],
    actual: list[str]
) -> bool:

    actual_names = {
        canonical_amenity(name)
        for name in actual
    }

    for amenity in required:

        requested = canonical_amenity(amenity)

        # A swimming-pool request accepts either type.
        if requested == "swimmingpool":

            if not actual_names.intersection({
                "swimmingpool",
                "privatepool"
            }):
                return False

        # A private-pool request requires an explicitly
        # listed private pool.
        elif requested not in actual_names:

            return False

    return True


# ========================================
# 3. PROPERTY LOCATION MATCHING
# ========================================

def matches_location(
    property_record: Property,
    intent: StayMatchIntent
) -> bool:

    if intent.destination:

        destination = normalize_text(intent.destination)

        location_values = [
            property_record.city,
            property_record.state,
            property_record.locality
        ]

        if not any(
            destination in normalize_text(value)
            for value in location_values
        ):
            return False

    if intent.state:

        if normalize_text(intent.state) not in normalize_text(
            property_record.state
        ):
            return False

    if intent.locality:

        if normalize_text(intent.locality) not in normalize_text(
            property_record.locality
        ):
            return False

    return True


# ========================================
# 4. PROPERTY TYPE MATCHING
# ========================================

def matches_property_type(
    property_record: Property,
    requested_types: list[str]
) -> bool:

    if not requested_types:
        return True

    actual_type = normalize_text(
        property_record.property_type
    )

    return any(
        normalize_text(requested_type) == actual_type
        for requested_type in requested_types
    )


# ========================================
# 5. ACCESSIBILITY MATCHING
# ========================================

ACCESSIBILITY_FIELDS = {
    "stepfreeentrance": "step_free_entrance",
    "wheelchairaccessibleroom": "wheelchair_accessible_room",
    "accessiblebathroom": "accessible_bathroom",
    "accessibleparking": "accessible_parking",
    "lift": "lift_available",
    "elevator": "lift_available",
    "liftavailable": "lift_available"
}


def matches_accessibility(
    property_record: Property,
    requirements: list[str]
) -> bool:

    for requirement in requirements:

        field_name = ACCESSIBILITY_FIELDS.get(
            normalize_text(requirement)
        )

        # Unknown accessibility requirements are not
        # treated as verified matches.
        if field_name is None:
            return False

        actual_value = getattr(
            property_record,
            field_name
        )

        if actual_value != "yes":
            return False

    return True


# ========================================
# 6. PROPERTY SEARCH TEXT
# ========================================

def get_property_search_text(
    property_record: Property,
    amenity_names: list[str]
) -> str:

    values = [
        property_record.name,
        property_record.description,
        property_record.city,
        property_record.state,
        property_record.locality,
        property_record.property_type,
        *amenity_names
    ]

    return " ".join(
        value or ""
        for value in values
    ).lower()


# ========================================
# 7. FEATURE MATCHING
# ========================================

def feature_is_present(
    feature: str,
    search_text: str
) -> bool:

    normalized_feature = normalize_text(feature)

    normalized_text = normalize_text(search_text)

    return bool(
        normalized_feature
        and normalized_feature in normalized_text
    )


# ========================================
# 8. MATCH SCORE CALCULATION
# ========================================

def calculate_match_score(
    intent: StayMatchIntent,
    guests: int,
    best_room: Room,
    nights: int | None,
    semantic_similarity: float | None,
    estimated_total: Decimal | None,
    actual_amenities: list[str],
    search_text: str
) -> tuple[float, list[str]]:

    score = 0.0
    total_weight = 0.0
    reasons = []

    # 1. Location relevance: 25 points.

    if (
        intent.destination
        or intent.state
        or intent.locality
    ):

        total_weight += 25

        reasons.append(
            "Matches your requested destination and location."
        )

        score += 25

    # 2. Budget satisfaction: 25 points.

    if intent.max_budget is not None:

        total_weight += 25

        budget = Decimal(str(intent.max_budget))

        if intent.budget_basis == "per_night":

            price_matches = (
                best_room.nightly_rate <= budget
            )

            if price_matches:

                reasons.append(
                    f"Room price ₹{best_room.nightly_rate} per night "
                    f"is within your ₹{budget} budget."
                )

        else:

            price_matches = (
                estimated_total is not None
                and estimated_total <= budget
            )

            if price_matches:

                reasons.append(
                    f"Estimated stay price ₹{estimated_total} "
                    f"is within your ₹{budget} total budget."
                )

        if price_matches:
            score += 25

    # 3. Guest capacity: 15 points.

    total_weight += 15

    if best_room.max_guests >= guests:

        score += 15

        reasons.append(
            f"Selected room accommodates {guests} guests "
            f"(maximum capacity: {best_room.max_guests})."
        )

    # 4. Requested amenities: 20 points.

    if intent.required_amenities:

        total_weight += 20

        if has_required_amenities(
            intent.required_amenities,
            actual_amenities
        ):

            score += 20

            reasons.append(
                "Includes your requested amenities: "
                + ", ".join(intent.required_amenities)
                + "."
            )

    # 5. Property type: 10 points.

    if intent.preferred_property_types:

        total_weight += 10

        reasons.append(
            "Matches your preferred property type."
        )

        score += 10

    # 6. Accessibility requirements: 5 points.

    if intent.accessibility_needs:

        total_weight += 5

        score += 5

        reasons.append(
            "Matches your specified accessibility requirements."
        )

    
    # 7. Semantic preference matching: 10 points.

    if intent.preferred_features:

        total_weight += 10

        if semantic_similarity is not None:

        # Cosine similarity is used as a soft ranking signal.
        # Do not treat it as proof that a property has a feature.

            bounded_similarity = max(
                0.0,
                min(1.0, semantic_similarity)
            )

            score += 10 * bounded_similarity

            if semantic_similarity >= 0.45:

                reasons.append(
                    "Property description is semantically "
                    "similar to your preference: "
                    + ", ".join(intent.preferred_features)
                    + "."
            )
    

    # ------------------------------------
    # Calculate normalized match score.
    # ------------------------------------

    if total_weight == 0:

        return 0.0, [
            "No specific matching preferences were provided."
        ]

    final_score = (
        score / total_weight
    ) * 100

    return round(final_score, 2), reasons



# ========================================
# 9. TRUEPRICE CALCULATION
# ========================================

def calculate_room_total(
    room: Room,
    nights: int
) -> Decimal:

    return (
        room.nightly_rate * nights
        + room.cleaning_fee
        + room.platform_fee
    )


# ========================================
# 10. MAIN PROPERTY SEARCH ENGINE
# ========================================

def search_staymatch_properties(
    db: Session,
    request: StayMatchRequest,
    intent: StayMatchIntent
) -> list[StayMatchPropertyResult]:

    # ------------------------------------
    # Determine guest requirements.
    # ------------------------------------

    guests = (
        request.guests
        if request.guests is not None
        else intent.requested_guests or 1
    )

    check_in = request.check_in
    check_out = request.check_out

    if intent.max_budget is not None:

        if intent.budget_basis == "unspecified":

            raise ValueError(
                "Please specify whether your budget "
                "is per night or for the entire stay."
            )

        if intent.budget_basis == "total_stay" and check_in is None:

            raise ValueError(
                "Please provide check-in and check-out "
                "dates to apply your total-stay budget."
            )

    nights = None

    if check_in is not None and check_out is not None:

        if check_in < date.today():

            raise ValueError(
                "Check-in date cannot be in the past."
            )

        nights = (check_out - check_in).days

        if nights <= 0:

            raise ValueError(
                "Check-out must be after check-in."
            )

    # ------------------------------------
    # Retrieve approved properties.
    # ------------------------------------

    query = (

        select(Property)

        .options(
            selectinload(Property.amenities),
            selectinload(Property.rooms)
        )

        .where(
            Property.is_active.is_(True),
            Property.listing_status == "approved",
            Property.max_guests >= guests
        )

    )

    properties = db.scalars(query).all()
    # ========================================
    # SEMANTIC PROPERTY RANKING
    # ========================================

    semantic_query = " ".join(
        intent.preferred_features
    ).strip()

    semantic_scores = {}

    # Only calculate similarity when preferences
    # and candidate properties are available.
    if semantic_query and properties:

        property_documents = [

            get_property_search_text(
                property_record,
                [
                    amenity.name
                    for amenity in property_record.amenities
                ]
            )

            for property_record in properties

        ]

        similarity_scores = calculate_semantic_similarity(
            semantic_query,
            property_documents
        )

        semantic_scores = {

            property_record.id: similarity

            for property_record, similarity
            in zip(properties, similarity_scores)

        }

    # ------------------------------------
    # Collect property recommendations.
    # ------------------------------------

    recommendations = []

    required_amenities = intent.required_amenities

    preferred_types = intent.preferred_property_types

    preferred_features = intent.preferred_features

    for property_record in properties:

        # Apply location requirements.

        if not matches_location(
            property_record,
            intent
        ):
            continue

        # Apply property type requirements.

        if not matches_property_type(
            property_record,
            preferred_types
        ):
            continue

        # Apply accessibility requirements.

        if not matches_accessibility(
            property_record,
            intent.accessibility_needs
        ):
            continue

        # Read actual amenities.

        amenity_names = [
            amenity.name
            for amenity in property_record.amenities
        ]

        # All requested amenities are hard requirements.

        if not has_required_amenities(
            required_amenities,
            amenity_names
        ):
            continue

        # Prepare listing text.

        search_text = get_property_search_text(
            property_record,
            amenity_names
        )

        # Exclude listings that explicitly contain
        # an avoided feature in their listing text.

        if any(
            feature_is_present(feature, search_text)
            for feature in intent.avoid_features
        ):
            continue

        # --------------------------------
        # Find suitable active rooms.
        # --------------------------------

        suitable_rooms = [

            room

            for room in property_record.rooms

            if (
                room.is_active
                and room.max_guests >= guests
            )

        ]

        if not suitable_rooms:
            continue

        # --------------------------------
        # Apply per-night price limit.
        # --------------------------------

        if (
            intent.max_budget is not None
            and intent.budget_basis == "per_night"
        ):

            budget = Decimal(
                str(intent.max_budget)
            )

            suitable_rooms = [

                room
                for room in suitable_rooms
                if room.nightly_rate <= budget

            ]

        if not suitable_rooms:
            continue

        # --------------------------------
        # Calculate total-stay budget.
        # --------------------------------

        if (
            intent.max_budget is not None
            and intent.budget_basis == "total_stay"
        ):

            budget = Decimal(
                str(intent.max_budget)
            )

            suitable_rooms = [

                room

                for room in suitable_rooms

                if calculate_room_total(
                    room,
                    nights
                ) <= budget

            ]

        if not suitable_rooms:
            continue

        # --------------------------------
        # Check room availability.
        # --------------------------------

        if check_in is not None:

            room_ids = [
                room.id
                for room in suitable_rooms
            ]

            busy_room_ids = set(
                db.scalars(

                    select(Booking.room_id)

                    .where(
                        Booking.room_id.in_(room_ids),

                        Booking.status.in_([
                            "requested",
                            "confirmed"
                        ]),

                        Booking.check_in < check_out,

                        Booking.check_out > check_in
                    )

                ).all()
            )

            suitable_rooms = [

                room
                for room in suitable_rooms
                if room.id not in busy_room_ids

            ]

        if not suitable_rooms:
            continue

        # --------------------------------
        # Rank suitable rooms by cost.
        # --------------------------------

        if nights is not None:

            best_room = min(
                suitable_rooms,
                key=lambda room: calculate_room_total(
                    room,
                    nights
                )
            )

            estimated_total = calculate_room_total(
                best_room,
                nights
            )

        else:

            best_room = min(
                suitable_rooms,
                key=lambda room: room.nightly_rate
            )

            estimated_total = None
        # Calculate the accommodation subtotal.

        accommodation_subtotal = (
            best_room.nightly_rate * nights
            if nights is not None
            else None
)

        # --------------------------------
        # Calculate match score.
        # --------------------------------

        has_location = bool(
            intent.destination
            or intent.state
            or intent.locality
        )

        match_score, reasons = calculate_match_score(

            intent=intent,

            guests=guests,

            best_room=best_room,

            nights=nights,

            estimated_total=estimated_total,

            actual_amenities=amenity_names,

            semantic_similarity=semantic_scores.get(
                property_record.id
            ),

            search_text=search_text

)
        # --------------------------------
        # Build recommendation.
        # --------------------------------

        recommendation = StayMatchPropertyResult(

            property_id=property_record.id,

            slug=property_record.slug,

            name=property_record.name,

            city=property_record.city,

            state=property_record.state,

            locality=property_record.locality,

            property_type=property_record.property_type,

            description=property_record.description,

            image_url=property_record.image_url,

            base_nightly_rate=property_record.price_per_night,

            min_room_nightly_rate=min(
                room.nightly_rate
                for room in suitable_rooms
            ),
            recommended_room_id=best_room.id,
            recommended_room_name=best_room.room_name,
            recommended_room_nightly_rate=best_room.nightly_rate,
            accommodation_subtotal=accommodation_subtotal,
            cleaning_fee=best_room.cleaning_fee,
            platform_fee=best_room.platform_fee,
            amenities=amenity_names,

            match_score=match_score,

            matching_reasons=reasons,

            available_room_count=(
                len(suitable_rooms)
                if check_in is not None
                else None
            ),

            estimated_total_price=estimated_total

        )

        recommendations.append(recommendation)

    # ------------------------------------
    # Sort recommendations.
    # ------------------------------------

    recommendations.sort(

        key=lambda item: (
            -item.match_score,
            item.min_room_nightly_rate
        )

    )

    return recommendations[:request.limit]
