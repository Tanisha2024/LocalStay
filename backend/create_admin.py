
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .database import SessionLocal
from .models import User
from .security import hash_password


def create_admin():

    db = SessionLocal()

    try:

        # 1. Collect administrator details.
        full_name = input("Enter admin name: ").strip()

        email = input("Enter admin email: ").strip().lower()

        password = getpass("Enter admin password: ")

        confirm_password = getpass("Confirm admin password: ")

        # 2. Validate the input.
        if len(full_name) < 2:
            print("Name must contain at least 2 characters.")
            return

        if len(password) < 8 or len(password) > 128:
            print("Password must contain between 8 and 128 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        # 3. Check whether this email already exists.
        existing_user = db.scalar(
            select(User).where(User.email == email)
        )

        if existing_user is not None:
            print("An account with this email already exists.")
            print("No account was changed.")
            return

        # 4. Hash the password.
        password_hash = hash_password(password)

        # 5. Create a dedicated administrator account.
        admin = User(
            full_name=full_name,
            email=email,
            hashed_password=password_hash,
            role="admin",
            is_active=True
        )

        # 6. Save the administrator.
        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdministrator created successfully!")
        print("Admin ID:", admin.id)
        print("Admin name:", admin.full_name)
        print("Admin email:", admin.email)
        print("Admin role:", admin.role)

    except IntegrityError:

        db.rollback()
        print("Could not create admin. This email may already exist.")

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


if __name__ == "__main__":
    create_admin()
