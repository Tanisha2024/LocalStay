from sqlalchemy import select

from .database import SessionLocal
from .models import User, Property, Booking


def assign_demo_property():

    db = SessionLocal()

    try:
        # Find the registered host.
        host = db.scalar(
            select(User).where(
                User.email == "demo.host@example.com"
            )
        )

        if host is None or host.role != "owner":
            raise ValueError("Demo owner account not found.")

        # Find Casa Sol.
        property_record = db.scalar(
            select(Property).where(
                Property.slug == "casa-sol"
            )
        )

        if property_record is None:
            raise ValueError("Casa Sol not found.")

        # Do not transfer a property with existing bookings.
        existing_booking = db.scalar(
            select(Booking.id).where(
                Booking.property_id == property_record.id
            ).limit(1)
        )

        if existing_booking is not None:
            raise ValueError(
                "Casa Sol has bookings. Ownership was not changed."
            )

        previous_owner_id = property_record.owner_id

        # Assign Casa Sol to Demo Host.
        property_record.owner_id = host.id

        db.commit()

        print("Demo property assigned successfully.")
        print("Property:", property_record.name)
        print("Previous owner ID:", previous_owner_id)
        print("New owner:", host.full_name)
        print("New owner ID:", host.id)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    assign_demo_property()