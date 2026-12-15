import threading
from typing import Sequence

from app.config import EMBEDDING_MODEL

_model_lock = threading.Lock()
_model = None


def get_embedding_model():
    """Lazily load and cache the SentenceTransformer model."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                try:
                    from sentence_transformers import SentenceTransformer

                    _model = SentenceTransformer(EMBEDDING_MODEL)
                except Exception as exc:
                    raise RuntimeError(
                        f"Failed to load embedding model '{EMBEDDING_MODEL}'."
                    ) from exc
    return _model


def embed_texts(texts: Sequence[str]) -> list[list[float]]:
    """Generate normalized embeddings for a batch of texts."""
    if not texts:
        return []
    model = get_embedding_model()
    vectors = model.encode(list(texts), normalize_embeddings=True)
    return [vec.tolist() for vec in vectors]


def embed_query(query: str) -> list[float]:
    """Generate a normalized embedding for a single query string."""
    if not query or not query.strip():
        raise ValueError("Query must not be empty.")
    return embed_texts([query.strip()])[0]
