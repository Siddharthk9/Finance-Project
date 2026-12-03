"""PDF text extraction using PyMuPDF (fitz)."""

from pathlib import Path
import fitz

from app.utils.exceptions import BadRequestError


class PDFDocumentLoader:
    """Extracts page-by-page text from validated PDF files."""

    @staticmethod
    def validate_pdf_bytes(content: bytes, max_size_mb: int = 10) -> None:
        if not content:
            raise BadRequestError("Uploaded file is empty.")
        if len(content) > max_size_mb * 1024 * 1024:
            raise BadRequestError(f"File exceeds maximum size limit of {max_size_mb} MB.")
        if not content.lstrip().startswith(b"%PDF-"):
            raise BadRequestError("Invalid PDF file. Only valid PDF documents are supported.")

    @staticmethod
    def extract_pages(file_path: str | Path) -> tuple[int, list[dict]]:
        """Extract text from each page of a PDF using PyMuPDF."""
        path = Path(file_path)
        if not path.exists():
            raise BadRequestError("Uploaded document file could not be found on disk.")

        pages: list[dict] = []
        with fitz.open(str(path)) as doc:
            page_count = len(doc)
            for idx, page in enumerate(doc, start=1):
                text = page.get_text("text") or ""
                cleaned = " ".join(text.split())
                if cleaned:
                    pages.append({"page": idx, "text": cleaned})

        return page_count, pages
