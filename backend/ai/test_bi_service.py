from backend.ai.bi_service import classify_bi_question


TEST_QUESTIONS = [
    "How many bookings are in each status?",
    "What is the total value of confirmed bookings?",
    "How many properties are approved and pending?",
    "Which cities have the most confirmed bookings?",
    "Which hosts manage the most properties?",
    "How many property evidence submissions are pending?",
    "What is the weather forecast for tomorrow?",
]


def test_bi_classification():

    print("\n========== BI CLASSIFICATION TEST ==========\n")

    for question in TEST_QUESTIONS:

        print("\nQUESTION:", question)

        try:

            result = classify_bi_question(question)

            print("CLASSIFIED METRIC:", result.metric)
            print("REASON:", result.reason)
            print("STATUS: PASSED")

        except Exception as error:

            print("STATUS: FAILED")
            print("ERROR:", str(error))

    print("\n========== TEST COMPLETED ==========\n")


if __name__ == "__main__":

    test_bi_classification()