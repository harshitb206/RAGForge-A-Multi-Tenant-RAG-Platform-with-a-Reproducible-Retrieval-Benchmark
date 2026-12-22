import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional
import fitz  # PyMuPDF
import docx
from app.core.logging import logger
from app.models.document import FileType


@dataclass
class PageContent:
    page_number: int
    text: str


@dataclass
class ParsedDocument:
    file_type: FileType
    page_count: int
    character_count: int
    pages: List[PageContent] = field(default_factory=list)
    raw_text: str = ""


class DocumentParser:
    """Service for extracting and normalizing text from PDF, DOCX, TXT, and Markdown files."""

    @staticmethod
    def normalize_text(text: str) -> str:
        """Cleans control sequences and normalizes excessive whitespace while preserving paragraph structure."""
        if not text:
            return ""
        # Remove null characters and non-printable control characters (except newline, carriage return, tab)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
        # Normalize Windows CRLF to standard LF
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        # Replace 3 or more consecutive newlines with double newline
        text = re.sub(r'\n{3,}', '\n\n', text)
        # Strip trailing/leading spaces on lines
        lines = [line.strip() for line in text.split('\n')]
        return '\n'.join(lines).strip()

    def parse_pdf(self, file_path: Path) -> ParsedDocument:
        """Extracts text page-by-page from PDF files using PyMuPDF (fitz)."""
        doc = fitz.open(file_path)
        pages: List[PageContent] = []
        full_text_list: List[str] = []

        try:
            page_count = len(doc)
            for idx in range(page_count):
                page = doc[idx]
                page_text = page.get_text("text") or ""
                cleaned_text = self.normalize_text(page_text)
                if cleaned_text:
                    pages.append(PageContent(page_number=idx + 1, text=cleaned_text))
                    full_text_list.append(cleaned_text)

            combined_text = "\n\n".join(full_text_list)
            return ParsedDocument(
                file_type=FileType.PDF,
                page_count=page_count,
                character_count=len(combined_text),
                pages=pages,
                raw_text=combined_text,
            )
        finally:
            doc.close()

    def parse_docx(self, file_path: Path) -> ParsedDocument:
        """Extracts text from Microsoft Word (.docx) files using python-docx."""
        doc = docx.Document(file_path)
        paragraphs: List[str] = []

        for p in doc.paragraphs:
            txt = p.text.strip()
            if txt:
                paragraphs.append(txt)

        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                if row_text:
                    paragraphs.append(row_text)

        combined = self.normalize_text("\n\n".join(paragraphs))
        page = PageContent(page_number=1, text=combined)

        return ParsedDocument(
            file_type=FileType.DOCX,
            page_count=1,
            character_count=len(combined),
            pages=[page] if combined else [],
            raw_text=combined,
        )

    def parse_txt(self, file_path: Path, file_type: FileType = FileType.TXT) -> ParsedDocument:
        """Extracts plain text or Markdown from file with UTF-8 / fallback encoding."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except Exception:
            with open(file_path, "r", encoding="latin-1", errors="replace") as f:
                content = f.read()

        cleaned = self.normalize_text(content)
        page = PageContent(page_number=1, text=cleaned)

        return ParsedDocument(
            file_type=file_type,
            page_count=1,
            character_count=len(cleaned),
            pages=[page] if cleaned else [],
            raw_text=cleaned,
        )

    def parse(self, file_path: Path, extension: str) -> ParsedDocument:
        """Main dispatcher for parsing files based on file extension."""
        ext = extension.lower().strip()
        if ext == ".pdf":
            return self.parse_pdf(file_path)
        elif ext == ".docx":
            return self.parse_docx(file_path)
        elif ext in [".txt", ".text"]:
            return self.parse_txt(file_path, FileType.TXT)
        elif ext in [".md", ".markdown"]:
            return self.parse_txt(file_path, FileType.MD)
        else:
            raise ValueError(f"Unsupported file extension: '{extension}'")
