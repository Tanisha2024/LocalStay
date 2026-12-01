import json

from backend.database import SessionLocal
from backend.ai.bi_service import answer_bi_question


# ========================================
# 1. TEST QUESTIONS
# ========================================

TEST_QUESTIONS = [
    "How many bookings are in each status?",
    "What is the total value of confirmed bookings?",
    "Which cities have the most confirmed bookings?",
    "What will the weather be tomorrow?",
]


# ========================================
# 2. TEST COMPLETE BI PIPELINE
# ========================================

def test_bi_answers():

    print("\n========== LOCALSTAY BI ANSWER TEST ==========\n")

    db = SessionLocal()

    try:

        for question in TEST_QUESTIONS:

            print("\nQUESTION:", question)
            print("-" * 60)

            try:

                result = answer_bi_question(
                    db=db,
                    question=question,
                )

                print("METRIC:", result.metric)

                print("TITLE:", result.title)

                print("\nAI ANSWER:")
                print(result.answer)

                print("\nDATABASE RESULTS:")
                print(
                    json.dumps(
                        result.data,
                        indent=4,
                        ensure_ascii=False,
                    )
                )

                print("\nSOURCE TABLES:")
                print(result.source_tables)

                print("\nLIMITATIONS:")
                print(result.limitations)

                print("\nREAD ONLY:", result.read_only)

                print("\nSTATUS: PASSED")

            except Exception as error:

                print("\nSTATUS: FAILED")
                print("ERROR:", str(error))

    finally:

        db.close()

    print("\n========== TEST COMPLETED ==========\n")


# ========================================
# 3. RUN TEST
# ========================================

if __name__ == "__main__":

    test_bi_answers()