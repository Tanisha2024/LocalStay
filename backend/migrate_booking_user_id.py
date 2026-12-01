
from sqlalchemy import text

from .database import SessionLocal


def migrate_booking_user_id():

    db = SessionLocal()

    try:

        # Inspect the existing bookings table.
        columns = db.execute(
            text("PRAGMA table_info(bookings)")
        ).all()

        column_names = [column[1] for column in columns]

        # Add user_id only if it does not already exist.
        if "user_id" not in column_names:

            db.execute(
                text("""
                    ALTER TABLE bookings
                    ADD COLUMN user_id INTEGER
                    REFERENCES users(id) ON DELETE SET NULL
                """)
            )

            print("Added user_id column to bookings.")

        else:

            print("user_id column already exists.")

        # Create an index for efficient guest booking lookup.
        db.execute(
            text("""
                CREATE INDEX IF NOT EXISTS ix_bookings_user_id
                ON bookings(user_id)
            """)
        )

        db.commit()

        print("Guest booking migration completed successfully.")

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":
    migrate_booking_user_id()
