"""Document chunking using LangChain RecursiveCharacterTextSplitter."""

from langchain_text_splitters import RecursiveCharacterTextSplitter


class DocumentTextSplitter:
    """Splits extracted PDF pages into overlapping chunks with provenance metadata."""

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 150):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def split_pages(
        self,
        pages: list[dict],
        user_id: int,
        document_id: int,
        document_name: str,
    ) -> list[dict]:
        chunks: list[dict] = []
        chunk_index = 0
        for page_info in pages:
            page_num = int(page_info["page"])
            raw_text = page_info["text"]
            for piece in self.splitter.split_text(raw_text):
                stripped = piece.strip()
                if not stripped:
                    continue
                chunks.append(
                    {
                        "id": f"user_{user_id}_doc_{document_id}_chunk_{chunk_index}",
                        "text": stripped,
                        "metadata": {
                            "user_id": str(user_id),
                            "document_id": str(document_id),
                            "document_name": document_name,
                            "page": page_num,
                            "chunk_index": chunk_index,
                        },
                    }
                )
                chunk_index += 1
        return chunks
