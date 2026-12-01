import json

from backend.database import SessionLocal
from backend.ai.bi_queries import run_bi_query


# ========================================
# 1. ANALYTICS OPERATIONS TO TEST
# ========================================

TEST_METRICS = [
    "booking_status_summary",
    "confirmed_booking_value",
    "property_listing_summary",
    "destination_booking_summary",
    "host_performance",
    "staytrust_summary",
]


# ========================================
# 2. TEST ALL ANALYTICS QUERIES
# ========================================

def test_bi_queries():

    print("\n========== LOCALSTAY BI QUERY TEST ==========\n")

    db = SessionLocal()

    try:

        for metric in TEST_METRICS:

            print(f"\nTESTING: {metric}")
            print("-" * 50)

            try:

                data, sources, limitations = run_bi_query(
                    db=db,
                    metric=metric
                )

                print("RESULT:")
                print(
                    json.dumps(
                        data,
                        indent=4,
                        default=str
                    )
                )

                print("\nSOURCE TABLES:")
                print(sources)

                print("\nLIMITATIONS:")
                print(limitations)

                print("\nSTATUS: PASSED")

            except Exception as error:

                print("\nSTATUS: FAILED")
                print("ERROR:", str(error))

    finally:

        db.close()

    print("\n========== BI QUERY TEST COMPLETED ==========\n")


# ========================================
# 3. RUN TESTS
# ========================================

if __name__ == "__main__":

    test_bi_queries()