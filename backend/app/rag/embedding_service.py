"""Embedding service supporting SentenceTransformers with deterministic offline fallback."""

import hashlib
import math
import re
from functools import lru_cache


class EmbeddingService:
    """Generates 384-dimensional normalized embeddings for document chunks and queries."""

    DIMENSION = 384

    def __init__(self):
        self._st_model = None
        self._tried_st = False

    def _load_sentence_transformer(self):
        if self._tried_st:
            return self._st_model
        self._tried_st = True
        try:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
        except Exception:
            self._st_model = None
        return self._st_model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load_sentence_transformer()
        if model is not None:
            vectors = model.encode(texts, normalize_embeddings=True)
            return [vec.tolist() for vec in vectors]
        return [self._hash_embed(text) for text in texts]

    def embed_query(self, query: str) -> list[float]:
        return self.embed_texts([query])[0]

    def _hash_embed(self, text: str) -> list[float]:
        """Deterministic 384-d token + character n-gram hash embedding for offline environments."""
        vec = [0.0] * self.DIMENSION
        normalized = text.lower()
        tokens = re.findall(r"[a-z0-9]+", normalized)
        grams: list[str] = []
        grams.extend(tokens)
        for i in range(len(tokens) - 1):
            grams.append(f"{tokens[i]}_{tokens[i + 1]}")
        for token in tokens:
            if len(token) >= 4:
                for j in range(len(token) - 2):
                    grams.append(token[j : j + 3])

        for gram in grams:
            digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.DIMENSION
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec


@lru_cache
def get_embedding_service() -> EmbeddingService:
    """Return singleton EmbeddingService instance."""
    return EmbeddingService()
