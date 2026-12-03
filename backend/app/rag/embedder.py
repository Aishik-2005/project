"""Singleton embedding generator using Sentence Transformers."""
import logging
import threading
from typing import List, Optional
import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingServiceError(RuntimeError):
    """Raised when the local embedding model cannot be loaded or invoked."""


class EmbeddingEngine:
    """Lazy-loaded, thread-safe embedding generator with L2 normalization."""

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.RAG_EMBEDDING_MODEL
        self._model = None
        self._lock = threading.Lock()

    def _get_model(self):
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is None:
                try:
                    from sentence_transformers import SentenceTransformer

                    logger.info("Loading RAG embedding model: %s", self.model_name)
                    self._model = SentenceTransformer(self.model_name)
                except Exception as exc:
                    raise EmbeddingServiceError(
                        f"Failed to load embedding model '{self.model_name}': {exc}"
                    ) from exc
        return self._model

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate L2-normalized float32 embeddings for a batch of texts."""
        if not texts:
            return np.empty((0, 384), dtype=np.float32)
        model = self._get_model()
        vectors = model.encode(
            texts,
            batch_size=32,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return np.asarray(vectors, dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        """Generate a normalized 1D float32 embedding for a single query string."""
        cleaned = (query or "").strip()
        if not cleaned:
            raise ValueError("Query text cannot be empty.")
        return self.embed_texts([cleaned])[0]


embedding_engine = EmbeddingEngine()
