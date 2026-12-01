from .concierge_service import answer_concierge_question


TEST_QUESTIONS = [
    "Does Casa Sol have a private pool?",
    "What amenities are available at Casa Sol?",
    "What is the cancellation policy at Casa Sol?"
]


def main():

    for question in TEST_QUESTIONS:

        print("\n" + "=" * 65)
        print("GUEST QUESTION:", question)
        print("=" * 65)

        result = answer_concierge_question(question)

        print("\nCONCIERGE ANSWER:")
        print(result["answer"])

        print("\nSOURCES:")

        for source in result["sources"]:
            print(source)

        print("\n" + "=" * 65)


if __name__ == "__main__":
    main()