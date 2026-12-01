
import json
import sqlite3
import getpass
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "http://127.0.0.1:8000/api"
PROPERTY_ID = 21
DB_PATH = "data/localstay.db"


def get_property_state():
    db = sqlite3.connect(DB_PATH)

    try:
        return db.execute("""
            SELECT
                listing_status,
                is_active,
                owner_identity_status,
                contact_status,
                address_status,
                photo_review_status
            FROM properties
            WHERE id = ?
        """, (PROPERTY_ID,)).fetchone()

    finally:
        db.close()


# 1. Check the property before testing.
before = get_property_state()

expected = (
    "pending",
    0,
    "rejected",
    "verified",
    "pending",
    "verified"
)

print("PROPERTY STATE BEFORE TEST:")
print(before)

if before != expected:
    raise SystemExit(
        "STOPPED: Property state differs from expected values."
    )


# 2. Authenticate as Admin.
email = input("Enter Admin email: ").strip()
password = getpass.getpass("Enter Admin password: ")

login_request = Request(
    f"{BASE}/auth/login",
    data=json.dumps({
        "email": email,
        "password": password
    }).encode(),
    headers={
        "Content-Type": "application/json"
    }
)

try:
    with urlopen(login_request) as response:
        token = json.loads(
            response.read()
        )["access_token"]

except HTTPError as error:
    raise SystemExit(
        f"Admin login failed: HTTP {error.code}"
    )


print("\nAdmin authentication successful.")


# 3. Attempt approval despite incomplete verification.
review_request = Request(
    f"{BASE}/admin/properties/{PROPERTY_ID}/review",
    data=json.dumps({
        "listing_status": "approved"
    }).encode(),
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    },
    method="PATCH"
)

try:
    with urlopen(review_request) as response:
        print("Unexpected HTTP status:", response.status)
        print(response.read().decode())

except HTTPError as error:
    print("\nAPPROVAL TEST RESULT")
    print("HTTP status:", error.code)
    print("Response:", error.read().decode())


# 4. Verify the database was not changed.
after = get_property_state()

print("\nPROPERTY STATE AFTER TEST:")
print(after)

print("\nDATABASE INTEGRITY")
print("State unchanged:", before == after)
