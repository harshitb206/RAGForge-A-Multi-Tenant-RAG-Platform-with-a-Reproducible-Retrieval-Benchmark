import csv
import io
import json
from typing import Any, Dict, List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.research_evidence import ResearchEvidence, ReproducibilitySnapshot
from app.schemas.research import (
    ReproducibilitySnapshotRead,
    ResearchEvidenceCreate,
    ResearchEvidenceRead,
)


class ResearchService:
    """Service managing Research Evidence Logs and Reproducibility Snapshots."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_evidence(
        self, req: ResearchEvidenceCreate, workspace_id: UUID
    ) -> ResearchEvidenceRead:
        evidence = ResearchEvidence(
            workspace_id=workspace_id,
            title=req.title,
            research_question=req.research_question,
            experiment_id=req.experiment_id,
            dataset_id=req.dataset_id,
            dataset_version=req.dataset_version,
            dataset_fingerprint=req.dataset_fingerprint,
            configuration=req.configuration,
            metrics=req.metrics,
            observation=req.observation,
            limitation=req.limitation,
            notes=req.notes,
        )
        self.db.add(evidence)
        await self.db.commit()
        await self.db.refresh(evidence)
        return ResearchEvidenceRead.model_validate(evidence)

    async def list_evidence(self, workspace_id: UUID) -> List[ResearchEvidenceRead]:
        stmt = (
            select(ResearchEvidence)
            .where(ResearchEvidence.workspace_id == workspace_id)
            .order_by(ResearchEvidence.created_at.desc())
        )
        res = await self.db.execute(stmt)
        items = res.scalars().all()
        return [ResearchEvidenceRead.model_validate(item) for item in items]

    async def get_evidence(self, evidence_id: UUID, workspace_id: UUID) -> ResearchEvidenceRead:
        stmt = select(ResearchEvidence).where(
            ResearchEvidence.id == evidence_id, ResearchEvidence.workspace_id == workspace_id
        )
        res = await self.db.execute(stmt)
        item = res.scalar_one_or_none()
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Research evidence not found or access denied.",
            )
        return ResearchEvidenceRead.model_validate(item)

    async def export_evidence(
        self, evidence_id: UUID, workspace_id: UUID, export_format: str = "json"
    ) -> str:
        evidence = await self.get_evidence(evidence_id, workspace_id)
        data = evidence.model_dump(mode="json")

        if export_format.lower() == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["Field", "Value"])
            for key, val in data.items():
                if isinstance(val, (dict, list)):
                    writer.writerow([key, json.dumps(val)])
                else:
                    writer.writerow([key, str(val) if val is not None else ""])
            return output.getvalue()
        
        return json.dumps(data, indent=2)

    async def create_snapshot(
        self,
        workspace_id: UUID,
        fingerprint: str,
        configuration: Dict[str, Any],
        model_versions: Dict[str, Any],
        experiment_id: Optional[UUID] = None,
        dataset_id: Optional[UUID] = None,
        dataset_version: Optional[int] = None,
        dataset_fingerprint: Optional[str] = None,
    ) -> ReproducibilitySnapshotRead:
        snapshot = ReproducibilitySnapshot(
            workspace_id=workspace_id,
            experiment_id=experiment_id,
            fingerprint=fingerprint,
            software_version="13.0.0",
            configuration=configuration,
            model_versions=model_versions,
            dataset_id=dataset_id,
            dataset_version=dataset_version,
            dataset_fingerprint=dataset_fingerprint,
        )
        self.db.add(snapshot)
        await self.db.commit()
        await self.db.refresh(snapshot)
        return ReproducibilitySnapshotRead.model_validate(snapshot)

    async def list_snapshots(self, workspace_id: UUID) -> List[ReproducibilitySnapshotRead]:
        stmt = (
            select(ReproducibilitySnapshot)
            .where(ReproducibilitySnapshot.workspace_id == workspace_id)
            .order_by(ReproducibilitySnapshot.created_at.desc())
        )
        res = await self.db.execute(stmt)
        items = res.scalars().all()
        return [ReproducibilitySnapshotRead.model_validate(item) for item in items]
