# Phase 4 — Document Ingestion & Knowledge Base Architecture

## Overview
Phase 4 transforms RAGForge from an administrative dashboard into a functional **Knowledge Base / Document Ingestion System**. It provides the complete pipeline for uploading documents, extracting structure, recursively chunking text with page-level metadata retention, generating dense embeddings locally via SentenceTransformers, and indexing vectors into isolated ChromaDB collections.

---

## 1. Architecture Flow Diagram

```text
User (Authenticated)
  │
  ├── 1. Multipart POST /api/v1/documents (workspace_id + file)
  ▼
Workspace Membership Validation
  │
  ├── 2. Validate format (.pdf, .docx, .txt, .md) & file size (<= 25MB)
  ▼
Local Storage Service
  │
  ├── 3. Save file safely at data/uploads/<workspace_id>/<document_id>/<filename>
  ├── 4. Create Document record in PostgreSQL (Status: UPLOADED -> PROCESSING)
  ▼
Text Extraction Service (DocumentParser)
  │
  ├── PyMuPDF (PDF): Extract page text & preserve page_number metadata
  ├── python-docx (DOCX): Extract headings, paragraphs & table rows
  ├── UTF-8 (TXT & MD): Clean control characters & normalize whitespace
  ▼
Recursive Text Chunker (TextChunker)
  │
  ├── Split content recursively (separators: \n\n, \n, . , space)
  ├── Configurable windowing (default chunk_size=800, chunk_overlap=120)
  ├── Preserve page_number, chunk_index, character_count
  ▼
PostgreSQL Metadata Store & Local Vector Index
  │
  ├── 5. Insert DocumentChunk DB records in PostgreSQL
  ├── 6. LocalEmbeddingProvider (SentenceTransformers all-MiniLM-L6-v2)
  ├── 7. ChromaVectorStore upsert to isolated collection `ws_<workspace_id_hex>`
  ▼
Status Update
  └── Set status to COMPLETED (or FAILED with error_message)
```

---

## 2. Database Schema

### `documents` Table
- `id` (UUID, Primary Key)
- `workspace_id` (UUID, Foreign Key → `workspaces.id`, Indexed)
- `uploaded_by` (UUID, Foreign Key → `users.id`, Indexed)
- `filename` (String, Sanitized storage name)
- `original_filename` (String, User upload name)
- `file_type` (Enum: `PDF`, `DOCX`, `TXT`, `MD`)
- `mime_type` (String)
- `file_size` (Integer bytes)
- `storage_path` (String)
- `status` (Enum: `UPLOADED`, `PROCESSING`, `COMPLETED`, `FAILED`, Indexed)
- `error_message` (Text, Nullable)
- `page_count` (Integer)
- `character_count` (Integer)
- `chunk_count` (Integer)
- `created_at` / `updated_at` / `processed_at` (Timestamps)

### `document_chunks` Table
- `id` (UUID, Primary Key)
- `document_id` (UUID, Foreign Key → `documents.id` ON DELETE CASCADE, Indexed)
- `workspace_id` (UUID, Foreign Key → `workspaces.id`, Indexed)
- `chunk_index` (Integer)
- `content` (Text)
- `character_count` (Integer)
- `token_count` (Integer, Nullable)
- `page_number` (Integer)
- `metadata_json` (JSONB)
- `created_at` (Timestamp)

---

## 3. Storage & Workspace Isolation

1. **Filesystem Isolation**:
   - Path format: `data/uploads/<workspace_id>/<document_id>/<sanitized_filename>`
   - Sanitization strips null bytes, relative path traversal sequences (`../`), and special characters.

2. **ChromaDB Collection Isolation**:
   - Collection naming scheme: `ws_<workspace_id_hex>`
   - Document and chunk metadata explicitly include `workspace_id` and `document_id`.
   - Vector deletion removes vectors by document ID within the target workspace collection.

---

## 4. REST API Endpoints

- `POST /api/v1/documents` — Upload & ingest document.
- `GET /api/v1/documents?workspace_id={ws_id}` — List workspace documents.
- `GET /api/v1/documents/{document_id}?workspace_id={ws_id}` — Inspect document details & extracted chunk list.
- `DELETE /api/v1/documents/{document_id}?workspace_id={ws_id}` — Delete physical file, DB records, chunk records, and ChromaDB vector entries.
- `POST /api/v1/documents/{document_id}/reprocess?workspace_id={ws_id}` — Clear existing chunks and re-run ingestion pipeline.

---

## 5. Verification & Testing

- **Backend Pytest Test Suite**: 33 passing tests (100% pass rate).
- **Frontend Production Build**: Next.js 14 static optimization passed (13/13 pages compiled).
- **Database Migration**: Alembic migration `002_document_ingestion.py` applied.
