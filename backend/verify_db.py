from sqlalchemy import select, func

from .database import SessionLocal
from .models import User, Property, Amenity


def verify_database():
    with SessionLocal() as session:

        # Count records in each table
        owner_count = session.scalar(
            select(func.count()).select_from(User)
            .where(User.role == "owner")
        )

        property_count = session.scalar(
            select(func.count()).select_from(Property)
        )

        amenity_count = session.scalar(
            select(func.count()).select_from(Amenity)
        )

        print("\n========== DATABASE COUNTS ==========")
        print("Owners:", owner_count)
        print("Properties:", property_count)
        print("Amenities:", amenity_count)

        # Check one property and its relationships
        property_record = session.scalar(
            select(Property).where(Property.slug == "fernwood")
        )

        print("\n========== RELATIONSHIP CHECK ==========")

        if property_record:
            print("Property:", property_record.name)
            print("City:", property_record.city)
            print("Owner:", property_record.owner.full_name)

            print("Amenities:")
            for amenity in property_record.amenities:
                print("-", amenity.name)

            print(
                "Identity verification:",
                property_record.owner_identity_status
            )

            print(
                "Address verification:",
                property_record.address_status
            )
        else:
            print("Fernwood property not found!")


if __name__ == "__main__":
    verify_database()