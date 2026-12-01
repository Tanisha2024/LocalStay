
import json
import sqlite3
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from getpass import getpass

BASE = "http://127.0.0.1:8000/api"
PROPERTY_ID = 21
DB_PATH = "data/localstay.db"


def database_snapshot():
    db = sqlite3.connect(DB_PATH)
    try:
        prop = db.execute("""
            SELECT slug, listing_status, is_active
            FROM properties
            WHERE id = ?
        """, (PROPERTY_ID,)).fetchone()

        room = db.execute("""
            SELECT id
            FROM rooms
            WHERE property_id = ?
            ORDER BY id
            LIMIT 1
        """, (PROPERTY_ID,)).fetchone()

        count = db.execute(
            "SELECT COUNT(*) FROM bookings"
        ).fetchone()[0]

        return prop, room, count
    finally:
        db.close()


before_property, room, before_count = database_snapshot()

if not before_property or not room:
    raise SystemExit("Test property or room not found.")

slug, listing_status, is_active = before_property
room_id = room[0]

if listing_status != "pending" or is_active != 0:
    raise SystemExit("STOPPED: Test property state has changed.")

print("Test property:", slug)
print("Room ID:", room_id)
print("Listing status:", listing_status)
print("Active:", is_active)
print("Bookings before:", before_count)

# Authenticate as Guest ID 10.
email = "admin.test.guest@localstay.example"
password = getpass("Guest password: ")

login_request = Request(
    f"{BASE}/auth/login",
    data=json.dumps({
        "email": email,
        "password": password
    }).encode(),
    headers={"Content-Type": "application/json"}
)

with urlopen(login_request) as response:
    token = json.loads(response.read())["access_token"]

print("\nGuest authentication successful.")

# Attempt to book the inactive test property.
booking_data = {
    "property_slug": slug,
    "room_id": room_id,
    "guest_name": "Admin Test Guest",
    "guest_email": email,
    "check_in": "2026-12-10",
    "check_out": "2026-12-12",
    "guest_count": 1
}

booking_request = Request(
    f"{BASE}/bookings",
    data=json.dumps(booking_data).encode(),
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    },
    method="POST"
)

try:
    with urlopen(booking_request) as response:
        print("\nUnexpected HTTP status:", response.status)
        print(response.read().decode())

except HTTPError as error:
    print("\nBOOKING API RESULT")
    print("HTTP status:", error.code)
    print("Response:", error.read().decode())

# Verify database integrity.
after_property, _, after_count = database_snapshot()

print("\nFINAL DATABASE CHECK")
print("Bookings before:", before_count)
print("Bookings after:", after_count)
print("Property unchanged:", before_property == after_property)
print("Booking count unchanged:", before_count == after_count)
