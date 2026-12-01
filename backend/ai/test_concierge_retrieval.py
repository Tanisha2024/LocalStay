
from .concierge_knowledge import retrieve_concierge_context


# Questions guests might ask LocalStay Concierge.

TEST_QUESTIONS = [
    "Does Casa Sol have a private pool?",
    "What amenities are available at Casa Sol?",
    "What is the cancellation policy at Casa Sol?"
]


def main():

    for question in TEST_QUESTIONS:

        print("\n" + "=" * 65)

        print("QUESTION:", question)

        print("=" * 65)

        results = retrieve_concierge_context(
            query=question,
            top_k=3
        )

        if not results:

            print("No relevant documents found.")

            continue

        for index, result in enumerate(results, start=1):

            metadata = result["metadata"]

            print(f"\nRESULT {index}")

            print("Document type:", metadata["doc_type"])

            print("Property:", metadata["property_name"])

            print("Cosine distance:", round(result["distance"], 4))

            print("\nRetrieved information:")

            print(result["document"][:700])

            print("\n" + "-" * 65)


if __name__ == "__main__":

    main()
