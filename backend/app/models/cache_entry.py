from datetime import datetime, timezone
from typing import Any, Dict, Optional
import uuid
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class CacheEntry(Base):
    """Semantic and exact response cache model with configuration fingerprinting."""
    __tablename__ = "cache_entries"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    collection_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("collections.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    config_fingerprint: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    query_vector: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)  # Stores vector embedding list
    response_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cache_type: Mapped[str] = mapped_column(String(20), default="exact", nullable=False) # "exact", "semantic"
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    workspace = relationship("Workspace", backref="cache_entries")
    collection = relationship("Collection", backref="cache_entries")
