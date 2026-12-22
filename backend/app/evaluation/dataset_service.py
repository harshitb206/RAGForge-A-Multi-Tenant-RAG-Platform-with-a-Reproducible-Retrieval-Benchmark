import csv
import io
import json
from typing import Any, Dict, List, Optional
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.evaluation import EvaluationDataset, EvaluationGroundTruth, EvaluationQuestion
from app.evaluation.types import DatasetCreateSchema, QuestionCreateSchema


class DatasetService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_dataset(
        self, workspace_id: uuid.UUID, data: DatasetCreateSchema
    ) -> EvaluationDataset:
        dataset = EvaluationDataset(
            workspace_id=workspace_id,
            name=data.name,
            description=data.description,
            version=1,
        )
        self.db.add(dataset)
        await self.db.flush()

        for q_data in data.questions:
            await self.add_question(dataset.id, q_data, bump_version=False)

        await self.db.commit()
        return await self.get_dataset(workspace_id, dataset.id)

    async def get_dataset(
        self, workspace_id: uuid.UUID, dataset_id: uuid.UUID
    ) -> Optional[EvaluationDataset]:
        stmt = (
            select(EvaluationDataset)
            .where(
                EvaluationDataset.workspace_id == workspace_id,
                EvaluationDataset.id == dataset_id,
                EvaluationDataset.is_archived == False,
            )
            .options(
                selectinload(EvaluationDataset.questions).selectinload(
                    EvaluationQuestion.ground_truth
                )
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_datasets(
        self, workspace_id: uuid.UUID
    ) -> List[EvaluationDataset]:
        stmt = (
            select(EvaluationDataset)
            .where(
                EvaluationDataset.workspace_id == workspace_id,
                EvaluationDataset.is_archived == False,
            )
            .options(selectinload(EvaluationDataset.questions))
            .order_by(EvaluationDataset.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def add_question(
        self, dataset_id: uuid.UUID, q_data: QuestionCreateSchema, bump_version: bool = True
    ) -> EvaluationQuestion:
        # Bump dataset version if requested
        dataset_stmt = select(EvaluationDataset).where(EvaluationDataset.id == dataset_id).options(selectinload(EvaluationDataset.questions))
        ds_res = await self.db.execute(dataset_stmt)
        dataset = ds_res.scalar_one_or_none()

        if dataset and bump_version:
            dataset.version += 1

        question = EvaluationQuestion(
            dataset_id=dataset_id,
            query_text=q_data.query_text,
            expected_query_type=q_data.expected_query_type,
        )
        self.db.add(question)
        await self.db.flush()

        if dataset and hasattr(dataset, "questions"):
            dataset.questions.append(question)


        gt = EvaluationGroundTruth(
            question_id=question.id,
            ground_truth_chunk_ids=q_data.ground_truth.ground_truth_chunk_ids,
            ground_truth_document_ids=q_data.ground_truth.ground_truth_document_ids,
            ground_truth_text_snippets=q_data.ground_truth.ground_truth_text_snippets,
            expected_answer=q_data.ground_truth.expected_answer,
            relevance_grades=q_data.ground_truth.relevance_grades,
        )
        self.db.add(gt)
        return question

    async def export_json(self, workspace_id: uuid.UUID, dataset_id: uuid.UUID) -> Dict[str, Any]:
        dataset = await self.get_dataset(workspace_id, dataset_id)
        if not dataset:
            raise ValueError("Dataset not found or access denied")

        return {
            "name": dataset.name,
            "description": dataset.description,
            "version": dataset.version,
            "created_at": dataset.created_at.isoformat(),
            "questions": [
                {
                    "id": str(q.id),
                    "query_text": q.query_text,
                    "expected_query_type": q.expected_query_type,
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

    async def export_csv(self, workspace_id: uuid.UUID, dataset_id: uuid.UUID) -> str:
        dataset = await self.get_dataset(workspace_id, dataset_id)
        if not dataset:
            raise ValueError("Dataset not found or access denied")

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "question_id",
            "query_text",
            "expected_query_type",
            "ground_truth_chunk_ids",
            "ground_truth_document_ids",
            "ground_truth_text_snippets",
            "expected_answer",
            "relevance_grades",
        ])

        for q in dataset.questions:
            gt = q.ground_truth
            writer.writerow([
                str(q.id),
                q.query_text,
                q.expected_query_type or "",
                json.dumps(gt.ground_truth_chunk_ids) if gt else "[]",
                json.dumps(gt.ground_truth_document_ids) if gt else "[]",
                json.dumps(gt.ground_truth_text_snippets) if gt else "[]",
                gt.expected_answer if gt else "",
                json.dumps(gt.relevance_grades) if gt else "{}",
            ])

        return output.getvalue()

    async def import_json(
        self, workspace_id: uuid.UUID, json_data: Dict[str, Any]
    ) -> EvaluationDataset:
        name = json_data.get("name", "Imported Dataset")
        description = json_data.get("description", "Imported via JSON")
        questions_raw = json_data.get("questions", [])

        questions: List[QuestionCreateSchema] = []
        for q in questions_raw:
            gt_data = q.get("ground_truth", {})
            questions.append(
                QuestionCreateSchema(
                    query_text=q.get("query_text", ""),
                    expected_query_type=q.get("expected_query_type"),
                    ground_truth={
                        "ground_truth_chunk_ids": gt_data.get("ground_truth_chunk_ids", []),
                        "ground_truth_document_ids": gt_data.get("ground_truth_document_ids", []),
                        "ground_truth_text_snippets": gt_data.get("ground_truth_text_snippets", []),
                        "expected_answer": gt_data.get("expected_answer"),
                        "relevance_grades": gt_data.get("relevance_grades", {}),
                    },
                )
            )

        create_data = DatasetCreateSchema(name=name, description=description, questions=questions)
        return await self.create_dataset(workspace_id, create_data)
