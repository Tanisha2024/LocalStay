
from .database import SessionLocal
from .models import PropertyEvidence


def migrate_property_evidence():

    db = SessionLocal()

    try:

        # Get the existing database engine.
        engine = db.get_bind()

        # Create only the new evidence table.
        PropertyEvidence.__table__.create(
            bind=engine,
            checkfirst=True
        )

        print("Property evidence table created successfully.")

    except Exception:

        print("Migration failed.")
        raise

    finally:

        db.close()


if __name__ == "__main__":
    migrate_property_evidence()
