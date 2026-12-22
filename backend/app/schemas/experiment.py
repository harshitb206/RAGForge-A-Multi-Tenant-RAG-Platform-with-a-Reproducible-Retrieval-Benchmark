from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class ExperimentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None)
    hypothesis: Optional[str] = Field(default=None)
    dataset_id: UUID = Field(..., description="ID of Phase 11 EvaluationDataset to benchmark against.")


class ExperimentRunRead(BaseModel):
    id: UUID
    experiment_id: UUID
    evaluation_run_id: Optional[UUID] = None
    configuration: Dict[str, Any]
    parameters: Dict[str, Any]
    model_versions: Dict[str, Any]
    metrics: Dict[str, Any]
    reproducibility_fingerprint: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ExperimentRead(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    description: Optional[str] = None
    hypothesis: Optional[str] = None
    dataset_id: UUID
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    runs: List[ExperimentRunRead] = Field(default_factory=list)

    class Config:
        from_attributes = True


class ExperimentRunCreate(BaseModel):
    config_name: Optional[str] = Field(default="custom", description="Preset or custom name")
    override_config: Optional[Dict[str, Any]] = Field(default=None, description="Override RAG pipeline parameters")
