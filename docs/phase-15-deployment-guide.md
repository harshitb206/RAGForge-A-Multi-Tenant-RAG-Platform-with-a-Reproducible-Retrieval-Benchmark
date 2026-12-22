# RAGForge Phase 15 — Production Deployment Guide

## Overview

This guide provides step-by-step instructions for deploying RAGForge in a production environment using multi-stage Docker containers, PostgreSQL 16, Redis 7, and Docker Compose orchestration.

---

## 1. Prerequisites

- **Docker Engine**: v24.0+
- **Docker Compose**: v2.20+
- **Hardware Minimum Requirements**:
  - RAM: 8 GB (16 GB recommended for local vector model inference)
  - CPU: 4 Cores
  - Disk: 20 GB SSD

---

## 2. Environment Configuration

Copy the production environment template:

```bash
cp .env.example .env.production
```

Edit `.env.production` and configure required secrets and external endpoints:

```env
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=generate_a_secure_random_32_character_string

# PostgreSQL Settings
POSTGRES_USER=ragforge
POSTGRES_PASSWORD=your_secure_postgres_password
POSTGRES_DB=ragforge_db

# Connection Pool Settings
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800
DB_POOL_PRE_PING=true

# Redis & Rate Limiting
REDIS_URL=redis://redis:6379/0
RATE_LIMIT_ENABLED=true
RATE_LIMIT_STORAGE_TYPE=redis

# LLM & Embeddings Provider Settings
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_google_gemini_api_key
GEMINI_MODEL=gemini-1.5-flash

# Frontend API URL
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

---

## 3. Container Architecture & Docker Compose Setup

RAGForge production stack is orchestrated via `docker-compose.prod.yml`:

```mermaid
flowchart TD
    Client["Client Browser"] --> Frontend["Frontend Container (Next.js Standalone, Port 3000)"]
    Client --> Backend["Backend Container (FastAPI + Uvicorn, Port 8000)"]
    Frontend --> Backend
    Backend --> Postgres["PostgreSQL 16 (Port 5432, Volume: postgres_data)"]
    Backend --> Redis["Redis 7 (Port 6379, Volume: redis_data)"]
    Backend --> Chroma["ChromaDB Vector Store (Volume: chroma_data)"]
    Backend --> Storage["Document Storage (Volume: storage_data)"]
```

### Starting the Production Services

Run the deployment command:

```bash
docker-compose -f docker-compose.prod.yml --env-file .env.production up -d --build
```

---

## 4. Database Migrations & Database Initialization

Run Alembic database migrations against the containerized PostgreSQL database:

```bash
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

This applies all 12 Alembic migrations up to `012_phase15_optimization.py`.

---

## 5. Health Probes & Readiness Checks

RAGForge exposes two health monitoring endpoints for Kubernetes or load balancer readiness/liveness checks:

1. **Liveness Probe**: `GET /health`
   - Returns 200 OK if server process is running.
2. **Readiness Probe**: `GET /health/ready`
   - Actively tests PostgreSQL (`SELECT 1`) and Redis (`PING`) connections.
   - Returns `200 OK` when healthy, or `503 Service Unavailable` if database or rate-limiter is unhealthy.

Example readiness request:

```bash
curl -i http://localhost:8000/health/ready
```

Output:
```json
{
  "status": "ready",
  "database": "healthy",
  "redis": "healthy"
}
```

---

## 6. Security Hardening Checklist

- [x] **Non-Root Users**: Backend runs under `appuser` (uid 1000), Frontend runs under `nextjs` (uid 1001).
- [x] **OWASP Security Headers**: `SecurityHeadersMiddleware` sets `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy`.
- [x] **Redis Rate Limiting**: Distributed token-bucket rate limiter via Redis 7.
- [x] **Workspace Isolation & BOLA Defenses**: Scoped SQL queries and IDOR verification on all resources.
- [x] **JWT Storage**: HttpOnly, Secure, SameSite cookies for session management.

---

## 7. Process Boundary & Distributed Queue Note

> [!NOTE]
> EvaluationRunner background jobs are currently process-local async tasks. In multi-instance distributed deployments, a distributed worker architecture (e.g. Celery / Redis Queue) would be required to distribute benchmark tasks across worker pods.
