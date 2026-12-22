# Phase 6 — Chat + Citations System Architecture

## Overview
Phase 6 introduces a research-grade **Conversational RAG System with Inline Citations** built on top of the Phase 5 baseline dense retrieval engine. It features workspace-scoped multi-turn conversations, persistent message history, grounded prompt construction, inline source badges, and an interactive source preview modal.

---

## 1. Architecture Flow Diagram

```mermaid
flowchart TD
    A[User / Client] -->|POST /api/v1/chat| B[Chat API]
    B -->|Authenticate & Validate Workspace| C[ChatService]
    C -->|Save USER Message| D[(PostgreSQL)]
    C -->|Fetch Last 10 Messages| D
    C -->|1. Dense Vector Search| E[DenseRetriever]
    E -->|Embed Query via SentenceTransformers| F[ChromaDB Collection]
    F -->|Return Top-K Chunks| E
    E -->|Format Context Block| G[ContextBuilder]
    G -->|2. Construct Multi-Turn Prompt| H[BaselineGenerator]
    H -->|3. LLM Completion| I[LLM Provider]
    I -->|Return Generated Answer| H
    H -->|4. Save ASSISTANT Message| D
    C -->|5. Store Citations Mapping| D
    C -->|Return ChatResponse| A
```

---

## 2. Database Schema (`conversations`, `messages`, `citations`)

### `conversations` Table
- `id` (UUID, Primary Key)
- `workspace_id` (UUID, Foreign Key → `workspaces.id`, CASCADE, Indexed)
- `user_id` (UUID, Foreign Key → `users.id`, CASCADE, Indexed)
- `title` (String 255, Default "New Conversation")
- `created_at` (Timestamp, Indexed)
- `updated_at` (Timestamp)

### `messages` Table
- `id` (UUID, Primary Key)
- `conversation_id` (UUID, Foreign Key → `conversations.id`, CASCADE, Indexed)
- `role` (String 20: `USER` | `ASSISTANT`)
- `content` (Text)
- `created_at` (Timestamp, Indexed)
- `retrieval_latency_ms` (Float, Nullable)
- `generation_latency_ms` (Float, Nullable)
- `total_latency_ms` (Float, Nullable)
- `llm_provider` (String 50, Nullable)
- `llm_model` (String 100, Nullable)

### `citations` Table
- `id` (UUID, Primary Key)
- `message_id` (UUID, Foreign Key → `messages.id`, CASCADE, Indexed)
- `document_id` (UUID, Foreign Key → `documents.id`, SET NULL, Indexed)
- `chunk_id` (UUID, Foreign Key → `document_chunks.id`, SET NULL, Indexed)
- `document_name` (String 255)
- `page_number` (Integer, Nullable)
- `chunk_index` (Integer, Nullable)
- `score` (Float, Nullable)
- `created_at` (Timestamp)

**Alembic Migration**: `004_chat_system.py`

---

## 3. REST API Specification

### Conversations API (`/api/v1/conversations`)
- `POST /api/v1/conversations` — Create conversation.
- `GET /api/v1/conversations?workspace_id={id}` — List conversations for active workspace.
- `GET /api/v1/conversations/{id}?workspace_id={id}` — Get conversation details with message history and citations.
- `PATCH /api/v1/conversations/{id}?workspace_id={id}` — Rename conversation.
- `DELETE /api/v1/conversations/{id}?workspace_id={id}` — Delete conversation.

### Chat API (`/api/v1/chat`)
- `POST /api/v1/chat` — Execute multi-turn RAG chat message.

**Sample Request**:
```json
{
  "workspace_id": "89b53114-1f2e-4cb8-a5b6-7c0879e95655",
  "conversation_id": "029a7384-5f12-4cbb-b210-98319f6a1d8a",
  "message": "What embedding model does RAGForge use?"
}
```

**Sample Response**:
```json
{
  "conversation_id": "029a7384-5f12-4cbb-b210-98319f6a1d8a",
  "user_message": {
    "id": "...",
    "conversation_id": "...",
    "role": "USER",
    "content": "What embedding model does RAGForge use?",
    "created_at": "2026-09-15T20:30:00Z",
    "citations": []
  },
  "assistant_message": {
    "id": "...",
    "conversation_id": "...",
    "role": "ASSISTANT",
    "content": "RAGForge uses the SentenceTransformers all-MiniLM-L6-v2 embedding model to generate 384-dimensional dense vectors.",
    "created_at": "2026-09-15T20:30:01Z",
    "retrieval_latency_ms": 12.4,
    "generation_latency_ms": 180.2,
    "total_latency_ms": 195.8,
    "llm_provider": "gemini",
    "llm_model": "gemini-3.6-flash",
    "citations": [
      {
        "id": "...",
        "message_id": "...",
        "document_id": "...",
        "chunk_id": "...",
        "document_name": "rag_overview.txt",
        "page_number": 1,
        "chunk_index": 0,
        "score": 0.8842,
        "created_at": "2026-09-15T20:30:01Z"
      }
    ]
  }
}
```

---

## 4. Multi-Turn Conversation & Prompting

- **History Window**: Automatically includes the last `CHAT_HISTORY_MAX_MESSAGES=10` messages to provide conversational continuity without overflowing context windows.
- **System Instructions**:
  ```text
  You are the RAGForge research assistant.
  Answer the user's question using the provided workspace document context.
  Conversation history may be used to understand the user's intent and references.
  Important rules:
  1. Prefer information from the retrieved workspace documents.
  2. Do not invent information.
  3. If the retrieved documents do not contain enough information, say that clearly.
  4. Do not claim a document says something unless the retrieved context supports it.
  5. Citations must correspond only to retrieved sources.
  6. Answer directly and clearly.
  ```

---

## 5. Workspace Isolation & Security

- **Server-Side Authorization**: Every API request checks `workspace_id` membership against the authenticated JWT user.
- **Cross-Workspace Protection**: Guessing or manipulating conversation UUIDs from another workspace returns `HTTP 404 Not Found`.

---

## 6. Verification & Manual Testing Guide

1. Start services:
   ```bash
   # Terminal 1: Database containers
   docker compose up -d

   # Terminal 2: Backend
   cd backend && .venv/bin/uvicorn app.main:app --reload

   # Terminal 3: Frontend
   cd frontend && npm run dev
   ```
2. Navigate to `http://localhost:3000`.
3. Select an active workspace and ensure a document is uploaded under `/documents`.
4. Navigate to `/chat`.
5. Click **+ New Conversation** and send a question.
6. Verify assistant response, latency metrics badge, provider tag, and inline citation cards.
7. Click a citation card to inspect metadata in the **Source Citation Details** modal.
8. Ask a follow-up question to test multi-turn history.
