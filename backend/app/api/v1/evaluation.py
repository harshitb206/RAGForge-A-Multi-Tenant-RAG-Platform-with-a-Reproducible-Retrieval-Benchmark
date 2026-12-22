import asyncio
import csv
import io
import json
from typing import Any, Dict, List, Optional
import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.db.session import AsyncSessionLocal, get_db
from app.models.evaluation import EvaluationDataset, EvaluationQuestion, EvaluationResult, EvaluationRun
from app.models.user import User
from app.services.workspace_service import WorkspaceService
from app.evaluation.dataset_service import DatasetService
from app.evaluation.runner import EvaluationRunner
from app.evaluation.types import (
    DatasetCreateSchema,
    DatasetResponseSchema,
    EvaluationResultResponse,
    EvaluationRunRequest,
    EvaluationRunResponse,
    QuestionCreateSchema,
    QuestionResponseSchema,
)

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


async def _get_validated_workspace_id(
    workspace_id_header: Optional[str],
    current_user: User,
    db: AsyncSession,
) -> uuid.UUID:
    """Resolves and validates workspace authorization."""
    if not workspace_id_header:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Workspace-Id header is required.",
        )
    try:
        ws_id = uuid.UUID(workspace_id_header)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid workspace ID format.",
        )

    ws_service = WorkspaceService(db)
    # Throws 403/404 if user is not member of workspace
    await ws_service.get_workspace(ws_id, current_user)
    return ws_id


async def _run_eval_background(run_id: uuid.UUID, user_id: uuid.UUID):
    """Background task runner function with isolated DB session."""
    async with AsyncSessionLocal() as db:
        user_stmt = select(User).where(User.id == user_id)
        user_res = await db.execute(user_stmt)
        user = user_res.scalar_one_or_none()
        if user:
            runner = EvaluationRunner(db)
            await runner.execute_run(run_id, user)


@router.get("/datasets", response_model=List[DatasetResponseSchema])
async def list_datasets(
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    svc = DatasetService(db)
    datasets = await svc.list_datasets(ws_id)
    return [
        DatasetResponseSchema(
            id=d.id,
            workspace_id=d.workspace_id,
            name=d.name,
            description=d.description,
            version=d.version,
            is_archived=d.is_archived,
            created_at=d.created_at,
            updated_at=d.updated_at,
            question_count=len(d.questions),
        )
        for d in datasets
    ]


@router.post("/datasets", response_model=DatasetResponseSchema, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    data: DatasetCreateSchema,
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    svc = DatasetService(db)
    dataset = await svc.create_dataset(ws_id, data)
    return DatasetResponseSchema(
        id=dataset.id,
        workspace_id=dataset.workspace_id,
        name=dataset.name,
        description=dataset.description,
        version=dataset.version,
        is_archived=dataset.is_archived,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
        question_count=len(dataset.questions),
    )


@router.get("/datasets/{dataset_id}")
async def get_dataset(
    dataset_id: uuid.UUID,
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    svc = DatasetService(db)
    dataset = await svc.get_dataset(ws_id, dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or access denied.",
        )

    return {
        "id": str(dataset.id),
        "workspace_id": str(dataset.workspace_id),
        "name": dataset.name,
        "description": dataset.description,
        "version": dataset.version,
        "created_at": dataset.created_at.isoformat(),
        "questions": [
            {
                "id": str(q.id),
                "dataset_id": str(q.dataset_id),
                "query_text": q.query_text,
                "expected_query_type": q.expected_query_type,
                "created_at": q.created_at.isoformat(),
                "ground_truth": {
                    "ground_truth_chunk_ids": q.ground_truth.ground_truth_chunk_ids if q.ground_truth else [],
                    "ground_truth_document_ids": q.ground_truth.ground_truth_document_ids if q.ground_truth else [],
                    "ground_truth_text_snippets": q.ground_truth.ground_truth_text_snippets if q.ground_truth else [],
                    "expected_answer": q.ground_truth.expected_answer if q.ground_truth else None,
                    "relevance_grades": q.ground_truth.relevance_grades if q.ground_truth else {},
                },
            }
            for q in dataset.questions
        ],
    }


@router.post("/datasets/{dataset_id}/questions")
async def add_question(
    dataset_id: uuid.UUID,
    data: QuestionCreateSchema,
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    svc = DatasetService(db)
    dataset = await svc.get_dataset(ws_id, dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or access denied.",
        )

    q = await svc.add_question(dataset_id, data)
    await db.commit()
    return {"status": "success", "question_id": str(q.id), "dataset_version": dataset.version}


@router.post("/datasets/import")
async def import_dataset(
    payload: Dict[str, Any],
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    svc = DatasetService(db)
    dataset = await svc.import_json(ws_id, payload)
    return {"status": "success", "dataset_id": str(dataset.id), "name": dataset.name}


@router.get("/datasets/{dataset_id}/export")
async def export_dataset(
    dataset_id: uuid.UUID,
    format: str = Query("json", pattern="^(json|csv)$"),
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    svc = DatasetService(db)

    if format == "json":
        data = await svc.export_json(ws_id, dataset_id)
        return Response(
            content=json.dumps(data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=dataset_{dataset_id}.json"},
        )
    else:
        csv_str = await svc.export_csv(ws_id, dataset_id)
        return Response(
            content=csv_str,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=dataset_{dataset_id}.csv"},
        )


@router.post("/runs", response_model=EvaluationRunResponse, status_code=status.HTTP_201_CREATED)
async def start_run(
    req: EvaluationRunRequest,
    background_tasks: BackgroundTasks,
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    svc = DatasetService(db)
    dataset = await svc.get_dataset(ws_id, req.dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation dataset not found or access denied.",
        )

    if not dataset.questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot execute benchmark on an empty dataset with no questions.",
        )

    # Build config snapshot
    config_snapshot = {
        "preset_keys": req.preset_keys or [],
        "custom_configs": req.custom_configs or [],
        "run_name": req.run_name or f"Benchmark - {dataset.name}",
    }

    eval_run = EvaluationRun(
        workspace_id=ws_id,
        dataset_id=dataset.id,
        dataset_version=dataset.version,
        status="PENDING",
        config_snapshot=config_snapshot,
        models_snapshot={},
        reproducibility_fingerprint="",
        total_questions=len(dataset.questions),
        completed_questions=0,
        failed_questions=0,
        progress_percentage=0.0,
        summary_metrics={},
    )
    db.add(eval_run)
    await db.commit()
    await db.refresh(eval_run)

    # Launch background async task without blocking HTTP request
    background_tasks.add_task(_run_eval_background, eval_run.id, current_user.id)

    return EvaluationRunResponse.model_validate(eval_run)


@router.get("/runs", response_model=List[EvaluationRunResponse])
async def list_runs(
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    stmt = (
        select(EvaluationRun)
        .where(EvaluationRun.workspace_id == ws_id)
        .order_by(EvaluationRun.created_at.desc())
    )
    res = await db.execute(stmt)
    runs = res.scalars().all()
    return [EvaluationRunResponse.model_validate(r) for r in runs]


@router.get("/runs/{run_id}")
async def get_run_details(
    run_id: uuid.UUID,
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    stmt = (
        select(EvaluationRun)
        .where(EvaluationRun.id == run_id, EvaluationRun.workspace_id == ws_id)
        .options(
            selectinload(EvaluationRun.results).selectinload(EvaluationResult.question)
        )
    )
    res = await db.execute(stmt)
    run = res.scalar_one_or_none()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation run not found or access denied.",
        )

    results_data = [
        {
            "id": str(r.id),
            "question_id": str(r.question_id),
            "query_text": r.question.query_text if r.question else None,
            "matching_method": r.matching_method,
            "retrieval_metrics": r.retrieval_metrics,
            "faithfulness_metrics": r.faithfulness_metrics,
            "answer_relevance_metrics": r.answer_relevance_metrics,
            "stage_latencies": r.stage_latencies,
            "total_latency_ms": r.total_latency_ms,
            "retrieved_chunks_snapshot": r.retrieved_chunks_snapshot,
            "generated_answer": r.generated_answer,
            "is_failed": r.is_failed,
            "error_details": r.error_details,
        }
        for r in run.results
    ]

    return {
        "run": EvaluationRunResponse.model_validate(run),
        "results": results_data,
    }


@router.get("/runs/{run_id}/export")
async def export_run_results(
    run_id: uuid.UUID,
    format: str = Query("json", pattern="^(json|csv)$"),
    x_workspace_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_id = await _get_validated_workspace_id(x_workspace_id, current_user, db)
    stmt = (
        select(EvaluationRun)
        .where(EvaluationRun.id == run_id, EvaluationRun.workspace_id == ws_id)
        .options(
            selectinload(EvaluationRun.results).selectinload(EvaluationResult.question)
        )
    )
    res = await db.execute(stmt)
    run = res.scalar_one_or_none()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation run not found or access denied.",
        )

    if format == "json":
        export_payload = {
            "run_id": str(run.id),
            "workspace_id": str(run.workspace_id),
            "dataset_id": str(run.dataset_id),
            "dataset_version": run.dataset_version,
            "reproducibility_fingerprint": run.reproducibility_fingerprint,
            "config_snapshot": run.config_snapshot,
            "models_snapshot": run.models_snapshot,
            "summary_metrics": run.summary_metrics,
            "created_at": run.created_at.isoformat(),
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "results": [
                {
                    "result_id": str(r.id),
                    "question_id": str(r.question_id),
                    "query_text": r.question.query_text if r.question else "",
                    "matching_method": r.matching_method,
                    "retrieval_metrics": r.retrieval_metrics,
                    "faithfulness_metrics": r.faithfulness_metrics,
                    "answer_relevance_metrics": r.answer_relevance_metrics,
                    "stage_latencies": r.stage_latencies,
                    "total_latency_ms": r.total_latency_ms,
                    "generated_answer": r.generated_answer,
                    "is_failed": r.is_failed,
                    "error_details": r.error_details,
                }
                for r in run.results
            ],
        }
        return Response(
            content=json.dumps(export_payload, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=eval_run_{run_id}.json"},
        )
    else:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "result_id",
            "question_id",
            "query_text",
            "matching_method",
            "mrr",
            "precision_p1",
            "recall_r5",
            "ndcg_5",
            "faithfulness",
            "answer_relevance",
            "total_latency_ms",
            "is_failed",
            "error_reason",
        ])
        for r in run.results:
            rm = r.retrieval_metrics or {}
            prec = rm.get("precision", {})
            rec = rm.get("recall", {})
            ndcg = rm.get("ndcg", {})
            fm = r.faithfulness_metrics or {}
            arm = r.answer_relevance_metrics or {}

            writer.writerow([
                str(r.id),
                str(r.question_id),
                r.question.query_text if r.question else "",
                r.matching_method,
                rm.get("mrr", 0.0),
                prec.get("p@1", 0.0),
                rec.get("r@5", 0.0),
                ndcg.get("ndcg@5", 0.0),
                fm.get("faithfulness", ""),
                arm.get("answer_relevance_score", 0.0),
                r.total_latency_ms,
                r.is_failed,
                r.error_details.get("reason", r.error_details.get("error", "")),
            ])

        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=eval_run_{run_id}.csv"},
        )
