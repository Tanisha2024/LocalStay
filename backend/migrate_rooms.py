
from sqlalchemy import inspect, select

from .database import Base, engine, SessionLocal
from . import models
from .models import Property, Room, Booking


def migrate_rooms():

    print("\n========== LOCALSTAY ROOM MIGRATION ==========")

    # 1. Create any new tables that do not exist.
    # This creates the rooms table while preserving existing tables.

    Base.metadata.create_all(bind=engine)

    print("Database tables checked.")


    # 2. Check whether the existing bookings table has room_id.

    inspector = inspect(engine)

    booking_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "room_id" not in booking_columns:

        # Add the new nullable column without deleting existing bookings.
        with engine.begin() as connection:

            connection.exec_driver_sql(
                "ALTER TABLE bookings "
                "ADD COLUMN room_id INTEGER REFERENCES rooms(id)"
            )

        print("Added room_id column to bookings.")

    else:

        print("room_id column already exists.")


    # 3. Create one initial bookable unit for each existing property.

    db = SessionLocal()

    try:

        properties = db.scalars(
            select(Property).order_by(Property.id)
        ).all()

        rooms_created = 0

        room_by_property = {}

        for property_record in properties:

            # Check whether this property already has a room.
            existing_room = db.scalar(
                select(Room).where(
                    Room.property_id == property_record.id
                ).order_by(Room.id)
            )

            if existing_room is None:

                # Create one initial unit using the existing listing data.
                initial_room = Room(
                    property_id=property_record.id,
                    room_name="Primary unit",
                    room_type="Existing listing unit",
                    max_guests=property_record.max_guests,
                    nightly_rate=property_record.price_per_night,
                    cleaning_fee=property_record.cleaning_fee,
                    platform_fee=property_record.platform_fee,
                    is_active=True
                )

                db.add(initial_room)
                db.flush()

                existing_room = initial_room

                rooms_created += 1

            room_by_property[property_record.id] = existing_room


        # 4. Assign existing bookings to their property's initial room.

        legacy_bookings = db.scalars(
            select(Booking).where(Booking.room_id.is_(None))
        ).all()

        bookings_updated = 0

        for booking in legacy_bookings:

            matching_room = room_by_property.get(
                booking.property_id
            )

            if matching_room is None:

                raise ValueError(
                    f"No room found for booking {booking.id}"
                )

            booking.room_id = matching_room.id

            bookings_updated += 1


        # 5. Save all migration changes.

        db.commit()

        print("\nMigration completed successfully.")

        print("Properties:", len(properties))

        print("New rooms created:", rooms_created)

        print("Existing bookings assigned to rooms:", bookings_updated)

        print("Total rooms:", db.query(Room).count())

        print("Total bookings:", db.query(Booking).count())


    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


    # 6. Verify the resulting database structure.

    final_inspector = inspect(engine)

    print("\nDatabase tables:")

    for table in final_inspector.get_table_names():

        print("-", table)


    final_booking_columns = [
        column["name"]
        for column in final_inspector.get_columns("bookings")
    ]

    print("\nBooking table columns:")

    for column in final_booking_columns:

        print("-", column)


if __name__ == "__main__":

    migrate_rooms()
