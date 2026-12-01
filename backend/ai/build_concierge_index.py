
from ..database import SessionLocal

from .concierge_knowledge import (
    sync_concierge_knowledge
)


def main():

    db = SessionLocal()

    try:

        print("\nBuilding LocalStay AI Concierge knowledge base...")

        result = sync_concierge_knowledge(db)

        print("\n========== INDEXING COMPLETE ==========")

        print("Approved properties:", result["properties"])

        print("Active rooms:", result["rooms"])

        print("New or updated documents:", result["new_or_updated"])

        print("Removed documents:", result["removed"])

        print("Total Chroma documents:", result["total_documents"])

        print("\nChroma database location:")

        print("data/chroma_concierge")

    except Exception as error:

        print("\nKnowledge indexing failed:")

        print(str(error))

        raise

    finally:

        db.close()


if __name__ == "__main__":

    main()
