
from pathlib import Path
from datetime import datetime, time
from decimal import Decimal

import pandas as pd

from sqlalchemy import select

from .database import SessionLocal
from .models import User, Property, Amenity


# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CSV_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "properties_clean.csv"
)


# ==========================================
# 2. HELPER FUNCTIONS
# ==========================================

def convert_time(value):
    """Convert CSV time strings into Python time objects."""

    return datetime.strptime(str(value), "%H:%M").time()


def convert_datetime(value):
    """Convert CSV dates into Python datetime objects."""

    if pd.isna(value):
        return None

    return pd.Timestamp(value).to_pydatetime()


def convert_boolean(value):
    """Convert CSV boolean values into Python booleans."""

    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in ("true", "1", "yes")


def get_or_create_owner(session, owner_ref):
    """Find an existing demo owner or create one."""

    owner = session.scalar(
        select(User).where(User.external_ref == owner_ref)
    )

    if owner is None:

        owner_number = owner_ref.split("-")[-1]

        owner = User(
            external_ref=owner_ref,
            full_name=f"Demo Host {owner_number}",
            email=f"{owner_ref}@localstay.example",
            hashed_password=None,
            role="owner",
            is_active=True
        )

        session.add(owner)
        session.flush()

        print("Created owner:", owner_ref)

    return owner


def get_or_create_amenity(session, amenity_name):
    """Find an existing amenity or create it."""

    amenity = session.scalar(
        select(Amenity).where(Amenity.name == amenity_name)
    )

    if amenity is None:

        amenity = Amenity(name=amenity_name)

        session.add(amenity)
        session.flush()

        print("Created amenity:", amenity_name)

    return amenity


# ==========================================
# 3. MAIN SEEDING FUNCTION
# ==========================================

def seed_database():

    print("\n========== LOCALSTAY DATABASE SEEDING ==========")

    # Check whether the cleaned CSV exists.
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Cleaned CSV not found: {CSV_PATH}"
        )

    # Read the cleaned dataset.
    df = pd.read_csv(CSV_PATH)

    if df.empty:
        raise ValueError("Cleaned property dataset is empty.")

    print("\nProperties found in CSV:", len(df))

    session = SessionLocal()

    try:

        # ==================================
        # 4. PROCESS EACH PROPERTY
        # ==================================

        for _, row in df.iterrows():

            slug = str(row["slug"]).strip()
            owner_ref = str(row["owner_ref"]).strip()

            # Get or create the property owner.
            owner = get_or_create_owner(
                session,
                owner_ref
            )

            # ==================================
            # 5. PROCESS AMENITIES
            # ==================================

            amenity_objects = []

            amenity_names = [
                item.strip()
                for item in str(row["amenities"]).split("|")
                if item.strip()
            ]

            for amenity_name in amenity_names:

                amenity = get_or_create_amenity(
                    session,
                    amenity_name
                )

                amenity_objects.append(amenity)

            # ==================================
            # 6. PREPARE PROPERTY INFORMATION
            # ==================================

            property_data = {

                "name": str(row["name"]),
                "owner": owner,

                "city": str(row["city"]),
                "state": str(row["state"]),
                "locality": str(row["locality"]),

                "property_type": str(row["property_type"]),
                "description": str(row["description"]),

                "price_per_night": Decimal(
                    str(row["price_per_night"])
                ),

                "cleaning_fee": Decimal(
                    str(row["cleaning_fee"])
                ),

                "platform_fee": Decimal(
                    str(row["platform_fee"])
                ),

                "max_guests": int(row["max_guests"]),
                "bedrooms": int(row["bedrooms"]),
                "bathrooms": int(row["bathrooms"]),

                "image_url": (
                    None if pd.isna(row["image_url"])
                    else str(row["image_url"])
                ),

                "check_in_time": convert_time(
                    row["check_in_time"]
                ),

                "check_out_time": convert_time(
                    row["check_out_time"]
                ),

                "cancellation_policy": str(
                    row["cancellation_policy"]
                ),

                "listing_status": str(row["listing_status"]),
                "is_active": convert_boolean(row["is_active"]),

                "owner_identity_status": str(
                    row["owner_identity_status"]
                ),

                "contact_status": str(row["contact_status"]),
                "address_status": str(row["address_status"]),
                "photo_review_status": str(
                    row["photo_review_status"]
                ),

                "last_verified_at": convert_datetime(
                    row["last_verified_at"]
                ),

                "step_free_entrance": str(
                    row["step_free_entrance"]
                ),

                "lift_available": str(row["lift_available"]),

                "wheelchair_accessible_room": str(
                    row["wheelchair_accessible_room"]
                ),

                "accessible_bathroom": str(
                    row["accessible_bathroom"]
                ),

                "accessible_parking": str(
                    row["accessible_parking"]
                ),

                "amenities": amenity_objects
            }

            # ==================================
            # 7. INSERT OR UPDATE PROPERTY
            # ==================================

            existing_property = session.scalar(
                select(Property).where(Property.slug == slug)
            )

            if existing_property is None:

                property_data["slug"] = slug

                new_property = Property(**property_data)

                session.add(new_property)

                print("Inserted property:", slug)

            else:

                for field, value in property_data.items():
                    setattr(existing_property, field, value)

                print("Updated property:", slug)

        # ==================================
        # 8. SAVE ALL CHANGES
        # ==================================

        session.commit()

        print("\n========== SEEDING COMPLETED ==========")

    except Exception:

        session.rollback()

        print("\nSeeding failed. Database changes rolled back.")

        raise

    finally:

        session.close()

    # ======================================
    # 9. VERIFY DATABASE RECORDS
    # ======================================

    verification_session = SessionLocal()

    try:

        total_users = len(
            verification_session.scalars(
                select(User).where(User.role == "owner")
            ).all()
        )

        total_properties = len(
            verification_session.scalars(
                select(Property)
            ).all()
        )

        total_amenities = len(
            verification_session.scalars(
                select(Amenity)
            ).all()
        )

        print("\nDATABASE VERIFICATION")
        print("-----------------------------")
        print("Demo owners:", total_users)
        print("Properties:", total_properties)
        print("Unique amenities:", total_amenities)

    finally:

        verification_session.close()


# ==========================================
# 10. PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    seed_database()
