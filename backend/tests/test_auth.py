import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import verify_password
from app.repositories.user_repository import UserRepository


@pytest.mark.asyncio
async def test_registration_success(client: AsyncClient):
    payload = {
        "name": "User Alpha",
        "email": "alpha@example.com",
        "password": "Password123!",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "alpha@example.com"
    assert data["user"]["name"] == "User Alpha"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]


@pytest.mark.asyncio
async def test_duplicate_registration_fails(client: AsyncClient):
    payload = {
        "name": "User Alpha",
        "email": "alpha@example.com",
        "password": "Password123!",
    }
    await client.post("/api/v1/auth/register", json=payload)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.asyncio
async def test_password_is_hashed(client: AsyncClient, db_session: AsyncSession):
    payload = {
        "name": "User Beta",
        "email": "beta@example.com",
        "password": "SecretPassword456!",
    }
    await client.post("/api/v1/auth/register", json=payload)

    user_repo = UserRepository(db_session)
    user = await user_repo.get_by_email("beta@example.com")
    assert user is not None
    assert user.password_hash != "SecretPassword456!"
    assert verify_password("SecretPassword456!", user.password_hash)


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    reg_payload = {
        "name": "User Gamma",
        "email": "gamma@example.com",
        "password": "MySecretPass789!",
    }
    await client.post("/api/v1/auth/register", json=reg_payload)

    login_payload = {
        "email": "gamma@example.com",
        "password": "MySecretPass789!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "gamma@example.com"


@pytest.mark.asyncio
async def test_invalid_password_fails(client: AsyncClient):
    reg_payload = {
        "name": "User Gamma",
        "email": "gamma@example.com",
        "password": "MySecretPass789!",
    }
    await client.post("/api/v1/auth/register", json=reg_payload)

    login_payload = {
        "email": "gamma@example.com",
        "password": "WrongPassword!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


@pytest.mark.asyncio
async def test_unknown_user_login_fails(client: AsyncClient):
    login_payload = {
        "email": "nonexistent@example.com",
        "password": "Password123!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_me_authenticated(client: AsyncClient):
    reg_payload = {
        "name": "User Delta",
        "email": "delta@example.com",
        "password": "Password123!",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    token = reg_res.json()["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "delta@example.com"
    assert data["name"] == "User Delta"
    assert data["is_active"] is True
    assert "password" not in data


@pytest.mark.asyncio
async def test_get_me_unauthenticated_fails(client: AsyncClient):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_clears_cookie(client: AsyncClient):
    response = await client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    assert response.json()["message"] == "Successfully logged out."
