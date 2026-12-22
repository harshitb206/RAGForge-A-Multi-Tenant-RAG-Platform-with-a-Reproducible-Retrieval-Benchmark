import pytest
import tempfile
import fitz  # PyMuPDF
from pathlib import Path
from docx import Document as DocxDocument
from app.services.document_parser import DocumentParser
from app.models.document import FileType


def test_parse_txt():
    parser = DocumentParser()
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp:
        tmp.write(b"Line 1: Hello World\nLine 2: RAGForge Knowledge Base\n\nLine 3: End of text.")
        tmp_path = Path(tmp.name)

    try:
        doc = parser.parse(tmp_path, ".txt")
        assert doc.file_type == FileType.TXT
        assert doc.page_count == 1
        assert len(doc.pages) == 1
        assert doc.pages[0].page_number == 1
        assert "Line 1: Hello World" in doc.raw_text
        assert "Line 3: End of text." in doc.raw_text
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def test_parse_markdown():
    parser = DocumentParser()
    with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as tmp:
        tmp.write(b"# Document Title\n\n## Section 1\nThis is markdown text with **bold**.\n\n- Item 1\n- Item 2")
        tmp_path = Path(tmp.name)

    try:
        doc = parser.parse(tmp_path, ".md")
        assert doc.file_type == FileType.MD
        assert doc.page_count == 1
        assert "# Document Title" in doc.raw_text
        assert "Item 1" in doc.raw_text
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def test_parse_docx():
    parser = DocumentParser()
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
        docx_doc = DocxDocument()
        docx_doc.add_heading("RAGForge Test Document", level=1)
        docx_doc.add_paragraph("Paragraph 1: Testing DOCX extraction in Phase 4.")
        docx_doc.save(tmp.name)
        tmp_path = Path(tmp.name)

    try:
        doc = parser.parse(tmp_path, ".docx")
        assert doc.file_type == FileType.DOCX
        assert doc.page_count == 1
        assert "RAGForge Test Document" in doc.raw_text
        assert "Paragraph 1: Testing DOCX extraction" in doc.raw_text
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def test_parse_pdf():
    parser = DocumentParser()
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        pdf_doc = fitz.open()
        p1 = pdf_doc.new_page()
        p1.insert_text((50, 50), "Page 1 Content: RAGForge PDF Parsing Test.")
        p2 = pdf_doc.new_page()
        p2.insert_text((50, 50), "Page 2 Content: Second Page of PDF Document.")
        pdf_doc.save(tmp.name)
        pdf_doc.close()
        tmp_path = Path(tmp.name)

    try:
        doc = parser.parse(tmp_path, ".pdf")
        assert doc.file_type == FileType.PDF
        assert doc.page_count == 2
        assert len(doc.pages) == 2
        assert doc.pages[0].page_number == 1
        assert "Page 1 Content" in doc.pages[0].text
        assert doc.pages[1].page_number == 2
        assert "Page 2 Content" in doc.pages[1].text
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def test_unsupported_file_type():
    parser = DocumentParser()
    with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tmp:
        tmp.write(b"dummy binary")
        tmp_path = Path(tmp.name)

    try:
        with pytest.raises(ValueError, match="Unsupported file extension"):
            parser.parse(tmp_path, ".exe")
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
