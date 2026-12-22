from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from app.core.config import settings
from app.services.document_parser import ParsedDocument


@dataclass
class ChunkData:
    chunk_index: int
    content: str
    character_count: int
    page_number: int
    metadata: Dict[str, Any] = field(default_factory=dict)


class TextChunker:
    """Structure-aware recursive text chunking service."""

    def __init__(self, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None):
        self.chunk_size = chunk_size or settings.DEFAULT_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.DEFAULT_CHUNK_OVERLAP
        self.separators = ["\n\n", "\n", ". ", "; ", ", ", " "]

    def _split_text_recursively(self, text: str, separators: List[str]) -> List[str]:
        """Recursively splits text using hierarchical separators."""
        if not text:
            return []

        if len(text) <= self.chunk_size:
            return [text]

        if not separators:
            # Fallback hard slice if no separators remain
            chunks = []
            for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
                chunks.append(text[i : i + self.chunk_size])
            return chunks

        sep = separators[0]
        splits = text.split(sep)
        final_chunks: List[str] = []
        current_chunk: List[str] = []
        current_length = 0

        for split in splits:
            item = split.strip()
            if not item:
                continue

            item_len = len(item) + len(sep)
            if current_length + item_len <= self.chunk_size:
                current_chunk.append(item)
                current_length += item_len
            else:
                if current_chunk:
                    joined = sep.join(current_chunk).strip()
                    if joined:
                        final_chunks.append(joined)

                if len(item) > self.chunk_size:
                    # Recursive call on next level separators
                    sub_splits = self._split_text_recursively(item, separators[1:])
                    final_chunks.extend(sub_splits)
                    current_chunk = []
                    current_length = 0
                else:
                    current_chunk = [item]
                    current_length = item_len

        if current_chunk:
            joined = sep.join(current_chunk).strip()
            if joined:
                final_chunks.append(joined)

        return final_chunks

    def _add_overlap(self, raw_chunks: List[str]) -> List[str]:
        """Adds overlapping text context between adjacent chunks."""
        if len(raw_chunks) <= 1 or self.chunk_overlap <= 0:
            return raw_chunks

        overlapped_chunks: List[str] = []
        for idx, chunk in enumerate(raw_chunks):
            if idx == 0:
                overlapped_chunks.append(chunk)
            else:
                prev_chunk = raw_chunks[idx - 1]
                overlap_text = prev_chunk[-self.chunk_overlap :] if len(prev_chunk) > self.chunk_overlap else prev_chunk
                combined = f"...{overlap_text}\n{chunk}"
                overlapped_chunks.append(combined)

        return overlapped_chunks

    def chunk_document(self, parsed_doc: ParsedDocument) -> List[ChunkData]:
        """Splits ParsedDocument pages into page-aware chunk list."""
        chunks: List[ChunkData] = []
        chunk_idx = 0

        for page in parsed_doc.pages:
            if not page.text.strip():
                continue

            raw_splits = self._split_text_recursively(page.text, self.separators)
            final_splits = self._add_overlap(raw_splits)

            for split in final_splits:
                cleaned_split = split.strip()
                if not cleaned_split or len(cleaned_split) < 10:  # Skip trivial snippets
                    continue

                chunk = ChunkData(
                    chunk_index=chunk_idx,
                    content=cleaned_split,
                    character_count=len(cleaned_split),
                    page_number=page.page_number,
                    metadata={
                        "chunk_index": chunk_idx,
                        "page_number": page.page_number,
                        "file_type": parsed_doc.file_type.value,
                    },
                )
                chunks.append(chunk)
                chunk_idx += 1

        return chunks
