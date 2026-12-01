
from sqlalchemy import select

from .database import SessionLocal
from .models import User
from .security import hash_password


def create_test_user():

    db = SessionLocal()

    try:

        email = "admin.test.guest@localstay.example"

        existing = db.scalar(
            select(User).where(User.email == email)
        )

        if existing:
            print("Test account already exists.")
            print("User ID:", existing.id)
            print("Active:", existing.is_active)
            return

        test_user = User(
            full_name="Admin Test Guest",
            email=email,
            hashed_password=hash_password("LocalStayTest123!"),
            role="guest",
            is_active=True
        )

        db.add(test_user)
        db.commit()
        db.refresh(test_user)

        print("Test account created!")
        print("User ID:", test_user.id)
        print("Email:", test_user.email)
        print("Role:", test_user.role)
        print("Active:", test_user.is_active)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_test_user()
