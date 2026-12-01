
from sqlalchemy import select

from .database import SessionLocal
from .models import User
from .security import hash_password


# Local development/testing only.
TEST_PASSWORD = "LocalStayHosts!2026"

DEMO_HOST_EMAILS = [
    "demo-host-01@localstay.example",
    "demo-host-02@localstay.example",
    "demo-host-03@localstay.example",
    "demo-host-04@localstay.example",
    "demo-host-05@localstay.example",
    "demo-host-06@localstay.example",
    "demo.host@example.com",
]


def setup_demo_host_passwords():

    db = SessionLocal()

    try:
        hosts = db.execute(
            select(User).where(
                User.role == "owner",
                User.email.in_(DEMO_HOST_EMAILS)
            )
        ).scalars().all()

        # Safety check: don't update a partial set of accounts.
        if len(hosts) != len(DEMO_HOST_EMAILS):

            found_emails = {host.email for host in hosts}

            missing_emails = [
                email for email in DEMO_HOST_EMAILS
                if email not in found_emails
            ]

            print("Setup stopped. Some demo accounts are missing:")
            for email in missing_emails:
                print(email)

            return

        # Give all seven demo Host accounts one shared test password.
        for host in hosts:
            host.hashed_password = hash_password(TEST_PASSWORD)

        db.commit()

        print("\nSUCCESS: Demo Host passwords configured!\n")

        for host in sorted(hosts, key=lambda item: item.id):
            print(f"Host ID: {host.id}")
            print(f"Name: {host.full_name}")
            print(f"Email: {host.email}")
            print("-" * 35)

        print("\nShared test password:", TEST_PASSWORD)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    setup_demo_host_passwords()
