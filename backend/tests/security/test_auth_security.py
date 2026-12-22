from datetime import timedelta
import pytest
from httpx import AsyncClient
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_unauthenticated_request_fails(client: AsyncClient):
    """Requests without auth token or header should receive 401 Unauthorized."""
    response = await client.get("/api/v1/workspaces")
    assert response.status_code == 401
    assert "token or API key is missing" in response.json()["detail"]


@pytest.mark.asyncio
async def test_tampered_jwt_signature_fails(client: AsyncClient):
    """Token with invalid/tampered signature should be rejected with 401."""
    fake_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3OC0xMjM0LTEyMzQtMTIzNC0xMjM0NTY3ODEyMzQifQ.invalid_signature"
    response = await client.get(
        "/api/v1/workspaces",
        headers={"Authorization": f"Bearer {fake_token}"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_expired_jwt_token_fails(client: AsyncClient):
    """Expired JWT access token should be rejected with 401."""
    expired_token = create_access_token(
        subject="12345678-1234-1234-1234-123456781234",
        expires_delta=timedelta(seconds=-3600),
    )
    response = await client.get(
        "/api/v1/workspaces",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert response.status_code == 401
    assert "Invalid or expired" in response.json()["detail"]


@pytest.mark.asyncio
async def test_malformed_token_subject_fails(client: AsyncClient):
    """JWT token with non-UUID subject identifier should return 401."""
    malformed_token = create_access_token(subject="not-a-valid-uuid-string")
    response = await client.get(
        "/api/v1/workspaces",
        headers={"Authorization": f"Bearer {malformed_token}"},
    )
    assert response.status_code == 401
    assert "Malformed token subject" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    """Attempting login with unregistered email or wrong password returns 401."""
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent@example.com", "password": "wrongpassword123"},
    )
    assert res.status_code == 401
