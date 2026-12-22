import pytest
import io
import fitz  # PyMuPDF
from docx import Document as DocxDocument
from httpx import AsyncClient


async def create_user_and_workspace(client: AsyncClient, email: str, ws_name: str):
    # Register User
    res = await client.post(
        "/api/v1/auth/register",
        json={"name": "Test User", "email": email, "password": "Password123!"},
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Workspace
    ws_res = await client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "description": "Test Workspace"},
        headers=headers,
    )
    ws_id = ws_res.json()["id"]
    return token, headers, ws_id


@pytest.mark.asyncio
async def test_upload_and_ingest_txt_document(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(client, "txt_user@example.com", "TXT Workspace")

    txt_content = b"Header: RAGForge Document Ingestion Test\n\nContent paragraph describing knowledge base features."
    files = {"file": ("test_doc.txt", txt_content, "text/plain")}
    data = {"workspace_id": ws_id}

    response = await client.post(
        "/api/v1/documents",
        data=data,
        files=files,
        headers=headers,
    )
    assert response.status_code == 201
    doc_data = response.json()
    assert doc_data["original_filename"] == "test_doc.txt"
    assert doc_data["file_type"] == "TXT"
    assert doc_data["status"] in ["COMPLETED", "PROCESSING", "UPLOADED"]
    doc_id = doc_data["id"]

    # Verify List Documents
    list_res = await client.get(f"/api/v1/documents?workspace_id={ws_id}", headers=headers)
    assert list_res.status_code == 200
    docs = list_res.json()
    assert len(docs) == 1
    assert docs[0]["id"] == doc_id

    # Verify Get Document Details
    detail_res = await client.get(f"/api/v1/documents/{doc_id}?workspace_id={ws_id}", headers=headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["id"] == doc_id
    assert len(detail["chunks"]) >= 1


@pytest.mark.asyncio
async def test_upload_pdf_docx_md_documents(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(client, "multi_user@example.com", "Multi Format Workspace")

    # 1. PDF Upload
    pdf_doc = fitz.open()
    page = pdf_doc.new_page()
    page.insert_text((50, 50), "PDF Test Content for RAGForge Phase 4.")
    pdf_bytes = pdf_doc.write()
    pdf_doc.close()

    res_pdf = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_id},
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert res_pdf.status_code == 201
    assert res_pdf.json()["file_type"] == "PDF"

    # 2. DOCX Upload
    docx_io = io.BytesIO()
    doc = DocxDocument()
    doc.add_paragraph("DOCX Paragraph Test Content.")
    doc.save(docx_io)

    res_docx = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_id},
        files={"file": ("sample.docx", docx_io.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=headers,
    )
    assert res_docx.status_code == 201
    assert res_docx.json()["file_type"] == "DOCX"

    # 3. MD Upload
    res_md = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_id},
        files={"file": ("README.md", b"# Header\nMarkdown content.", "text/markdown")},
        headers=headers,
    )
    assert res_md.status_code == 201
    assert res_md.json()["file_type"] == "MD"


@pytest.mark.asyncio
async def test_unsupported_file_extension(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(client, "unsupported@example.com", "Bad Extension WS")

    files = {"file": ("malicious.exe", b"MZ...", "application/octet-stream")}
    res = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_id},
        files=files,
        headers=headers,
    )
    assert res.status_code == 400
    assert "Unsupported file format" in res.json()["detail"]


@pytest.mark.asyncio
async def test_reprocess_and_delete_document(client: AsyncClient):
    token, headers, ws_id = await create_user_and_workspace(client, "reprocess_user@example.com", "Reprocess WS")

    # Upload document
    upload_res = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_id},
        files={"file": ("reprocess_me.txt", b"Initial content for reprocessing test.", "text/plain")},
        headers=headers,
    )
    doc_id = upload_res.json()["id"]

    # Reprocess Document
    reprocess_res = await client.post(
        f"/api/v1/documents/{doc_id}/reprocess?workspace_id={ws_id}",
        headers=headers,
    )
    assert reprocess_res.status_code == 200
    assert reprocess_res.json()["id"] == doc_id

    # Delete Document
    del_res = await client.delete(
        f"/api/v1/documents/{doc_id}?workspace_id={ws_id}",
        headers=headers,
    )
    assert del_res.status_code == 204

    # Verify document no longer exists in GET
    get_res = await client.get(
        f"/api/v1/documents/{doc_id}?workspace_id={ws_id}",
        headers=headers,
    )
    assert get_res.status_code == 404


@pytest.mark.asyncio
async def test_document_workspace_isolation(client: AsyncClient):
    token_a, headers_a, ws_a_id = await create_user_and_workspace(client, "usera_doc@example.com", "Workspace A")
    token_b, headers_b, ws_b_id = await create_user_and_workspace(client, "userb_doc@example.com", "Workspace B")

    # User A uploads document in Workspace A
    upload_res = await client.post(
        "/api/v1/documents",
        data={"workspace_id": ws_a_id},
        files={"file": ("private_a.txt", b"User A secret content.", "text/plain")},
        headers=headers_a,
    )
    doc_a_id = upload_res.json()["id"]

    # User B attempts to access User A's document in Workspace A -> HTTP 404
    get_res_b = await client.get(
        f"/api/v1/documents/{doc_a_id}?workspace_id={ws_a_id}",
        headers=headers_b,
    )
    assert get_res_b.status_code == 404

    # User B attempts to delete User A's document -> HTTP 404
    del_res_b = await client.delete(
        f"/api/v1/documents/{doc_a_id}?workspace_id={ws_a_id}",
        headers=headers_b,
    )
    assert del_res_b.status_code == 404

    # User B attempts to reprocess User A's document -> HTTP 404
    reprocess_res_b = await client.post(
        f"/api/v1/documents/{doc_a_id}/reprocess?workspace_id={ws_a_id}",
        headers=headers_b,
    )
    assert reprocess_res_b.status_code == 404

    # User B lists documents for Workspace A -> HTTP 404
    list_res_b = await client.get(
        f"/api/v1/documents?workspace_id={ws_a_id}",
        headers=headers_b,
    )
    assert list_res_b.status_code == 404
