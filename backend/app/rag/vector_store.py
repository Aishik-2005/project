"""Persistent FAISS vector store with metadata mapping and incremental rebuild support."""
from dataclasses import dataclass
import json
import logging
import os
import threading
from typing import Any, Dict, List, Optional
import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class VectorSearchHit:
    """Single semantic search hit from the FAISS index."""

    chunk_id: str
    document_id: str
    score: float
    content: str
    metadata: Dict[str, Any]


class _NumpyFlatIPIndex:
    """Pure-NumPy inner-product index matching faiss.IndexFlatIP for serverless environments."""

    def __init__(self, dim: int):
        self.d = dim
        self._matrix = np.empty((0, dim), dtype=np.float32)

    @property
    def ntotal(self) -> int:
        return int(self._matrix.shape[0])

    def add(self, vectors: np.ndarray) -> None:
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        self._matrix = arr if self._matrix.shape[0] == 0 else np.vstack([self._matrix, arr])

    def search(self, query: np.ndarray, top_k: int):
        if self._matrix.shape[0] == 0 or top_k <= 0:
            return np.empty((1, 0), dtype=np.float32), np.empty((1, 0), dtype=np.int64)
        q = np.asarray(query, dtype=np.float32).reshape(1, -1)
        scores = (self._matrix @ q.T).ravel()
        k = min(top_k, scores.shape[0])
        top_idx = np.argsort(-scores)[:k]
        return scores[top_idx].reshape(1, -1).astype(np.float32), top_idx.reshape(1, -1).astype(np.int64)


class FaissVectorStore:
    """Persistent local FAISS IndexFlatIP store (with pure-NumPy fallback) paired with metadata map."""

    def __init__(self, storage_dir: Optional[str] = None, dimension: int = 384):
        default_dir = (
            os.path.join("/tmp", "rag_store")
            if os.getenv("VERCEL") and not os.path.isabs(settings.RAG_STORAGE_DIR)
            else settings.RAG_STORAGE_DIR
        )
        self.storage_dir = storage_dir or default_dir
        self.dimension = dimension
        self.index_path = os.path.join(self.storage_dir, "knowledge.faiss")
        self.npy_path = os.path.join(self.storage_dir, "knowledge_vectors.npy")
        self.meta_path = os.path.join(self.storage_dir, "knowledge_meta.json")
        self._lock = threading.Lock()
        self._index = None
        self._records: List[Dict[str, Any]] = []
        self._load()

    def _ensure_faiss(self):
        try:
            import faiss  # Lazy import; optional when running in slim serverless environments
            return faiss
        except ImportError:
            return None

    def _create_empty_index(self, dim: int):
        faiss = self._ensure_faiss()
        self.dimension = dim
        if faiss is not None:
            return faiss.IndexFlatIP(dim)
        return _NumpyFlatIPIndex(dim)

    def _load(self) -> None:
        os.makedirs(self.storage_dir, exist_ok=True)
        faiss = self._ensure_faiss()
        if faiss is not None and os.path.exists(self.index_path) and os.path.exists(self.meta_path):
            try:
                self._index = faiss.read_index(self.index_path)
                self.dimension = self._index.d
                with open(self.meta_path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, list) and len(data) == self._index.ntotal:
                    self._records = data
                    return
                logger.warning("FAISS index/metadata length mismatch; resetting empty store.")
            except Exception as exc:
                logger.warning("Failed to load FAISS index (%s); starting empty.", exc)
        elif os.path.exists(self.npy_path) and os.path.exists(self.meta_path):
            try:
                mat = np.load(self.npy_path)
                with open(self.meta_path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, list) and mat.ndim == 2 and mat.shape[0] == len(data):
                    idx = _NumpyFlatIPIndex(int(mat.shape[1]))
                    idx.add(mat)
                    self._index = idx
                    self.dimension = idx.d
                    self._records = data
                    return
            except Exception as exc:
                logger.warning("Failed to load NumPy vector index (%s); starting empty.", exc)
        self._index = None
        self._records = []

    def _persist(self) -> None:
        os.makedirs(self.storage_dir, exist_ok=True)
        faiss = self._ensure_faiss()
        if self._index is None:
            self._index = self._create_empty_index(self.dimension)
        if faiss is not None and not isinstance(self._index, _NumpyFlatIPIndex):
            faiss.write_index(self._index, self.index_path)
        elif isinstance(self._index, _NumpyFlatIPIndex):
            np.save(self.npy_path, self._index._matrix)
        with open(self.meta_path, "w", encoding="utf-8") as fh:
            json.dump(self._records, fh, ensure_ascii=False, indent=2)

    @property
    def total_vectors(self) -> int:
        return len(self._records)

    def add_chunks(self, embeddings: np.ndarray, records: List[Dict[str, Any]]) -> List[int]:
        """Incrementally add L2-normalized vectors and metadata records; returns assigned FAISS IDs."""
        if len(records) == 0:
            return []
        if embeddings.shape[0] != len(records):
            raise ValueError("Embeddings row count must match metadata records length.")

        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)

        with self._lock:
            if self._index is None:
                self._index = self._create_empty_index(vectors.shape[1])
            start_id = len(self._records)
            self._index.add(vectors)
            assigned_ids = list(range(start_id, start_id + len(records)))
            for offset, rec in enumerate(records):
                self._records.append({**rec, "faiss_id": start_id + offset})
            self._persist()
            return assigned_ids

    def delete_document(self, document_id: str, reembed_fn=None) -> int:
        """Remove all chunks for document_id and rebuild the FAISS index cleanly."""
        with self._lock:
            kept = [r for r in self._records if r.get("document_id") != document_id]
            removed_count = len(self._records) - len(kept)
            if removed_count == 0:
                return 0

            self._records = []
            self._index = self._create_empty_index(self.dimension)
            if kept and reembed_fn is not None:
                texts = [r["content"] for r in kept]
                vectors = np.asarray(reembed_fn(texts), dtype=np.float32)
                self._index.add(vectors)
                for idx, rec in enumerate(kept):
                    self._records.append({**rec, "faiss_id": idx})
            elif kept:
                # Reconstruct vectors from existing index before resetting is not needed if caller passes reembed_fn,
                # so warn if no reembed_fn was provided.
                logger.warning("delete_document called without reembed_fn; remaining chunks dropped from index.")

            self._persist()
            return removed_count

    def rebuild(self, records: List[Dict[str, Any]], embeddings: np.ndarray) -> None:
        """Replace the entire FAISS index from a clean batch of records and embeddings."""
        with self._lock:
            dim = embeddings.shape[1] if len(records) > 0 else self.dimension
            self._index = self._create_empty_index(dim)
            self._records = []
            if len(records) > 0:
                vectors = np.asarray(embeddings, dtype=np.float32)
                self._index.add(vectors)
                for idx, rec in enumerate(records):
                    self._records.append({**rec, "faiss_id": idx})
            self._persist()

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        department: Optional[str] = None,
        document_type: Optional[str] = None,
        verified_only: bool = False,
    ) -> List[VectorSearchHit]:
        """Semantic similarity search with optional metadata filtering."""
        with self._lock:
            if self._index is None or len(self._records) == 0:
                return []

            vec = np.asarray(query_vector, dtype=np.float32).reshape(1, -1)
            # Over-fetch when filtering so top_k filtered hits can still be satisfied
            has_filter = bool(department or document_type or verified_only)
            fetch_k = min(len(self._records), max(top_k * 4, 20) if has_filter else top_k)
            scores, indices = self._index.search(vec, fetch_k)

            hits: List[VectorSearchHit] = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self._records):
                    continue
                rec = self._records[idx]
                meta = rec.get("metadata", {})
                if department and (meta.get("department") or "").lower() != department.lower():
                    continue
                if document_type and (meta.get("document_type") or "").lower() != document_type.lower():
                    continue
                if verified_only and (meta.get("verification_status") or "").lower() != "verified":
                    continue

                hits.append(
                    VectorSearchHit(
                        chunk_id=rec["chunk_id"],
                        document_id=rec["document_id"],
                        score=float(score),
                        content=rec["content"],
                        metadata=meta,
                    )
                )
                if len(hits) >= top_k:
                    break
            return hits


vector_store = FaissVectorStore()
