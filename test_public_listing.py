
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

BASE = "http://127.0.0.1:8000/api"
SLUG = "admin-review-demo"

def get_api(label, path):
    print(f"\n{label}")

    request = Request(f"{BASE}{path}", method="GET")

    try:
        with urlopen(request) as response:
            data = json.loads(response.read())

            print("HTTP status:", response.status)
            return response.status, data

    except HTTPError as error:
        print("HTTP status:", error.code)
        print("Response:", error.read().decode())
        return error.code, None

    except URLError as error:
        print("Connection error:", error.reason)
        raise


# TEST A: Public property search.
status, properties = get_api(
    "TEST A — Public property search",
    "/properties"
)

if isinstance(properties, list):
    visible = any(
        item.get("id") == 21 or item.get("slug") == SLUG
        for item in properties
    )
    print("Test listing visible:", visible)


# TEST B: Direct property details.
get_api(
    "TEST B — Direct property access",
    f"/properties/{SLUG}"
)


# TEST C: Public room listing.
get_api(
    "TEST C — Public room access",
    f"/properties/{SLUG}/rooms"
)


# TEST D: Public availability.
params = urlencode({
    "check_in": "2026-12-10",
    "check_out": "2026-12-12",
    "guests": 1
})

get_api(
    "TEST D — Public availability",
    f"/properties/{SLUG}/availability?{params}"
)

print("\nPUBLIC LISTING TESTS COMPLETED")
