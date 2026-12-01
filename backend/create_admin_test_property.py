
from datetime import time

from sqlalchemy import select

from .database import SessionLocal
from .models import User, Property


def create_test_property():

    db = SessionLocal()

    try:

        # Find the existing Demo Host.
        host = db.scalar(
            select(User).where(
                User.email == "demo.host@example.com",
                User.role == "owner"
            )
        )

        if host is None:
            raise ValueError("Demo Host account not found.")

        # Prevent duplicate test properties.
        existing = db.scalar(
            select(Property).where(
                Property.slug == "admin-review-demo"
            )
        )

        if existing is not None:

            print("Test property already exists.")
            print("Property ID:", existing.id)
            print("Listing status:", existing.listing_status)
            return

        # Create a clearly identified test listing.
        test_property = Property(

            slug="admin-review-demo",

            name="LocalStay Admin Review Test Listing",

            owner_id=host.id,

            city="Gurugram",
            state="Haryana",
            locality="Demo Test Locality",

            property_type="Homestay",

            description=(
                "Synthetic test listing for testing the "
                "LocalStay Admin verification workflow. "
                "Not a real accommodation."
            ),

            price_per_night=2500,

            cleaning_fee=0,

            platform_fee=0,

            max_guests=2,

            bedrooms=1,

            bathrooms=1,

            image_url=None,

            check_in_time=time(14, 0),

            check_out_time=time(11, 0),

            cancellation_policy="flexible",

            listing_status="pending",

            is_active=False,

            owner_identity_status="pending",

            contact_status="pending",

            address_status="pending",

            photo_review_status="pending"

        )

        db.add(test_property)

        db.commit()

        db.refresh(test_property)

        print("Test property created successfully!")
        print("Property ID:", test_property.id)
        print("Property:", test_property.name)
        print("Owner:", host.full_name)
        print("Listing status:", test_property.listing_status)
        print("Active:", test_property.is_active)

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":
    create_test_property()
