"""ChromaDB vector store with strict per-user metadata isolation."""

from pathlib import Path
import chromadb

from app.config.settings import get_settings
from app.rag.embedding_service import EmbeddingService, get_embedding_service


class VectorStoreService:
    """Manages document chunk embeddings in ChromaDB with strict user_id isolation."""

    COLLECTION_NAME = "finpilot_user_documents"

    def __init__(
        self,
        persist_dir: str | None = None,
        embedding_service: EmbeddingService | None = None,
    ):
        settings = get_settings()
        target_dir = Path(persist_dir or settings.CHROMA_PERSIST_DIR)
        target_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(target_dir))
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        self.embedding_service = embedding_service or get_embedding_service()

    def add_chunks(self, chunks: list[dict]) -> int:
        if not chunks:
            return 0
        ids = [c["id"] for c in chunks]
        documents = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        embeddings = self.embedding_service.embed_texts(documents)
        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        return len(chunks)

    def query_user_documents(
        self, user_id: int, query: str, top_k: int = 4
    ) -> list[dict]:
        """Retrieve relevant chunks strictly belonging to user_id."""
        if not query.strip():
            return []
        query_embedding = self.embedding_service.embed_query(query)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"user_id": str(user_id)},
            include=["documents", "metadatas", "distances"],
        )

        docs = (results.get("documents") or [[]])[0]
        metas = (results.get("metadatas") or [[]])[0]
        dists = (results.get("distances") or [[]])[0]

        matches: list[dict] = []
        for text, meta, dist in zip(docs, metas, dists):
            # Defense-in-depth user isolation check
            if str(meta.get("user_id")) != str(user_id):
                continue
            matches.append(
                {
                    "text": text,
                    "document_id": meta.get("document_id"),
                    "document_name": meta.get("document_name", "Document"),
                    "page": meta.get("page"),
                    "score": round(max(0.0, 1.0 - float(dist)), 4),
                }
            )
        return matches

    def delete_document_chunks(self, user_id: int, document_id: int) -> None:
        """Delete all vector chunks belonging to a specific user's document."""
        self.collection.delete(
            where={
                "$and": [
                    {"user_id": str(user_id)},
                    {"document_id": str(document_id)},
                ]
            }
        )
