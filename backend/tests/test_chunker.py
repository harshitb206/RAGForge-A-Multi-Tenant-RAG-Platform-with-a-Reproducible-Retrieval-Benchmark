import pytest
from app.services.chunker import TextChunker
from app.services.document_parser import ParsedDocument, PageContent
from app.models.document import FileType


def test_chunk_short_document():
    doc = ParsedDocument(
        file_type=FileType.TXT,
        page_count=2,
        character_count=100,
        pages=[
            PageContent(page_number=1, text="Short text on page 1 with enough length."),
            PageContent(page_number=2, text="Short text on page 2 with enough length."),
        ],
        raw_text="Short text on page 1 with enough length.\n\nShort text on page 2 with enough length.",
    )
    chunker = TextChunker(chunk_size=800, chunk_overlap=120)
    chunks = chunker.chunk_document(doc)

    assert len(chunks) == 2
    assert chunks[0].chunk_index == 0
    assert chunks[0].page_number == 1
    assert "Short text on page 1" in chunks[0].content

    assert chunks[1].chunk_index == 1
    assert chunks[1].page_number == 2
    assert "Short text on page 2" in chunks[1].content


def test_chunk_long_document_splitting_and_overlap():
    long_text = "Detailed paragraph content line for testing chunk splitting. " * 30
    doc = ParsedDocument(
        file_type=FileType.TXT,
        page_count=1,
        character_count=len(long_text),
        pages=[PageContent(page_number=1, text=long_text)],
        raw_text=long_text,
    )

    chunker = TextChunker(chunk_size=400, chunk_overlap=80)
    chunks = chunker.chunk_document(doc)

    assert len(chunks) > 1
    for i, chunk in enumerate(chunks):
        assert chunk.chunk_index == i
        assert chunk.page_number == 1
        assert len(chunk.content) > 0
        assert chunk.character_count == len(chunk.content)


def test_chunk_empty_document():
    empty_doc = ParsedDocument(
        file_type=FileType.TXT,
        page_count=0,
        character_count=0,
        pages=[],
        raw_text="",
    )
    chunker = TextChunker()
    chunks = chunker.chunk_document(empty_doc)
    assert len(chunks) == 0

    blank_doc = ParsedDocument(
        file_type=FileType.TXT,
        page_count=1,
        character_count=0,
        pages=[PageContent(page_number=1, text="   \n  \n")],
        raw_text="",
    )
    chunks_blank = chunker.chunk_document(blank_doc)
    assert len(chunks_blank) == 0
