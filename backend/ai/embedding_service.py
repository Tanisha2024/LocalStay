
"""
LocalStay - Semantic Embedding Service

Uses Sentence Transformers to understand semantic
similarity between guest preferences and properties.
"""

from functools import lru_cache

from sentence_transformers import SentenceTransformer


# ========================================
# 1. MODEL CONFIGURATION
# ========================================

EMBEDDING_MODEL_NAME = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DIMENSIONS = 384


# ========================================
# 2. LOAD MODEL ONCE
# ========================================

@lru_cache(maxsize=1)
def get_embedding_model():

    """
    Loads the embedding model only once.

    Subsequent requests reuse the loaded model.
    """

    return SentenceTransformer(
        EMBEDDING_MODEL_NAME,
        device="cpu"
    )


# ========================================
# 3. GENERATE TEXT EMBEDDINGS
# ========================================

def generate_embeddings(
    texts: list[str]
) -> list[list[float]]:

    """
    Converts a list of text documents into
    normalized numerical embedding vectors.
    """

    if not texts:
        return []

    cleaned_texts = [

        str(text).strip()[:3000]

        for text in texts

    ]

    if any(not text for text in cleaned_texts):

        raise ValueError(
            "Embedding text cannot be empty."
        )

    model = get_embedding_model()

    vectors = model.encode(

        cleaned_texts,

        normalize_embeddings=True,

        convert_to_numpy=True,

        show_progress_bar=False

    )

    return vectors.tolist()


# ========================================
# 4. CALCULATE SEMANTIC SIMILARITY
# ========================================

def calculate_semantic_similarity(
    query: str,
    documents: list[str]
) -> list[float]:

    """
    Calculates cosine similarity between a guest's
    preferences and multiple property descriptions.

    Because embeddings are normalized, their dot
    product gives cosine similarity.
    """

    if not documents:
        return []

    cleaned_query = query.strip()

    if not cleaned_query:
        raise ValueError(
            "Semantic search query cannot be empty."
        )

    # Embed the query and documents together.
    vectors = generate_embeddings(
        [cleaned_query] + documents
    )

    query_vector = vectors[0]

    document_vectors = vectors[1:]

    similarities = []

    for document_vector in document_vectors:

        similarity = sum(

            query_value * document_value

            for query_value, document_value
            in zip(query_vector, document_vector)

        )

        similarities.append(
            round(float(similarity), 4)
        )

    return similarities
