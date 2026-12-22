import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from tests.security.test_idor_bola_security import create_user_and_workspace
from app.services.storage import StorageService


@pytest.mark.asyncio
async def test_file_upload_unsupported_extension(client: AsyncClient, db_session: AsyncSession):
    """Attempting upload of prohibited executable or script extensions returns 400."""
    _, ws_a, token_a = await create_user_and_workspace(db_session, "file_sec_a@test.com", "User A", "WS A")
    headers = {"Authorization": f"Bearer {token_a}"}

    files = {"file": ("malicious_script.py", b"import os; os.system('echo pwned')", "text/plain")}
    res = await client.post("/api/v1/documents", data={"workspace_id": str(ws_a.id)}, files=files, headers=headers)
    assert res.status_code == 400
    assert "Unsupported file format" in res.json()["detail"]


@pytest.mark.asyncio
async def test_storage_service_path_traversal_sanitization():
    """StorageService sanitizes path traversal sequences in filenames cleanly."""
    storage = StorageService()

    # Filename with path traversal sequences
    dangerous_filename = "../../../etc/passwd"
    sanitized = storage.sanitize_filename(dangerous_filename)
    assert "/" not in sanitized
    assert ".." not in sanitized
    assert sanitized == "passwd"

    # Filename with null bytes and invalid characters
    null_byte_file = "test\x00_file.txt"
    sanitized_null = storage.sanitize_filename(null_byte_file)
    assert "\x00" not in sanitized_null


@pytest.mark.asyncio
async def test_file_upload_oversized_limit(client: AsyncClient, db_session: AsyncSession, monkeypatch):
    """Uploading a file exceeding configured MAX_UPLOAD_SIZE_MB triggers HTTP 413."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 1)  # 1MB limit for testing

    _, ws_a, token_a = await create_user_and_workspace(db_session, "size_user@test.com", "User A", "WS A")
    headers = {"Authorization": f"Bearer {token_a}"}

    # Generate 1.5MB of content
    large_content = b"A" * (1024 * 1024 + 500 * 1024)
    files = {"file": ("large_doc.txt", large_content, "text/plain")}

    res = await client.post("/api/v1/documents", data={"workspace_id": str(ws_a.id)}, files=files, headers=headers)
    assert res.status_code == 413
    assert "exceeds maximum allowed limit" in res.json()["detail"]
