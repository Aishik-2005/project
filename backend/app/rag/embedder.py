"""Embedding generator with local SentenceTransformers (primary) and optional Gemini Embeddings."""
import logging
import threading
from typing import List, Optional
import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingServiceError(RuntimeError):
    """Raised when no embedding backend is available or model loading fails."""


class EmbeddingEngine:
    """Lazy-loaded, thread-safe embedding generator with L2 normalization.

    Priority:
    1. Local SentenceTransformers (`all-MiniLM-L6-v2`) when installed.
    2. Gemini Embeddings API (`text-embedding-004`) when `GEMINI_API_KEY` is configured
       and `sentence-transformers`/`torch` are omitted in lean deployments.
    """

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.RAG_EMBEDDING_MODEL
        self._model = None
        self._backend: Optional[str] = None
        self._lock = threading.Lock()

    def _init_backend(self) -> None:
        if self._backend is not None:
            return
        with self._lock:
            if self._backend is not None:
                return
            try:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading local RAG embedding model: %s", self.model_name)
                self._model = SentenceTransformer(self.model_name)
                self._backend = "sentence_transformers"
                return
            except ImportError:
                api_key = (settings.GEMINI_API_KEY or "").strip()
                if api_key and not api_key.startswith("replace_with"):
                    self._backend = "gemini"
                    logger.info("Using Gemini Embeddings API backend (sentence-transformers not installed).")
                    return
                raise EmbeddingServiceError(
                    "Neither 'sentence-transformers' nor 'GEMINI_API_KEY' is available for semantic embeddings. "
                    "Install requirements-rag-local.txt or configure GEMINI_API_KEY."
                )
            except Exception as exc:
                raise EmbeddingServiceError(
                    f"Failed to load embedding model '{self.model_name}': {exc}"
                ) from exc

    @property
    def is_loaded(self) -> bool:
        return self._backend is not None

    @property
    def active_backend(self) -> str:
        return self._backend or "uninitialized"

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate L2-normalized float32 embeddings for a batch of texts."""
        if not texts:
            return np.empty((0, 384), dtype=np.float32)

        self._init_backend()
        if self._backend == "sentence_transformers":
            vectors = self._model.encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
            return np.asarray(vectors, dtype=np.float32)

        # Gemini Embeddings API fallback when PyTorch/SentenceTransformers is omitted
        try:
            from google import genai

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            resp = client.models.embed_content(model="text-embedding-004", contents=texts)
            arr = np.asarray([e.values for e in resp.embeddings], dtype=np.float32)
            norms = np.linalg.norm(arr, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            return arr / norms
        except Exception as exc:
            raise EmbeddingServiceError(f"Gemini embedding request failed: {exc}") from exc

    def embed_query(self, query: str) -> np.ndarray:
        """Generate a normalized 1D float32 embedding for a single query string."""
        cleaned = (query or "").strip()
        if not cleaned:
            raise ValueError("Query text cannot be empty.")
        return self.embed_texts([cleaned])[0]


embedding_engine = EmbeddingEngine()
