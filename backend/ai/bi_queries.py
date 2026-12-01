from typing import Any

from sqlalchemy import (
    and_,
    case,
    distinct,
    func,
    select,
)
from sqlalchemy.orm import Session

from backend.models import (
    Booking,
    Property,
    PropertyEvidence,
    User,
)


# ========================================
# 1. BOOKING STATUS SUMMARY
# ========================================

def get_booking_status_summary(
    db: Session,
) -> list[dict[str, Any]]:

    statement = (
        select(
            Booking.status,
            func.count(Booking.id)
        )
        .group_by(Booking.status)
    )

    results = db.execute(statement).all()

    counts = {
        status: int(count)
        for status, count in results
    }

    # Include statuses even when their count is zero.
    statuses = [
        "requested",
        "confirmed",
        "rejected",
        "cancelled",
    ]

    return [
        {
            "status": status,
            "booking_count": counts.get(status, 0),
        }
        for status in statuses
    ]


# ========================================
# 2. CONFIRMED BOOKING VALUE
# ========================================

def get_confirmed_booking_value(
    db: Session,
) -> list[dict[str, Any]]:

    statement = select(
        func.count(Booking.id),
        func.coalesce(
            func.sum(Booking.total_amount),
            0
        ),
        func.coalesce(
            func.avg(Booking.total_amount),
            0
        ),
    ).where(
        Booking.status == "confirmed"
    )

    count, total_value, average_value = (
        db.execute(statement).one()
    )

    return [
        {
            "confirmed_booking_count": int(count or 0),
            "confirmed_booking_value": float(total_value or 0),
            "average_confirmed_booking_value": float(average_value or 0),
        }
    ]


# ========================================
# 3. PROPERTY LISTING SUMMARY
# ========================================

def get_property_listing_summary(
    db: Session,
) -> list[dict[str, Any]]:

    statement = (
        select(
            Property.listing_status,
            func.count(Property.id),
            func.coalesce(
                func.sum(
                    case(
                        (Property.is_active.is_(True), 1),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        .group_by(Property.listing_status)
    )

    results = db.execute(statement).all()

    counts = {
        status: {
            "property_count": int(count),
            "active_property_count": int(active_count),
        }
        for status, count, active_count in results
    }

    statuses = [
        "draft",
        "pending",
        "approved",
        "rejected",
    ]

    return [
        {
            "listing_status": status,
            "property_count": counts.get(
                status,
                {}
            ).get("property_count", 0),
            "active_property_count": counts.get(
                status,
                {}
            ).get("active_property_count", 0),
        }
        for status in statuses
    ]


# ========================================
# 4. DESTINATION BOOKING SUMMARY
# ========================================

def get_destination_booking_summary(
    db: Session,
) -> list[dict[str, Any]]:

    booking_count = func.count(Booking.id)

    booking_value = func.coalesce(
        func.sum(Booking.total_amount),
        0,
    )

    statement = (
        select(
            Property.city,
            booking_count.label("confirmed_bookings"),
            booking_value.label("confirmed_booking_value"),
        )
        .join(
            Booking,
            Booking.property_id == Property.id,
        )
        .where(
            Booking.status == "confirmed"
        )
        .group_by(Property.city)
        .order_by(
            booking_count.desc(),
            booking_value.desc(),
        )
        .limit(10)
    )

    results = db.execute(statement).all()

    return [
        {
            "city": city,
            "confirmed_bookings": int(count),
            "confirmed_booking_value": float(value or 0),
        }
        for city, count, value in results
    ]


# ========================================
# 5. HOST PERFORMANCE
# ========================================

def get_host_performance(
    db: Session,
) -> list[dict[str, Any]]:

    property_count = func.count(
        distinct(Property.id)
    )

    active_property_count = func.count(
        distinct(
            case(
                (
                    Property.is_active.is_(True),
                    Property.id,
                ),
                else_=None,
            )
        )
    )

    booking_count = func.count(
        distinct(Booking.id)
    )

    booking_value = func.coalesce(
        func.sum(Booking.total_amount),
        0,
    )

    statement = (
        select(
            User.id,
            User.full_name,
            property_count.label("property_count"),
            active_property_count.label("active_property_count"),
            booking_count.label("confirmed_bookings"),
            booking_value.label("confirmed_booking_value"),
        )
        .select_from(User)
        .outerjoin(
            Property,
            Property.owner_id == User.id,
        )
        .outerjoin(
            Booking,
            and_(
                Booking.property_id == Property.id,
                Booking.status == "confirmed",
            ),
        )
        .where(
            User.role == "owner"
        )
        .group_by(
            User.id,
            User.full_name,
        )
        .order_by(
            property_count.desc(),
            booking_count.desc(),
        )
        .limit(10)
    )

    results = db.execute(statement).all()

    return [
        {
            "host_id": host_id,
            "host_name": host_name,
            "property_count": int(properties or 0),
            "active_property_count": int(active_properties or 0),
            "confirmed_bookings": int(bookings or 0),
            "confirmed_booking_value": float(value or 0),
        }
        for (
            host_id,
            host_name,
            properties,
            active_properties,
            bookings,
            value,
        ) in results
    ]


# ========================================
# 6. STAYTRUST SUMMARY
# ========================================

def get_staytrust_summary(
    db: Session,
) -> list[dict[str, Any]]:

    # Count all properties.
    total_properties = db.scalar(
        select(func.count(Property.id))
    ) or 0

    # Count properties with all four checks verified.
    fully_verified = db.scalar(
        select(func.count(Property.id)).where(
            and_(
                Property.owner_identity_status == "verified",
                Property.contact_status == "verified",
                Property.address_status == "verified",
                Property.photo_review_status == "verified",
            )
        )
    ) or 0

    data = [
        {
            "record_type": "property_verification",
            "total_properties": int(total_properties),
            "all_four_checks_verified": int(fully_verified),
            "not_fully_verified": int(
                total_properties - fully_verified
            ),
        }
    ]

    # Count evidence by category and review status.
    statement = (
        select(
            PropertyEvidence.evidence_type,
            PropertyEvidence.review_status,
            func.count(PropertyEvidence.id),
        )
        .group_by(
            PropertyEvidence.evidence_type,
            PropertyEvidence.review_status,
        )
    )

    results = db.execute(statement).all()

    evidence_counts = {}

    for evidence_type, review_status, count in results:

        evidence_counts[
            (evidence_type, review_status)
        ] = int(count)

    categories = [
        "owner_identity",
        "contact",
        "address",
        "property_photo",
    ]

    statuses = [
        "pending",
        "verified",
        "rejected",
    ]

    for category in categories:

        category_data = {
            "record_type": "evidence_category",
            "evidence_type": category,
        }

        for status in statuses:

            category_data[status] = evidence_counts.get(
                (category, status),
                0,
            )

        data.append(category_data)

    return data


# ========================================
# 7. READ-ONLY ANALYTICS DISPATCHER
# ========================================

def run_bi_query(
    db: Session,
    metric: str,
) -> tuple[
    list[dict[str, Any]],
    list[str],
    list[str],
]:

    if metric == "booking_status_summary":

        data = get_booking_status_summary(db)

        sources = ["bookings"]

        limitations = [
            "Counts reflect all booking records currently stored.",
        ]

    elif metric == "confirmed_booking_value":

        data = get_confirmed_booking_value(db)

        sources = ["bookings"]

        limitations = [
            "Uses total_amount from confirmed bookings.",
            "Booking value is not proof of collected payment or platform profit.",
        ]

    elif metric == "property_listing_summary":

        data = get_property_listing_summary(db)

        sources = ["properties"]

        limitations = [
            "Property counts reflect current database records.",
        ]

    elif metric == "destination_booking_summary":

        data = get_destination_booking_summary(db)

        sources = ["properties", "bookings"]

        limitations = [
            "Only confirmed bookings are included.",
            "Results show up to the ten highest-ranked cities.",
            "Booking value is not proof of collected payment.",
        ]

    elif metric == "host_performance":

        data = get_host_performance(db)

        sources = ["users", "properties", "bookings"]

        limitations = [
            "Only accounts with the owner role are included.",
            "Results show up to ten hosts.",
            "Booking value is based on confirmed booking records.",
        ]

    elif metric == "staytrust_summary":

        data = get_staytrust_summary(db)

        sources = ["properties", "property_evidence"]

        limitations = [
            "A property counts as fully verified only when all four verification checks are marked verified.",
            "Evidence counts reflect stored submission review statuses.",
        ]

    else:

        return (
            [],
            [],
            ["This analytics operation is not supported."],
        )

    return data, sources, limitations