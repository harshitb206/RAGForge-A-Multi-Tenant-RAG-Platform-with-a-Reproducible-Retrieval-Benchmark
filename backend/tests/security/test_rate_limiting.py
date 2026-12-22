import pytest
from httpx import AsyncClient
from app.core.config import settings


@pytest.mark.asyncio
async def test_security_headers_present(client: AsyncClient):
    """Verifies that security headers (nosniff, DENY, CSP, Referrer, Permissions) are returned in all responses."""
    res = await client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert "default-src 'self'" in res.headers.get("Content-Security-Policy", "")
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "camera=()" in res.headers.get("Permissions-Policy", "")
    # Verify deprecated X-XSS-Protection is NOT included
    assert "X-XSS-Protection" not in res.headers


@pytest.mark.asyncio
async def test_rate_limiting_trigger(client: AsyncClient, monkeypatch):
    """Verifies rate limiting middleware returns HTTP 429 when threshold is exceeded."""
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "RATE_LIMIT_AUTH_PER_MINUTE", 3)

    # Issue requests up to threshold
    for _ in range(3):
        res = await client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit_test@example.com", "password": "wrong"},
        )
        assert res.status_code in [401, 429]

    # The 4th request must trigger rate limit 429
    res_exceeded = await client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit_test@example.com", "password": "wrong"},
    )
    assert res_exceeded.status_code == 429
    assert "Rate limit exceeded" in res_exceeded.json()["detail"]
    assert res_exceeded.headers.get("Retry-After") == "60"
