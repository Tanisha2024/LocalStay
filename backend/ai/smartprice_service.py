
from statistics import median, quantiles

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.models import Property
from backend.ai.smartprice_schemas import (
    SmartPriceComparable,
    SmartPriceRequest,
    SmartPriceResponse,
)


MIN_COMPARABLES = 3
MAX_COMPARABLES = 5


def _to_float(value) -> float:
    """Safely convert database numeric values to float."""
    return float(value or 0)


def _build_comparable(property_record: Property) -> SmartPriceComparable:
    """Convert a database property into a comparable-listing response."""

    return SmartPriceComparable(
        property_name=property_record.name,
        city=property_record.city,
        property_type=property_record.property_type,
        nightly_rate=_to_float(property_record.price_per_night),
        max_guests=property_record.max_guests,
        bedrooms=property_record.bedrooms or 0,
    )


def _sort_candidates(candidates, property_record):
    """Prefer listings with similar locality, capacity and bedrooms."""

    target_locality = (property_record.locality or "").strip().lower()
    target_guests = property_record.max_guests
    target_bedrooms = property_record.bedrooms or 0

    return sorted(
        candidates,
        key=lambda candidate: (
            0
            if (candidate.locality or "").strip().lower()
            == target_locality
            else 1,
            abs(candidate.max_guests - target_guests),
            abs((candidate.bedrooms or 0) - target_bedrooms),
        ),
    )


def generate_smartprice_insights(
    db: Session,
    owner_id: int,
    request: SmartPriceRequest,
) -> SmartPriceResponse:
    """Generate explainable pricing insights from existing listings."""

    # 1. Find the requested property owned by the logged-in host.
    property_record = (
        db.query(Property)
        .filter(
            Property.slug == request.property_slug,
            Property.owner_id == owner_id,
        )
        .first()
    )

    if property_record is None:
        raise LookupError("Property not found.")

    current_rate = _to_float(property_record.price_per_night)
    cleaning_fee = _to_float(property_record.cleaning_fee)
    platform_fee = _to_float(property_record.platform_fee)

    limitations = [
        "Only approved and active listings are considered.",
        "Booking history, occupancy, seasonality and local events are not included.",
        "Broader comparisons may include different property types.",
        "A suggested price range is not a guaranteed optimal price.",
    ]

    # 2. Confirm the fields needed for comparison.
    if not all(
        [
            property_record.city,
            property_record.state,
            property_record.property_type,
        ]
    ):
        return SmartPriceResponse(
            property_slug=property_record.slug,
            property_name=property_record.name,
            current_nightly_rate=current_rate,
            cleaning_fee=cleaning_fee,
            platform_fee=platform_fee,
            pricing_status="insufficient_data",
            comparison_scope="none",
            same_type_comparable_count=0,
            comparable_count=0,
            explanation=(
                "Comparison is unavailable because the property's "
                "city, state or property type is missing."
            ),
            limitations=limitations,
        )

    # 3. Common filters: only approved, active listings with valid rates.
    base_query = (
        db.query(Property)
        .filter(
            Property.id != property_record.id,
            Property.listing_status == "approved",
            Property.is_active.is_(True),
            Property.price_per_night.isnot(None),
            Property.price_per_night > 0,
            func.lower(Property.state)
            == property_record.state.strip().lower(),
        )
    )

    # 4. Find same-type listings in the same state.
    same_state_same_type = (
        base_query.filter(
            func.lower(Property.property_type)
            == property_record.property_type.strip().lower()
        ).all()
    )

    same_state_same_type = _sort_candidates(
        same_state_same_type,
        property_record,
    )

    # 5. Prefer same-city and same-type listings when enough exist.
    same_city_same_type = [
        candidate
        for candidate in same_state_same_type
        if (candidate.city or "").strip().lower()
        == property_record.city.strip().lower()
    ]

    same_type_count = len(same_state_same_type)

    if len(same_city_same_type) >= MIN_COMPARABLES:
        selected = same_city_same_type[:MAX_COMPARABLES]
        comparison_scope = "same_city_same_type"

    elif same_type_count >= MIN_COMPARABLES:
        selected = same_state_same_type[:MAX_COMPARABLES]
        comparison_scope = "same_state_same_type"

    else:
        # 6. Broaden to all property types in the same state.
        broader_candidates = base_query.all()

        broader_candidates = _sort_candidates(
            broader_candidates,
            property_record,
        )

        selected = broader_candidates[:MAX_COMPARABLES]

        comparison_scope = (
            "same_state_all_types"
            if selected
            else "none"
        )

    comparables = [
        _build_comparable(candidate)
        for candidate in selected
    ]

    comparable_rates = sorted(
        comparable.nightly_rate
        for comparable in comparables
    )

    comparable_count = len(comparable_rates)

    # 7. Calculate statistics for the selected comparison group.
    market_min = min(comparable_rates) if comparable_rates else None
    market_median = median(comparable_rates) if comparable_rates else None
    market_max = max(comparable_rates) if comparable_rates else None

        # 8. Do not recommend a price based on fewer than three
    # same-type listings.

    if same_type_count < MIN_COMPARABLES:

        if comparable_count == 0:

            explanation = (
                "No approved and active comparable or broader "
                "market-reference listings were found in this state."
            )

        else:

            explanation = (
                f"Found {comparable_count} broader market-reference "
                f"listings in {property_record.state}. "
                f"Only {same_type_count} approved and active listings "
                f"of the same property type ({property_record.property_type}) "
                f"were found. At least {MIN_COMPARABLES} same-type listings "
                "are required to suggest a price range. Broader references "
                "are shown for context only."
            )

        return SmartPriceResponse(
            property_slug=property_record.slug,
            property_name=property_record.name,
            current_nightly_rate=current_rate,
            cleaning_fee=cleaning_fee,
            platform_fee=platform_fee,
            pricing_status="insufficient_data",
            comparison_scope=comparison_scope,
            same_type_comparable_count=same_type_count,
            comparable_count=comparable_count,
            comparables=comparables,
            market_min_rate=market_min,
            market_median_rate=market_median,
            market_max_rate=market_max,
            suggested_min_rate=None,
            suggested_max_rate=None,
            explanation=explanation,
            limitations=limitations,
        )
    # 9. Calculate a suggested range only when the selected
    #    comparison group contains at least three same-type listings.
    quartiles = quantiles(
        comparable_rates,
        n=4,
        method="inclusive",
    )

    suggested_min = round(quartiles[0], 2)
    suggested_max = round(quartiles[2], 2)

    if comparison_scope == "same_city_same_type":
        comparison_description = (
            f"of the same type in {property_record.city}, "
            f"{property_record.state}"
    )
    else:
        comparison_description = (
            f"of the same type across {property_record.state}"
    )

    explanation = (
        f"Found {comparable_count} approved and active properties "
        f"{comparison_description}. Their nightly rates range from "
        f"₹{market_min:,.2f} to ₹{market_max:,.2f}, with a median "
        f"of ₹{market_median:,.2f}. The suggested range of "
        f"₹{suggested_min:,.2f} to ₹{suggested_max:,.2f} "
        "represents the 25th to 75th percentile of these rates."
)

    return SmartPriceResponse(
        property_slug=property_record.slug,
        property_name=property_record.name,
        current_nightly_rate=current_rate,
        cleaning_fee=cleaning_fee,
        platform_fee=platform_fee,
        pricing_status="available",
        comparison_scope=comparison_scope,
        same_type_comparable_count=same_type_count,
        comparable_count=comparable_count,
        comparables=comparables,
        market_min_rate=market_min,
        market_median_rate=market_median,
        market_max_rate=market_max,
        suggested_min_rate=suggested_min,
        suggested_max_rate=suggested_max,
        explanation=explanation,
        limitations=limitations,
    )
