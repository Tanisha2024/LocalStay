
from datetime import datetime, timezone

from .database import SessionLocal
from .models import PropertyEvidence, Property, User


def correct_test_evidence():

    db = SessionLocal()

    try:

        # Only correct our designated synthetic test record.
        db.execute(__import__("sqlalchemy").text("BEGIN IMMEDIATE"))

        evidence = db.get(PropertyEvidence, 1)

        if evidence is None:
            raise ValueError("Evidence ID 1 not found.")

        property_record = db.get(
            Property,
            evidence.property_id
        )

        admin = db.get(User, 9)

        if (
            property_record is None
            or property_record.slug != "admin-review-demo"
            or evidence.evidence_type != "owner_identity"
            or admin is None
            or admin.role != "admin"
        ):
            raise ValueError(
                "Safety check failed. No records should be changed."
            )

        # Correct the inaccurate test verification.
        evidence.review_status = "rejected"

        evidence.review_note = (
            "Rejected during synthetic workflow testing: "
            "blank application form does not establish owner identity."
        )

        evidence.reviewed_by = admin.id

        evidence.reviewed_at = datetime.now(timezone.utc)

        # Synchronize the property.
        property_record.owner_identity_status = "rejected"

        property_record.listing_status = "rejected"

        property_record.is_active = False

        property_record.last_verified_at = None

        db.commit()

        print("Test evidence corrected successfully.")
        print("Evidence status:", evidence.review_status)
        print("Property status:", property_record.listing_status)
        print("Property active:", property_record.is_active)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    correct_test_evidence()
