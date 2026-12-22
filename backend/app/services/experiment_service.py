from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.evaluation.runner import EvaluationRunner
from app.evaluation.fingerprint import compute_reproducibility_fingerprint
from app.evaluation.types import PRESET_CONFIGURATIONS
from app.models.evaluation import EvaluationDataset, EvaluationRun
from app.models.experiment import Experiment, ExperimentRun
from app.models.user import User
from app.schemas.experiment import (
    ExperimentCreate,
    ExperimentRead,
    ExperimentRunCreate,
    ExperimentRunRead,
)


class ExperimentService:
    """Service orchestrating research experiments over Phase 11 Evaluation Lab."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_experiment(
        self, req: ExperimentCreate, workspace_id: UUID
    ) -> ExperimentRead:
        # Validate dataset exists in workspace
        stmt = select(EvaluationDataset).where(
            EvaluationDataset.id == req.dataset_id,
            EvaluationDataset.workspace_id == workspace_id,
            EvaluationDataset.is_archived == False,
        )
        res = await self.db.execute(stmt)
        dataset = res.scalar_one_or_none()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluation Dataset not found in current workspace.",
            )

        experiment = Experiment(
            workspace_id=workspace_id,
            name=req.name,
            description=req.description,
            hypothesis=req.hypothesis,
            dataset_id=req.dataset_id,
            status="CREATED",
        )
        self.db.add(experiment)
        await self.db.commit()
        await self.db.refresh(experiment)
        return await self.get_experiment(experiment.id, workspace_id)

    async def list_experiments(self, workspace_id: UUID) -> List[ExperimentRead]:
        stmt = (
            select(Experiment)
            .where(Experiment.workspace_id == workspace_id)
            .options(selectinload(Experiment.runs))
            .order_by(Experiment.created_at.desc())
        )
        res = await self.db.execute(stmt)
        experiments = res.scalars().all()
        return [ExperimentRead.model_validate(e) for e in experiments]

    async def get_experiment(self, experiment_id: UUID, workspace_id: UUID) -> ExperimentRead:
        stmt = (
            select(Experiment)
            .where(Experiment.id == experiment_id, Experiment.workspace_id == workspace_id)
            .options(selectinload(Experiment.runs))
        )
        res = await self.db.execute(stmt)
        exp = res.scalar_one_or_none()
        if not exp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Experiment not found or access denied.",
            )
        return ExperimentRead.model_validate(exp)

    async def run_experiment(
        self,
        experiment_id: UUID,
        req: ExperimentRunCreate,
        workspace_id: UUID,
        current_user: User,
    ) -> ExperimentRunRead:
        """Launches an experiment run by creating a Phase 11 EvaluationRun and executing it directly."""
        stmt = select(Experiment).where(
            Experiment.id == experiment_id, Experiment.workspace_id == workspace_id
        )
        res = await self.db.execute(stmt)
        exp = res.scalar_one_or_none()
        if not exp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Experiment not found or access denied.",
            )

        # 1. Create Phase 11 EvaluationRun directly
        runner = EvaluationRunner(self.db)
        eval_run = await runner.create_run(
            dataset_id=exp.dataset_id,
            workspace_id=workspace_id,
            user_id=current_user.id,
            config_name=req.config_name or "hybrid",
            override_config=req.override_config,
        )

        # 2. Execute EvaluationRun
        await runner.execute_run(eval_run.id, current_user)

        # 3. Refresh EvaluationRun to fetch final metrics
        eval_run_completed = await runner.get_run(eval_run.id, workspace_id=workspace_id)

        # 4. Create ExperimentRun record referencing the EvaluationRun
        exp_run = ExperimentRun(
            experiment_id=exp.id,
            evaluation_run_id=eval_run_completed.id,
            configuration=eval_run_completed.config_snapshot or {},
            parameters=req.override_config or {},
            model_versions=eval_run_completed.models_snapshot or {},
            metrics=eval_run_completed.summary_metrics or {},
            reproducibility_fingerprint=eval_run_completed.reproducibility_fingerprint or "",
            status=eval_run_completed.status,
            started_at=eval_run_completed.created_at,
            completed_at=eval_run_completed.completed_at,
        )
        self.db.add(exp_run)

        exp.status = "COMPLETED"
        exp.completed_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(exp_run)

        return ExperimentRunRead.model_validate(exp_run)
