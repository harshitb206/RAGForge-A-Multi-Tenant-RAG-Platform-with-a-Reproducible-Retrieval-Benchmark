import asyncio
import os
import sys
import time
import numpy as np
from typing import Dict, List, Any
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

from httpx import AsyncClient, ASGITransport
from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember, WorkspaceRole
from app.core.security import hash_password, create_access_token
from app.core.config import settings

settings.RATE_LIMIT_ENABLED = False
settings.LLM_PROVIDER = "mock"

async def override_get_db():
    async with TestingSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db

async def setup_test_users():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as db:
        # User 1
        user1 = User(
            email="load_user1@example.com",
            name="Load User 1",
            password_hash=hash_password("Password123!"),
            is_active=True,
        )
        db.add(user1)
        await db.flush()

        ws1 = Workspace(name="Load Workspace 1", owner_id=user1.id)
        db.add(ws1)
        await db.flush()

        member1 = WorkspaceMember(workspace_id=ws1.id, user_id=user1.id, role=WorkspaceRole.OWNER)
        db.add(member1)

        # User 2
        user2 = User(
            email="load_user2@example.com",
            name="Load User 2",
            password_hash=hash_password("Password123!"),
            is_active=True,
        )
        db.add(user2)
        await db.flush()

        ws2 = Workspace(name="Load Workspace 2", owner_id=user2.id)
        db.add(ws2)
        await db.flush()

        member2 = WorkspaceMember(workspace_id=ws2.id, user_id=user2.id, role=WorkspaceRole.OWNER)
        db.add(member2)

        await db.commit()
        await db.refresh(user1)
        await db.refresh(ws1)
        await db.refresh(user2)
        await db.refresh(ws2)

        token1 = create_access_token(subject=str(user1.id))
        token2 = create_access_token(subject=str(user2.id))

        return (str(user1.id), str(ws1.id), token1), (str(user2.id), str(ws2.id), token2)


async def run_workload(
    client: AsyncClient,
    workload_name: str,
    target_fn,
    concurrency: int = 15,
    num_requests: int = 60,
) -> Dict[str, Any]:
    print(f"\n==================================================")
    print(f"WORKLOAD: {workload_name}")
    print(f"Concurrency: {concurrency} workers | Total Requests: {num_requests}")
    print(f"==================================================")

    queue = asyncio.Queue()
    for i in range(num_requests):
        queue.put_nowait(i)

    latencies: List[float] = []
    success_count = 0
    failure_count = 0
    status_429_count = 0

    lock = asyncio.Lock()

    start_total_time = time.time()

    async def worker():
        nonlocal success_count, failure_count, status_429_count
        while not queue.empty():
            try:
                item = queue.get_nowait()
            except asyncio.QueueEmpty:
                break

            t0 = time.time()
            try:
                status_code = await target_fn(client, item)
                elapsed_ms = (time.time() - t0) * 1000.0

                async with lock:
                    latencies.append(elapsed_ms)
                    if status_code in [200, 201, 204]:
                        success_count += 1
                    elif status_code == 429:
                        status_429_count += 1
                        failure_count += 1
                    else:
                        failure_count += 1
            except Exception as e:
                async with lock:
                    failure_count += 1

            queue.task_done()

    workers = [asyncio.create_task(worker()) for _ in range(concurrency)]
    await asyncio.gather(*workers)

    total_duration_sec = time.time() - start_total_time
    throughput = len(latencies) / total_duration_sec if total_duration_sec > 0 else 0

    if latencies:
        p50 = float(np.percentile(latencies, 50))
        p95 = float(np.percentile(latencies, 95))
        p99 = float(np.percentile(latencies, 99))
        min_lat = float(np.min(latencies))
        max_lat = float(np.max(latencies))
    else:
        p50 = p95 = p99 = min_lat = max_lat = 0.0

    metrics = {
        "workload": workload_name,
        "concurrency": concurrency,
        "total_requests": len(latencies),
        "success_count": success_count,
        "failure_count": failure_count,
        "status_429_count": status_429_count,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "p99_ms": round(p99, 2),
        "min_ms": round(min_lat, 2),
        "max_ms": round(max_lat, 2),
        "throughput_rps": round(throughput, 2),
        "total_duration_sec": round(total_duration_sec, 2),
    }

    print(f"Success: {success_count} | Failures: {failure_count} (429s: {status_429_count})")
    print(f"Latencies (ms) -> p50: {metrics['p50_ms']} | p95: {metrics['p95_ms']} | p99: {metrics['p99_ms']} | min: {metrics['min_ms']} | max: {metrics['max_ms']}")
    print(f"Throughput: {metrics['throughput_rps']} req/sec (Total Time: {metrics['total_duration_sec']}s)")

    return metrics


async def main():
    print("Initializing Database & Creating Test Workspaces...")
    (user1_id, ws1_id, token1), (user2_id, ws2_id, token2) = await setup_test_users()

    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:

        # Workload A: Concurrent RAG Queries
        async def rag_query_fn(c: AsyncClient, i: int):
            ws_id = ws1_id if i % 2 == 0 else ws2_id
            headers = headers1 if i % 2 == 0 else headers2
            res = await c.post(
                "/api/v1/rag/query",
                json={"workspace_id": ws_id, "query": f"Concurrent test query {i}"},
                headers=headers,
            )
            return res.status_code

        metrics_a = await run_workload(client, "A. Concurrent RAG Queries", rag_query_fn, concurrency=10, num_requests=30)

        # Workload B: Concurrent Cache Access
        async def cache_fn(c: AsyncClient, i: int):
            # Same query to trigger cache hits
            res = await c.post(
                "/api/v1/rag/query",
                json={"workspace_id": ws1_id, "query": "What is the capital city of France?"},
                headers=headers1,
            )
            return res.status_code

        metrics_b = await run_workload(client, "B. Concurrent Cache Access", cache_fn, concurrency=15, num_requests=40)

        # Workload C: Concurrent Document Operations
        async def doc_ops_fn(c: AsyncClient, i: int):
            res = await c.get(f"/api/v1/documents?workspace_id={ws1_id}", headers=headers1)
            return res.status_code

        metrics_c = await run_workload(client, "C. Concurrent Document Operations", doc_ops_fn, concurrency=15, num_requests=50)

        # Workload D: Concurrent Authenticated API Requests
        async def auth_api_fn(c: AsyncClient, i: int):
            headers = headers1 if i % 2 == 0 else headers2
            res = await c.get("/api/v1/workspaces", headers=headers)
            return res.status_code

        metrics_d = await run_workload(client, "D. Concurrent Authenticated API Requests", auth_api_fn, concurrency=20, num_requests=60)

        # Workload E: Mixed Workload
        async def mixed_fn(c: AsyncClient, i: int):
            mod = i % 4
            if mod == 0:
                return await rag_query_fn(c, i)
            elif mod == 1:
                return await cache_fn(c, i)
            elif mod == 2:
                return await doc_ops_fn(c, i)
            else:
                return await auth_api_fn(c, i)

        metrics_e = await run_workload(client, "E. Mixed Workload", mixed_fn, concurrency=15, num_requests=60)

        print("\n==================================================")
        print("CONCURRENCY LOAD TEST SUMMARY")
        print("==================================================")
        for m in [metrics_a, metrics_b, metrics_c, metrics_d, metrics_e]:
            print(f"{m['workload']:<40} | Throughput: {m['throughput_rps']:>6.2f} rps | p50: {m['p50_ms']:>6.2f}ms | p95: {m['p95_ms']:>6.2f}ms | Success: {m['success_count']}/{m['total_requests']}")

if __name__ == "__main__":
    asyncio.run(main())
