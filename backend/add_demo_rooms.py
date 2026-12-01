
"""
Add one illustrative demo room to every public property
that currently has only one room.

Safe properties:
- Existing room records are never modified.
- Existing bookings are never changed.
- Properties with two rooms are skipped.
- The internal Admin Review test listing is excluded.
- A SQLite backup is created before any changes.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from .database import SessionLocal
from .models import Property, Room


DATABASE_PATH = Path("data/localstay.db")

EXCLUDED_PROPERTY_NAME = "LocalStay Admin Review Test Listing"

EXPECTED_PROPERTY_COUNT = 20


def create_database_backup():

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_path = DATABASE_PATH.with_name(
        f"localstay_before_demo_rooms_{timestamp}.db"
    )

    source = sqlite3.connect(str(DATABASE_PATH))
    destination = sqlite3.connect(str(backup_path))

    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()

    return backup_path


def prepare_room_additions():

    db = SessionLocal()

    try:

        properties = db.execute(
            select(Property)
            .where(
                Property.name != EXCLUDED_PROPERTY_NAME
            )
            .order_by(Property.id)
        ).scalars().all()

        if len(properties) != EXPECTED_PROPERTY_COUNT:

            raise ValueError(
                f"Expected {EXPECTED_PROPERTY_COUNT} public properties, "
                f"but found {len(properties)}. "
                "No changes have been made."
            )

        additions = []

        print("\nCURRENT INVENTORY CHECK\n")

        for property_record in properties:

            existing_rooms = db.execute(
                select(Room)
                .where(
                    Room.property_id == property_record.id
                )
                .order_by(Room.id)
            ).scalars().all()

            room_count = len(existing_rooms)

            print(
                f"{property_record.name}: "
                f"{room_count} existing room(s)"
            )

            # Preserve properties that already have two rooms.
            if room_count == 2:
                print("  SKIPPED: Already has two rooms.")
                continue

            # Unexpected inventory requires manual inspection.
            if room_count != 1:

                raise ValueError(
                    f"{property_record.name} has {room_count} rooms. "
                    "Expected one or two. No changes have been made."
                )

            source_room = existing_rooms[0]

            # Do not create bookable inventory from an inactive room.
            if not source_room.is_active:

                raise ValueError(
                    f"The existing room for {property_record.name} "
                    "is inactive. Please inspect it before proceeding."
                )

            # Generate a unique name within this property.
            existing_names = {
                room.room_name for room in existing_rooms
            }

            new_room_name = "Additional Demo Unit"

            suffix = 2

            while new_room_name in existing_names:

                new_room_name = f"Additional Demo Unit {suffix}"

                suffix += 1

            additions.append({

                "property_id": property_record.id,

                "property_name": property_record.name,

                "room_name": new_room_name,

                "room_type": source_room.room_type,

                "max_guests": source_room.max_guests,

                "nightly_rate": source_room.nightly_rate,

                "cleaning_fee": source_room.cleaning_fee,

                "platform_fee": source_room.platform_fee,

                "is_active": source_room.is_active

            })

        return additions

    finally:
        db.close()


def add_demo_rooms():

    if not DATABASE_PATH.exists():

        raise FileNotFoundError(
            f"Database not found: {DATABASE_PATH}"
        )

    additions = prepare_room_additions()

    if not additions:

        print("\nAll public properties already have two rooms.")
        print("No database changes were necessary.")
        return

    print("\nROOMS TO BE ADDED:", len(additions))

    # Create a complete SQLite backup before modifying the database.
    backup_path = create_database_backup()

    print("\nDatabase backup created:")
    print(backup_path)

    db = SessionLocal()

    try:

        for item in additions:

            new_room = Room(

                property_id=item["property_id"],

                room_name=item["room_name"],

                room_type=item["room_type"],

                max_guests=item["max_guests"],

                nightly_rate=item["nightly_rate"],

                cleaning_fee=item["cleaning_fee"],

                platform_fee=item["platform_fee"],

                is_active=item["is_active"]

            )

            db.add(new_room)

        # Check all database constraints before committing.
        db.flush()

        db.commit()

        print("\nSUCCESS! DEMO ROOMS ADDED\n")

        for item in additions:

            print(
                f"{item['property_name']} "
                f"-> {item['room_name']} "
                f"-> ₹{item['nightly_rate']} per night"
            )

        print("\nTotal additional rooms:", len(additions))

    except Exception:

        db.rollback()

        print("\nERROR: Changes rolled back.")

        raise

    finally:

        db.close()


if __name__ == "__main__":

    add_demo_rooms()
