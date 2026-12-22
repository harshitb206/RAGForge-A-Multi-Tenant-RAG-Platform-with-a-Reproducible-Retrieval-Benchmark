from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class ResearchEvidenceCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    research_question: str = Field(..., min_length=1)
    experiment_id: Optional[UUID] = Field(default=None)
    dataset_id: Optional[UUID] = Field(default=None)
    dataset_version: Optional[int] = Field(default=None)
    dataset_fingerprint: Optional[str] = Field(default=None)
    configuration: Dict[str, Any] = Field(default_factory=dict)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    observation: str = Field(..., min_length=1)
    limitation: Optional[str] = Field(default=None)
    notes: Optional[str] = Field(default=None)


class ResearchEvidenceRead(BaseModel):
    id: UUID
    workspace_id: UUID
    experiment_id: Optional[UUID] = None
    title: str
    research_question: str
    dataset_id: Optional[UUID] = None
    dataset_version: Optional[int] = None
    dataset_fingerprint: Optional[str] = None
    configuration: Dict[str, Any]
    metrics: Dict[str, Any]
    observation: str
    limitation: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ReproducibilitySnapshotRead(BaseModel):
    id: UUID
    workspace_id: UUID
    experiment_id: Optional[UUID] = None
    fingerprint: str
    software_version: str
    configuration: Dict[str, Any]
    model_versions: Dict[str, Any]
    dataset_id: Optional[UUID] = None
    dataset_version: Optional[int] = None
    dataset_fingerprint: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
