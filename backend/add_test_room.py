
from sqlalchemy import select

from .database import SessionLocal
from .models import Property, Room


def add_test_room():

    db = SessionLocal()

    try:

        # Find Fernwood Cabin.
        property_record = db.scalar(
            select(Property).where(
                Property.slug == "fernwood"
            )
        )

        if property_record is None:
            raise ValueError("Fernwood property not found.")

        # Avoid creating duplicate test rooms.
        existing_room = db.scalar(
            select(Room).where(
                Room.property_id == property_record.id,
                Room.room_name == "Demo Unit 2"
            )
        )

        if existing_room:
            print("Test room already exists.")
            print("Room ID:", existing_room.id)
            return

        # Create a second demo bookable unit.
        new_room = Room(
            property_id=property_record.id,
            room_name="Demo Unit 2",
            room_type="Test inventory unit",
            max_guests=property_record.max_guests,
            nightly_rate=property_record.price_per_night,
            cleaning_fee=property_record.cleaning_fee,
            platform_fee=property_record.platform_fee,
            is_active=True
        )

        db.add(new_room)
        db.commit()
        db.refresh(new_room)

        print("Second demo unit created successfully.")
        print("Property:", property_record.name)
        print("Room name:", new_room.room_name)
        print("Room ID:", new_room.id)
        print("Nightly rate:", new_room.nightly_rate)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    add_test_room()
