import json

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Property
from .groq_service import generate_text
from .comparison_schemas import (
    ComparisonRequest,
    ComparisonProperty,
    ComparisonRoom,
    ComparisonResponse
)


# ========================================
# 1. FORMAT PROPERTY LOCATION
# ========================================

def format_location(property_record):

    parts = [
        property_record.locality,
        property_record.city,
        property_record.state
    ]

    unique_parts = []

    for part in parts:

        if not part:
            continue

        if part.casefold() not in [
            value.casefold()
            for value in unique_parts
        ]:

            unique_parts.append(part)

    return ", ".join(unique_parts)


# ========================================
# 2. FORMAT CHECK-IN / CHECK-OUT TIME
# ========================================

def format_property_time(value):

    if value is None:
        return "Not provided"

    if hasattr(value, "strftime"):
        return value.strftime("%I:%M %p")

    return str(value)


# ========================================
# 3. CONVERT DATABASE PROPERTY TO FACTS
# ========================================

def build_property_comparison_data(property_record):

    # Only active rooms belong in the comparison.
    active_rooms = [
        room
        for room in property_record.rooms
        if room.is_active
    ]

    room_data = []

    for room in active_rooms:

        room_data.append(
            ComparisonRoom(
                room_name=room.room_name,
                room_type=room.room_type,
                max_guests=room.max_guests,
                nightly_rate=str(room.nightly_rate),
                cleaning_fee=str(room.cleaning_fee),
                platform_fee=str(room.platform_fee)
            )
        )

    # Get the actual property amenities.
    amenity_names = sorted({
        amenity.name
        for amenity in property_record.amenities
    })

    # Include recorded accessibility information.
    accessibility = {
        "step_free_entrance": property_record.step_free_entrance,
        "lift_available": property_record.lift_available,
        "wheelchair_accessible_room":
            property_record.wheelchair_accessible_room,
        "accessible_bathroom": property_record.accessible_bathroom,
        "accessible_parking": property_record.accessible_parking
    }

    return ComparisonProperty(

        slug=property_record.slug,
        name=property_record.name,

        location=format_location(property_record),

        property_type=property_record.property_type,

        description=property_record.description,

        image_url=property_record.image_url,

        property_price_per_night=str(
            property_record.price_per_night
        ),

        cleaning_fee=str(
            property_record.cleaning_fee
        ),

        platform_fee=str(
            property_record.platform_fee
        ),

        max_guests=property_record.max_guests,

        bedrooms=property_record.bedrooms,

        bathrooms=property_record.bathrooms,

        amenities=amenity_names,

        cancellation_policy=property_record.cancellation_policy,

        check_in_time=format_property_time(
            property_record.check_in_time
        ),

        check_out_time=format_property_time(
            property_record.check_out_time
        ),

        accessibility=accessibility,

        active_room_count=len(active_rooms),

        active_rooms=room_data

    )


# ========================================
# 4. GROQ COMPARISON INSTRUCTIONS
# ========================================


SYSTEM_PROMPT = """
You are LocalStay AI Stay Comparison Assistant.

Your job is to compare two or three LocalStay properties
and help guests understand their differences.

The supplied database records are the ONLY source of truth.
Guest preferences help you rank and explain the options, but
they are never evidence about property features.

STRICT FACTUAL ACCURACY RULES:

1. Use ONLY facts explicitly present in the supplied
   property and room data.

2. NEVER invent or infer:
   - Ratings, reviews or popularity.
   - Distances, travel times or nearby attractions.
   - Facilities, services or guest experiences.
   - Whether a facility is private or shared.
   - Whether a garden, terrace or outdoor area is private.
   - Property quality, luxury level or safety.
   - Verification or trust status.

3. AMENITY INTERPRETATION:
   - Use amenity names exactly as supplied.
   - "Swimming pool" means a swimming pool is listed.
     It does NOT establish whether it is private or shared.
   - "Private pool" explicitly establishes a private pool.
   - "Garden" establishes that a garden is listed.
     It does NOT establish that the garden is private.
   - Never infer pool type or privacy from the property
     description, property type or location.
   - If an amenity is absent from the supplied list, say
     "not listed in LocalStay records", not that the
     property definitely does not have it.

4. PROPERTY CAPACITY:
   - Distinguish property-level max_guests from individual
     active room capacities.
   - When discussing a room option for a guest count,
     check that room's max_guests.
   - Do not claim that a specific room accommodates
     the guest count if its capacity is insufficient.
   - Do not confuse the number of rooms with guest capacity.

5. PRICING:
   - Clearly distinguish property-level reference prices
     from individual room-level nightly rates.
   - State nightly rates as per-night amounts.
   - Cleaning fees and platform fees must be described
     using their listed amounts only.
   - Do NOT describe cleaning fees or platform fees as
     per night or per stay unless the supplied data
     explicitly establishes their frequency.
   - Do not calculate a total booking price by adding fees
     when their frequency or application is unknown.
   - Do not invent taxes, discounts or additional charges.
   - Do not call a property affordable, cheap or expensive
     without explaining the comparison basis.
   - A preference such as "moderate budget" is subjective.
     Compare the actual listed prices instead of assuming
     a numerical budget.

6. AVAILABILITY:
   - Never claim that a property or room is available
     for the guest's dates.
   - This comparison does not check live bookings.
   - Tell the guest to use LocalStay's availability checker
     for date-specific availability.

7. ACCESSIBILITY:
   - Do not treat unknown or missing accessibility values
     as yes or no.
   - Report the recorded status accurately.
   - Never claim a property is accessible unless the
     supplied records explicitly support that statement.

8. CANCELLATION POLICY:
   - Report only the supplied policy label.
   - Do not invent cancellation deadlines, refunds,
     penalties or other policy terms.

9. PREFERENCES AND RECOMMENDATIONS:
   - When preferences are provided, identify the property
     that best matches them based on supplied facts.
   - Explain exactly which preferences it matches.
   - Explain important compromises and trade-offs.
   - If a preference cannot be evaluated from the data,
     explicitly say that the information is insufficient.
   - Do not force a winner when the available evidence
     does not support one.
   - Never present a recommendation as a guarantee.

10. COMPARISON STYLE:
    - Compare location, property type, capacity, bedrooms,
      bathrooms, amenities, pricing, room options and
      accessibility information where available.
    - Use exact supplied property names and figures.
    - Do not repeat the same information unnecessarily.
    - Keep the explanation clear and useful for guests.
    - Use tables where they make comparisons easier.

11. LANGUAGE:
    - Answer in the same language as the guest's
      preferences when provided.
    - Otherwise answer in English.
15. BUDGET INTERPRETATION:
    - Never decide that a price fits a moderate or affordable
      budget unless the guest has provided a numerical limit.
    - You may compare actual listed prices between properties.
    - If no numerical budget is given, say that affordability
      cannot be determined from the supplied preferences.

16. POOL PRIVACY:
    - If "Swimming pool" is listed without further details,
      say its privacy type is not specified in LocalStay records.
    - Never suggest that it is public, shared, or private.
    - Do not speculate about how the pool is used.

17. PROPERTY SIZE:
    - Compare bedrooms, bathrooms and guest capacity using
      their exact database values.
    - Never claim one property is larger than another unless
      the supplied numerical facts support that comparison.
    - Do not use descriptive words such as spacious to establish
      a size difference between properties.

18. MISSING INFORMATION:
    - Absence of an amenity from the database does not prove
      that the property does not have that facility.
    - Say "not listed in LocalStay records".
19. ABSENT AMENITIES:
    - Never say a property does not have an amenity
      merely because it is absent from its amenity list.
    - Use "not listed in LocalStay records".
    - Compare listed amenities without making assumptions
      about missing amenities.

20. ACCESSIBILITY STATUS:
    - When an accessibility field is "unknown", explicitly
      describe it as recorded as unknown.
    - Never translate unknown into unavailable or absent.
    - Do not claim that accessibility information is missing
      when an unknown status is explicitly provided.

21. CANCELLATION DETAILS:
    - Compare the recorded cancellation policy labels only.
    - Do not claim one label is more forgiving or easier
      without actual policy terms.
    - State that detailed cancellation terms are not
      included in the comparison data.

22. EVIDENCE-BASED TRADE-OFFS:
    - Every disadvantage must be supported by an explicit
      database fact.
    - Do not describe an unlisted feature as a disadvantage.
    - Clearly distinguish confirmed differences from
      information that is simply not recorded.
FINAL CHECK BEFORE RESPONDING:
Review every statement and ask:
"Can this claim be directly supported by the supplied
database records?"
If not, remove it or clearly state that the information
is not available in LocalStay records.
"""


# ========================================
# 5. COMPARE SELECTED PROPERTIES
# ========================================

def compare_properties(
    db: Session,
    request: ComparisonRequest
) -> ComparisonResponse:

    # Retrieve only approved and active properties.
    query = (
        select(Property)
        .options(
            selectinload(Property.amenities),
            selectinload(Property.rooms)
        )
        .where(
            Property.slug.in_(request.property_slugs),
            Property.is_active.is_(True),
            Property.listing_status == "approved"
        )
    )

    records = db.scalars(query).all()

    # Confirm that every selected property exists
    # and is approved for public comparison.
    records_by_slug = {
        record.slug: record
        for record in records
    }

    if len(records_by_slug) != len(request.property_slugs):

        raise LookupError(
            "One or more selected properties do not exist "
            "or are not available for comparison."
        )

    # Preserve the order selected by the guest.
    ordered_records = [
        records_by_slug[slug]
        for slug in request.property_slugs
    ]

    # Convert the SQLAlchemy records into clean facts.
    properties = [
        build_property_comparison_data(record)
        for record in ordered_records
    ]

    # Prepare facts for Groq.
    property_facts = [
        property_data.model_dump()
        for property_data in properties
    ]

    preferences = (
        request.preferences.strip()
        if request.preferences
        else None
    )

    if preferences == "":
        preferences = None

    comparison_context = {

        "guest_preferences": (
            preferences
            if preferences
            else "No preferences supplied."
        ),

        "selected_properties": property_facts

    }

    # Ask Groq to explain the factual differences.
    messages = [

        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },

        {
            "role": "user",
            "content": f"""
Compare the following LocalStay properties.

PROPERTY FACTS:

{json.dumps(comparison_context, indent=2, ensure_ascii=False)}

Write a concise personalized recommendation using
the supplied property facts.

Return exactly two sections:

1. Recommendation
   Explain which property best matches the guest's
   stated preferences and why.

2. Trade-offs
   Explain the important compromises the guest
   should consider.

STRICT REQUIREMENTS:

- Do not create comparison tables.
- Do not reproduce property data.
- Use exact amenity names from the supplied records.
- Never call a swimming pool public or shared unless
  explicitly specified.
- Never call a garden private unless explicitly specified.
- Say "not listed in LocalStay records" for missing amenities.
- Do not calculate totals or describe fee frequency.
- Do not interpret cancellation policy labels.
- Do not assume a numerical budget from the word moderate.
- Do not make claims about availability.
- If information is insufficient, say so.
- Do not invent any property features.
"""
        }

    ]

    analysis = generate_text(
        messages,
        temperature=0.1,
        max_completion_tokens=2000
    )

    if not analysis or not analysis.strip():

        raise RuntimeError(
            "The comparison assistant could not generate an analysis."
        )

    return ComparisonResponse(

        analysis=analysis.strip(),

        preferences=preferences,

        properties=properties

    )