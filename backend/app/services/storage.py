import os
import re
import shutil
from pathlib import Path
from typing import Optional, Tuple
from uuid import UUID
from fastapi import HTTPException, UploadFile, status
from app.core.config import settings
from app.core.logging import logger


class StorageService:
    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir or settings.UPLOAD_STORAGE_DIR).resolve()
        os.makedirs(self.base_dir, exist_ok=True)

    def sanitize_filename(self, filename: str) -> str:
        """Sanitizes user filename to prevent path traversal or special char injection."""
        filename = os.path.basename(filename)
        # Remove any path traversal sequences or null bytes
        filename = re.sub(r'[^\w\s\.-]', '_', filename)
        return filename.strip() or "unnamed_document"

    def get_document_path(self, workspace_id: UUID, document_id: UUID, filename: str) -> Path:
        """Generates absolute storage path: base_dir/<workspace_id>/<document_id>/<filename>."""
        safe_name = self.sanitize_filename(filename)
        workspace_dir = self.base_dir / str(workspace_id)
        doc_dir = workspace_dir / str(document_id)
        target_path = doc_dir / safe_name

        # Explicit path traversal security boundary validation
        resolved_path = target_path.resolve()
        if not resolved_path.is_relative_to(self.base_dir.resolve()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Path traversal attempt detected in filename.",
            )
        return target_path

    async def save_upload_file(
        self, upload_file: UploadFile, workspace_id: UUID, document_id: UUID
    ) -> Tuple[Path, int]:
        """Saves uploaded file to disk with strict size limit check. Returns (Path, bytes_written)."""
        safe_filename = self.sanitize_filename(upload_file.filename or "file")
        target_path = self.get_document_path(workspace_id, document_id, safe_filename)
        target_path.parent.mkdir(parents=True, exist_ok=True)

        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        bytes_written = 0

        try:
            with open(target_path, "wb") as buffer:
                while chunk := await upload_file.read(1024 * 1024):  # 1MB chunks
                    bytes_written += len(chunk)
                    if bytes_written > max_bytes:
                        buffer.close()
                        if target_path.exists():
                            os.remove(target_path)
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"File size exceeds maximum allowed limit of {settings.MAX_UPLOAD_SIZE_MB}MB.",
                        )
                    buffer.write(chunk)
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e
            logger.error("file_save_failed", path=str(target_path), error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save file to storage: {str(e)}",
            )

        return target_path, bytes_written

    def delete_document_file(self, workspace_id: UUID, document_id: UUID) -> bool:
        """Deletes physical document directory from disk."""
        doc_dir = self.base_dir / str(workspace_id) / str(document_id)
        if doc_dir.exists():
            try:
                shutil.rmtree(doc_dir)
                logger.info("file_storage_deleted", workspace_id=str(workspace_id), document_id=str(document_id))
                return True
            except Exception as e:
                logger.error("file_deletion_failed", dir=str(doc_dir), error=str(e))
                return False
        return False
