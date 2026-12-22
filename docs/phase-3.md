# RAGForge Documentation - Phase 3: Professional SaaS Dashboard & UI

> **Phase Status**: Completed  
> **Target Environment**: macOS (Apple Silicon / Intel)  
> **Quality Gate Status**: Backend Pytest Suite (19 PASSED); Next.js Production Build (PASSED)  

---

## Executive Summary

Phase 3 upgrades the RAGForge frontend from a basic prototype into a **professional, modern SaaS-style AI research and developer platform interface**. The UI features a dark technical aesthetic, an application shell (`AppShell`) with a collapsible sidebar and top bar, global workspace state persistence (`WorkspaceContext`), statistic card placeholders, visual RAG pipeline status, retrieval strategy spectrum visualization, quick actions, empty states, and modular placeholder pages.

**Crucially, no fake backend implementations were introduced.** All future RAG capabilities (documents, search, chat, analytics, evaluation) are clearly labeled with phase placeholders.

---

## UI Architecture & Structure

```
frontend/src/
├── app/
│   ├── (auth)/
│   │   ├── login/page.tsx        # Sign In Page
│   │   └── register/page.tsx     # Register Page
│   ├── dashboard/page.tsx        # Overview Dashboard
│   ├── documents/page.tsx        # Knowledge Base Placeholder (Phase 4)
│   ├── search/page.tsx           # Retrieval Engine Placeholder (Phase 7)
│   ├── chat/page.tsx             # Conversational RAG Placeholder (Phase 6)
│   ├── analytics/page.tsx        # System Metrics Placeholder (Phase 12+)
│   ├── evaluation/page.tsx       # Benchmark Lab Placeholder (Phase 11)
│   ├── settings/page.tsx         # Profile & Active Workspace Settings
│   ├── page.tsx                  # Landing Hero Page
│   ├── layout.tsx                # Root App Layout
│   └── globals.css               # Global CSS & Dark Theme Tokens
├── components/
│   ├── layout/
│   │   ├── AppShell.tsx          # Global Shell Wrapper with Auth Guard
│   │   ├── Sidebar.tsx           # Collapsible Navigation Sidebar
│   │   ├── TopBar.tsx            # Top Navigation Header
│   │   └── WorkspaceSelector.tsx # Global Active Workspace Selector Dropdown
│   └── ui/                       # Reusable Design System Library
│       ├── Avatar.tsx
│       ├── Badge.tsx
│       ├── Button.tsx
│       ├── Card.tsx
│       ├── EmptyState.tsx
│       ├── Input.tsx
│       ├── Modal.tsx
│       ├── PageHeader.tsx
│       ├── Skeleton.tsx
│       └── StatCard.tsx
├── context/
│   ├── AuthContext.tsx           # User Authentication State Provider
│   └── WorkspaceContext.tsx      # Active Workspace State Provider
├── services/
│   ├── auth.ts                   # Auth API Service Client
│   └── workspace.ts              # Workspace API Service Client
└── lib/
    └── api.ts                    # Centralized Fetch Client
```

---

## Route Architecture & Accessibility

| Route | Access | Purpose | State / API Integration |
|---|---|---|---|
| `/` | Public | Hero Landing Page | Platform Overview & CTAs |
| `/login` | Public | User Authentication | `POST /api/v1/auth/login` |
| `/register` | Public | User Registration | `POST /api/v1/auth/register` |
| `/dashboard` | Protected | Active Workspace Overview | `/api/v1/workspaces` CRUD |
| `/documents` | Protected | Knowledge Base UI | Phase 4 Placeholder |
| `/search` | Protected | Retrieval Engine UI | Phase 7 Placeholder |
| `/chat` | Protected | Conversational RAG UI | Phase 6 Placeholder |
| `/analytics` | Protected | Telemetry & Cost UI | Phase 12+ Placeholder |
| `/evaluation` | Protected | Research Benchmark UI | Phase 11 Placeholder |
| `/settings` | Protected | Profile & System Preferences | `GET /api/v1/auth/me` |

---

## Global Workspace State (`WorkspaceContext`)

- **State Provider**: `WorkspaceProvider` wraps the application in `layout.tsx`.
- **Active Workspace Tracking**: Persists the selected `workspace_id` in `localStorage` under key `ragforge_active_workspace_id`.
- **TopBar Selector**: `WorkspaceSelector` allows instant workspace switching from any page in the platform shell.
- **Backend Sync**: Integrates directly with Phase 2 backend REST APIs (`GET /api/v1/workspaces`, `POST /api/v1/workspaces`, `PATCH`, `DELETE`).

---

## Quality Gate & Test Execution

### 1. Backend Pytest Suite
Ran all 19 Pytest unit and integration tests covering authentication, database constraints, workspace isolation, and health endpoints:

```bash
backend/.venv/bin/python3 -m pytest backend/tests/ -v
```

```
======================== 19 passed in 3.89s =========================
```

### 2. Frontend Production Build
Compiled Next.js production build:

```bash
cd frontend && npm run build
```

```
✓ Compiled successfully
✓ Generating static pages (11/11)
```

All 11 routes compiled with zero errors or TypeScript warnings.

---

## Known Limitations

1. **Document Ingestion**: Document upload, PDF/DOCX text extraction, chunking, and ChromaDB indexing are placeholders (Phase 4).
2. **Search Engine**: BM25 keyword search, dense vector retrieval, and cross-encoder reranking are placeholders (Phase 7 & 8).
3. **Conversational RAG**: Streaming LLM response synthesis and citation drawer are placeholders (Phase 6).
4. **Evaluation & Analytics**: RAG Triad benchmark metrics and latency/cost telemetry are placeholders (Phase 11 & 12).
