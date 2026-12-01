
from pathlib import Path
from functools import lru_cache
from hashlib import sha256

import chromadb

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Property
from .embedding_service import get_embedding_model


# ================================================
# 1. PROJECT PATHS AND CONFIGURATION
# ================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"

CHROMA_DIR = DATA_DIR / "chroma_concierge"

COLLECTION_NAME = "localstay_knowledge"

CHROMA_DIR.mkdir(parents=True, exist_ok=True)


# ================================================
# 2. INITIALIZE CHROMA VECTOR DATABASE
# ================================================

@lru_cache(maxsize=1)
def get_concierge_collection():

    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine"
        }
    )

    return collection


# ================================================
# 3. FORMAT DATABASE VALUES
# ================================================

def format_price(value):

    if value is None:
        return "Not specified"

    return f"₹{float(value):,.2f}"


def format_time(value):

    if value is None:
        return "Not specified"

    return value.strftime("%I:%M %p")


def format_accessibility(value):

    if value == "yes":
        return "Yes"

    if value == "no":
        return "No"

    return "Unknown"


# ================================================
# 4. CREATE PROPERTY KNOWLEDGE DOCUMENT
# ================================================

def create_property_document(property_record):

    amenities = [
        amenity.name
        for amenity in property_record.amenities
    ]

    document = f"""
LOCALSTAY PROPERTY INFORMATION

Property name: {property_record.name}

Property slug: {property_record.slug}

Location:
Locality: {property_record.locality}
City: {property_record.city}
State: {property_record.state}

Property type: {property_record.property_type}

Description:
{property_record.description}

Property-level reference nightly price:
{format_price(property_record.price_per_night)}

Property-level cleaning fee:
{format_price(property_record.cleaning_fee)}

Property-level platform fee:
{format_price(property_record.platform_fee)}

Maximum property guest capacity:
{property_record.max_guests}

Bedrooms: {property_record.bedrooms}

Bathrooms: {property_record.bathrooms}

Amenities:
{", ".join(amenities) if amenities else "Not specified"}

Check-in time:
{format_time(property_record.check_in_time)}

Check-out time:
{format_time(property_record.check_out_time)}

Cancellation policy label:
{property_record.cancellation_policy}

Accessibility information:

Step-free entrance:
{format_accessibility(property_record.step_free_entrance)}

Lift available:
{format_accessibility(property_record.lift_available)}

Wheelchair accessible room:
{format_accessibility(property_record.wheelchair_accessible_room)}

Accessible bathroom:
{format_accessibility(property_record.accessible_bathroom)}

Accessible parking:
{format_accessibility(property_record.accessible_parking)}
"""

    return document.strip()


# ================================================
# 5. CREATE ROOM KNOWLEDGE DOCUMENT
# ================================================

def create_room_document(room, property_record):

    amenities = [
        amenity.name
        for amenity in property_record.amenities
    ]

    document = f"""
LOCALSTAY ROOM INFORMATION

Property: {property_record.name}

Property location:
{property_record.locality}, {property_record.city}, {property_record.state}

Property type:
{property_record.property_type}

Room name:
{room.room_name}

Room type:
{room.room_type}

Room guest capacity:
{room.max_guests}

Nightly room rate:
{format_price(room.nightly_rate)}

Room cleaning fee:
{format_price(room.cleaning_fee)}

Room platform fee:
{format_price(room.platform_fee)}

Property amenities:
{", ".join(amenities) if amenities else "Not specified"}

Parent property description:
{property_record.description}
"""

    return document.strip()


# ================================================
# 6. BUILD KNOWLEDGE DOCUMENTS FROM SQLITE
# ================================================

def build_knowledge_documents(db: Session):

    property_query = (
        select(Property)
        .options(
            selectinload(Property.amenities),
            selectinload(Property.rooms)
        )
        .where(
            Property.is_active.is_(True),
            Property.listing_status == "approved"
        )
        .order_by(Property.id)
    )

    properties = db.scalars(property_query).all()

    documents = []

    for property_record in properties:

        # Create one property-level document.

        property_document = create_property_document(
            property_record
        )

        documents.append({

            "id": f"property-{property_record.id}",

            "document": property_document,

            "metadata": {
                "doc_type": "property",
                "property_id": property_record.id,
                "property_slug": property_record.slug,
                "property_name": property_record.name
            }

        })


        # Create separate documents for active rooms.

        for room in property_record.rooms:

            if not room.is_active:
                continue

            room_document = create_room_document(
                room,
                property_record
            )

            documents.append({

                "id": f"room-{room.id}",

                "document": room_document,

                "metadata": {
                    "doc_type": "room",
                    "property_id": property_record.id,
                    "property_slug": property_record.slug,
                    "property_name": property_record.name,
                    "room_id": room.id
                }

            })

    return documents


# ================================================
# 7. SYNCHRONIZE SQLITE DATA WITH CHROMA
# ================================================

def sync_concierge_knowledge(db: Session):

    collection = get_concierge_collection()

    documents = build_knowledge_documents(db)

    current_ids = {
        item["id"]
        for item in documents
    }

    # Retrieve existing Chroma records.

    existing = collection.get(
        include=["metadatas"]
    )

    existing_ids = set(existing["ids"])

    existing_metadata = {
        record_id: metadata or {}
        for record_id, metadata in zip(
            existing["ids"],
            existing["metadatas"]
        )
    }


    # Identify documents that have changed.

    changed_documents = []

    for item in documents:

        content_hash = sha256(
            item["document"].encode("utf-8")
        ).hexdigest()

        old_hash = existing_metadata.get(
            item["id"], {}
        ).get("content_hash")

        if old_hash == content_hash:
            continue

        metadata = {
            **item["metadata"],
            "content_hash": content_hash
        }

        changed_documents.append({

            "id": item["id"],

            "document": item["document"],

            "metadata": metadata

        })


    # Generate embeddings only for new or changed documents.

    if changed_documents:

        texts = [
            item["document"]
            for item in changed_documents
        ]

        embedding_model = get_embedding_model()

        vectors = embedding_model.encode(
            texts,
            batch_size=32,
            show_progress_bar=False,
            normalize_embeddings=True
        ).tolist()


        collection.upsert(

            ids=[
                item["id"]
                for item in changed_documents
            ],

            documents=texts,

            embeddings=vectors,

            metadatas=[
                item["metadata"]
                for item in changed_documents
            ]

        )


    # Delete records for properties or rooms that are
    # no longer approved, active or present.

    stale_ids = list(existing_ids - current_ids)

    if stale_ids:

        collection.delete(
            ids=stale_ids
        )


    return {

        "properties": sum(
            1 for item in documents
            if item["metadata"]["doc_type"] == "property"
        ),

        "rooms": sum(
            1 for item in documents
            if item["metadata"]["doc_type"] == "room"
        ),

        "new_or_updated": len(changed_documents),

        "removed": len(stale_ids),

        "total_documents": collection.count()

    }


# ================================================
# 8. RETRIEVE RELEVANT KNOWLEDGE
# ================================================

def retrieve_concierge_context(
    query: str,
    top_k: int = 5
):

    if not query or not query.strip():
        return []

    collection = get_concierge_collection()

    total_documents = collection.count()

    if total_documents == 0:
        return []

    top_k = min(
        max(1, top_k),
        total_documents
    )

    embedding_model = get_embedding_model()

    query_embedding = embedding_model.encode(
        [query],
        normalize_embeddings=True
    )[0].tolist()

    results = collection.query(

        query_embeddings=[query_embedding],

        n_results=top_k,

        include=[
            "documents",
            "metadatas",
            "distances"
        ]

    )

    retrieved_documents = []

    for index in range(len(results["ids"][0])):

        retrieved_documents.append({

            "document": results["documents"][0][index],

            "metadata": results["metadatas"][0][index],

            "distance": results["distances"][0][index]

        })

    return retrieved_documents
