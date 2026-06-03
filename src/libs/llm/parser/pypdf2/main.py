"""PyPDF2 PDF parser implementation."""

import os
from pathlib import Path
from typing import Any

from src.libs.llm.parser.base import BaseParser
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class PDFParser(BaseParser):
    """PDF parser using PyPDF2 library."""

    def __init__(self, **kwargs):
        try:
            from PyPDF2 import PdfReader
        except ImportError as exc:
            raise ImportError(
                "PyPDF2 is required for the pypdf2 parser provider. "
                "Install it with: uv pip install PyPDF2"
            ) from exc
        logger.info("Initialized PyPDF2 PDF parser")

    def parse(self, pdf_path: str, **kwargs) -> dict[str, Any]:
        from PyPDF2 import PdfReader

        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        if pdf_path.suffix.lower() != ".pdf":
            raise ValueError(f"File is not a PDF: {pdf_path}")

        logger.info("Parsing PDF: %s", pdf_path)
        reader = PdfReader(str(pdf_path))
        pages = self.parse_pages(str(pdf_path), **kwargs)
        full_text = "\n\n".join(page["text"] for page in pages)

        metadata = {
            "filename": pdf_path.name,
            "filepath": str(pdf_path.absolute()),
            "file_size": os.path.getsize(pdf_path),
            "num_pages": len(reader.pages),
        }
        if reader.metadata:
            if reader.metadata.title:
                metadata["title"] = reader.metadata.title
            if reader.metadata.author:
                metadata["author"] = reader.metadata.author

        return {"text": full_text, "metadata": metadata, "pages": pages}

    def parse_pages(self, pdf_path: str, **kwargs) -> list[dict[str, Any]]:
        from PyPDF2 import PdfReader

        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        reader = PdfReader(str(pdf_path))
        pages = []
        for page_idx, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            pages.append({
                "page_number": page_idx,
                "text": page_text,
                "metadata": {"page_number": page_idx, "filename": pdf_path.name},
            })
        return pages
