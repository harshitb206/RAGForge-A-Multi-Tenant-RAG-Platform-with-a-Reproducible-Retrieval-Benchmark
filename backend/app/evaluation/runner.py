from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.evaluation import EvaluationDataset, EvaluationQuestion, EvaluationResult, EvaluationRun
from app.models.user import User
from app.rag.service import RAGService
from app.schemas.rag import RAGQueryRequest
from app.evaluation.fingerprint import compute_reproducibility_fingerprint
from app.evaluation.generation_metrics import calculate_generation_metrics
from app.evaluation.latency import StageTimer, compute_latency_stats
from app.evaluation.retrieval_metrics import calculate_retrieval_metrics
from app.evaluation.types import PRESET_CONFIGURATIONS

from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


class EvaluationRunner:
    """Async Orchestrator for RAGForge Benchmark Runs."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_run(
        self,
        dataset_id: uuid.UUID,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        config_name: str = "hybrid",
        override_config: Optional[Dict[str, Any]] = None,
    ) -> EvaluationRun:
        stmt = (
            select(EvaluationDataset)
            .where(
                EvaluationDataset.id == dataset_id,
                EvaluationDataset.workspace_id == workspace_id,
                EvaluationDataset.is_archived == False,
            )
            .options(selectinload(EvaluationDataset.questions))
        )
        res = await self.db.execute(stmt)
        dataset = res.scalar_one_or_none()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluation dataset not found",
            )

        config_snapshot = {
            "preset_keys": [config_name] if config_name in PRESET_CONFIGURATIONS else [],
            "custom_configs": [override_config] if override_config else [],
            "run_name": f"Experiment Run ({config_name})",
        }

        run = EvaluationRun(
            workspace_id=workspace_id,
            dataset_id=dataset_id,
            dataset_version=dataset.version,
            status="PENDING",
            config_snapshot=config_snapshot,
            models_snapshot={},
            reproducibility_fingerprint="",
            total_questions=len(dataset.questions) if dataset.questions else 0,
            completed_questions=0,
            failed_questions=0,
            progress_percentage=0.0,
            summary_metrics={},
        )
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        return run

    async def get_run(self, run_id: uuid.UUID, workspace_id: uuid.UUID) -> EvaluationRun:
        stmt = select(EvaluationRun).where(
            EvaluationRun.id == run_id,
            EvaluationRun.workspace_id == workspace_id,
        )
        res = await self.db.execute(stmt)
        run = res.scalar_one_or_none()
        if not run:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluation run not found",
            )
        return run

    async def execute_run(self, run_id: uuid.UUID, current_user: User) -> None:
        """Executes a benchmark run in the background."""
        # Fetch EvaluationRun with dataset and questions
        stmt = (
            select(EvaluationRun)
            .where(EvaluationRun.id == run_id)
            .options(
                selectinload(EvaluationRun.dataset)
                .selectinload(EvaluationDataset.questions)
                .selectinload(EvaluationQuestion.ground_truth)
            )
        )
        res = await self.db.execute(stmt)
        run = res.scalar_one_or_none()
        if not run:
            logger.error(f"EvaluationRun {run_id} not found")
            return

        try:
            run.status = "RUNNING"
            await self.db.commit()

            dataset = run.dataset
            questions = dataset.questions

            # 1. Capture models snapshot
            models_snapshot = {
                "embedding_model": settings.SENTENCE_TRANSFORMER_MODEL,
                "reranker_provider": settings.RERANKER_PROVIDER,
                "reranker_model": settings.RERANKER_MODEL,
                "llm_provider": settings.LLM_PROVIDER,
                "llm_model": settings.GEMINI_MODEL if settings.LLM_PROVIDER == "gemini" else getattr(settings, "OPENAI_MODEL", "mock"),
                "evaluator_provider": settings.LLM_PROVIDER,
                "evaluator_model": settings.GEMINI_MODEL if settings.LLM_PROVIDER == "gemini" else "default",
            }

            run.models_snapshot = models_snapshot

            # 2. Compute reproducibility fingerprint
            question_ids = [str(q.id) for q in questions]
            fingerprint = compute_reproducibility_fingerprint(
                dataset_id=str(dataset.id),
                dataset_version=run.dataset_version,
                question_ids=question_ids,
                config_snapshot=run.config_snapshot,
                models_snapshot=models_snapshot,
            )
            run.reproducibility_fingerprint = fingerprint

            # Determine preset configs to execute
            preset_keys = run.config_snapshot.get("preset_keys", list(PRESET_CONFIGURATIONS.keys()))
            custom_configs = run.config_snapshot.get("custom_configs", [])

            configs_to_run: List[Dict[str, Any]] = []
            for pkey in preset_keys:
                if pkey in PRESET_CONFIGURATIONS:
                    configs_to_run.append(PRESET_CONFIGURATIONS[pkey])
            for cconf in custom_configs:
                configs_to_run.append(cconf)

            if not configs_to_run:
                configs_to_run = [PRESET_CONFIGURATIONS["hybrid_rerank"]]

            total_tasks = len(questions) * len(configs_to_run)
            run.total_questions = total_tasks
            run.completed_questions = 0
            run.failed_questions = 0
            run.progress_percentage = 0.0
            await self.db.commit()

            rag_service = RAGService(self.db)
            all_results: List[EvaluationResult] = []

            # 3. Benchmark Loop
            for config in configs_to_run:
                config_name = config.get("name", "Unknown Config")
                for q in questions:
                    gt = q.ground_truth

                    # Ground Truth Verification Check Rule:
                    # Before running query, verify ground truth validity.
                    gt_chunks = gt.ground_truth_chunk_ids if gt else []
                    gt_docs = gt.ground_truth_document_ids if gt else []
                    gt_snippets = gt.ground_truth_text_snippets if gt else []
                    relevance_grades = gt.relevance_grades if gt else {}
                    expected_ans = gt.expected_answer if gt else None

                    is_invalid = not (gt_chunks or gt_docs or gt_snippets)

                    if is_invalid:
                        # Mark question as failed without fabricating missing ground truth
                        result = EvaluationResult(
                            run_id=run.id,
                            question_id=q.id,
                            matching_method="none",
                            retrieval_metrics={},
                            faithfulness_metrics={},
                            answer_relevance_metrics={},
                            stage_latencies={},
                            total_latency_ms=0.0,
                            retrieved_chunks_snapshot=[],
                            generated_answer=None,
                            is_failed=True,
                            error_details={
                                "reason": "Incomplete ground truth — question has no chunk_id, document_id, or text_snippet ground truth.",
                                "config": config_name,
                            },
                        )
                        self.db.add(result)
                        run.failed_questions += 1
                        all_results.append(result)
                    else:
                        # Execute query via RAGService with Stage Timers
                        try:
                            req = RAGQueryRequest(
                                workspace_id=run.workspace_id,
                                query=q.query_text,
                                top_k=config.get("final_top_k", 5),
                                retrieval_strategy=config.get("retrieval_strategy", "hybrid"),
                                reranking_enabled=config.get("reranking_enabled", False),
                                adaptive_enabled=config.get("adaptive_enabled", False),
                                compression_enabled=config.get("compression_enabled", False),
                                verification_enabled=config.get("verification_enabled", False),
                                advanced_rag=config.get("advanced_rag"),
                            )

                            with StageTimer() as total_timer:
                                response = await rag_service.execute_query(req, current_user)

                            # Extract stage latencies
                            ret_meta = response.retrieval
                            gen_meta = response.generation
                            comp_meta = response.compression
                            ver_meta = response.verification

                            stage_latencies = {
                                "analysis": ret_meta.query_analysis_latency_ms if ret_meta else 0.0,
                                "transformation": getattr(ret_meta, "transformation_latency_ms", 0.0),
                                "retrieval": ret_meta.retrieval_latency_ms if ret_meta else 0.0,
                                "reranking": ret_meta.reranking_latency_ms if ret_meta else 0.0,
                                "compression": comp_meta.latency_ms if comp_meta else 0.0,
                                "generation": gen_meta.generation_latency_ms if gen_meta else 0.0,
                                "verification": ver_meta.latency_ms if ver_meta else 0.0,
                                "total": total_timer.elapsed_ms or response.total_latency_ms,
                            }

                            # Convert response sources to chunk dicts
                            retrieved_chunks = [
                                {
                                    "id": str(src.chunk_id) if src.chunk_id else None,
                                    "chunk_id": str(src.chunk_id) if src.chunk_id else None,
                                    "document_id": str(src.document_id) if src.document_id else None,
                                    "document_name": src.document_name,
                                    "score": src.score,
                                    "retrieval_strategy": src.retrieval_strategy,
                                }
                                for src in response.sources
                            ]

                            # Calculate Retrieval Metrics
                            ret_metrics = calculate_retrieval_metrics(
                                retrieved_chunks=retrieved_chunks,
                                ground_truth_chunk_ids=gt_chunks,
                                ground_truth_document_ids=gt_docs,
                                ground_truth_text_snippets=gt_snippets,
                                relevance_grades=relevance_grades,
                            )

                            # Calculate Generation & Faithfulness Metrics
                            ver_dict = None
                            if ver_meta:
                                ver_dict = {
                                    "verification_enabled": ver_meta.enabled,
                                    "supported_claim_count": ver_meta.supported_claim_count,
                                    "partially_supported_claim_count": ver_meta.partially_supported_claim_count,
                                    "unsupported_claim_count": ver_meta.unsupported_claim_count,
                                    "verification_verified": ver_meta.verified,
                                    "verification_confidence": ver_meta.confidence,
                                }

                            gen_metrics = calculate_generation_metrics(
                                query_text=q.query_text,
                                generated_answer=response.answer,
                                verification_result=ver_dict,
                                evaluator_provider=models_snapshot["evaluator_provider"],
                                evaluator_model=models_snapshot["evaluator_model"],
                            )

                            result = EvaluationResult(
                                run_id=run.id,
                                question_id=q.id,
                                matching_method=ret_metrics.get("matching_method", "chunk_id"),
                                retrieval_metrics=ret_metrics,
                                faithfulness_metrics=gen_metrics["faithfulness"],
                                answer_relevance_metrics=gen_metrics["answer_relevance"],
                                stage_latencies=stage_latencies,
                                total_latency_ms=stage_latencies["total"],
                                retrieved_chunks_snapshot=retrieved_chunks,
                                generated_answer=response.answer,
                                is_failed=False,
                                error_details={},
                            )
                            self.db.add(result)
                            all_results.append(result)

                        except Exception as ex:
                            logger.error(f"Error evaluating question {q.id}: {str(ex)}")
                            result = EvaluationResult(
                                run_id=run.id,
                                question_id=q.id,
                                matching_method="unknown",
                                retrieval_metrics={},
                                faithfulness_metrics={},
                                answer_relevance_metrics={},
                                stage_latencies={},
                                total_latency_ms=0.0,
                                retrieved_chunks_snapshot=[],
                                generated_answer=None,
                                is_failed=True,
                                error_details={"error": str(ex), "config": config_name},
                            )
                            self.db.add(result)
                            run.failed_questions += 1
                            all_results.append(result)

                    run.completed_questions += 1
                    run.progress_percentage = round((run.completed_questions / total_tasks) * 100, 1)
                    await self.db.commit()

            # 4. Compile Summary Metrics Across Configurations
            valid_results = [r for r in all_results if not r.is_failed]
            summary_metrics = self._compile_summary(valid_results, len(all_results))

            run.status = "COMPLETED"
            run.summary_metrics = summary_metrics
            run.completed_at = datetime.now(timezone.utc)
            await self.db.commit()
            logger.info(f"EvaluationRun {run_id} completed successfully")

        except Exception as top_ex:
            logger.error(f"EvaluationRun {run_id} failed: {str(top_ex)}", exc_info=True)
            run.status = "FAILED"
            run.error_message = str(top_ex)
            await self.db.commit()

    def _compile_summary(self, valid_results: List[EvaluationResult], total_count: int) -> Dict[str, Any]:
        """Compiles aggregate statistics without summing independent means."""
        valid_count = len(valid_results)
        if valid_count == 0:
            return {
                "valid_sample_count": 0,
                "total_sample_count": total_count,
                "sample_report": f"0 valid / {total_count} total",
                "mrr_mean": 0.0,
                "precision": {},
                "recall": {},
                "ndcg": {},
                "faithfulness_mean": 0.0,
                "answer_relevance_mean": 0.0,
                "latency_stats": {},
            }

        mrrs = [r.retrieval_metrics.get("mrr", 0.0) for r in valid_results]
        p1s = [r.retrieval_metrics.get("precision", {}).get("p@1", 0.0) for r in valid_results]
        p5s = [r.retrieval_metrics.get("precision", {}).get("p@5", 0.0) for r in valid_results]
        r5s = [r.retrieval_metrics.get("recall", {}).get("r@5", 0.0) for r in valid_results]
        ndcg5s = [r.retrieval_metrics.get("ndcg", {}).get("ndcg@5", 0.0) for r in valid_results]

        faithfulnesses = [
            r.faithfulness_metrics.get("faithfulness", 1.0)
            for r in valid_results
            if r.faithfulness_metrics.get("faithfulness") is not None
        ]
        relevances = [
            r.answer_relevance_metrics.get("answer_relevance_score", 0.0)
            for r in valid_results
        ]

        total_latencies = [r.total_latency_ms for r in valid_results]

        return {
            "valid_sample_count": valid_count,
            "total_sample_count": total_count,
            "sample_report": f"{valid_count} valid / {total_count} total",
            "mrr_mean": round(sum(mrrs) / valid_count, 4),
            "precision_p1_mean": round(sum(p1s) / valid_count, 4),
            "precision_p5_mean": round(sum(p5s) / valid_count, 4),
            "recall_r5_mean": round(sum(r5s) / valid_count, 4),
            "ndcg_ndcg5_mean": round(sum(ndcg5s) / valid_count, 4),
            "faithfulness_mean": round(sum(faithfulnesses) / max(1, len(faithfulnesses)), 4),
            "answer_relevance_mean": round(sum(relevances) / valid_count, 4),
            "total_latency": compute_latency_stats(total_latencies),
        }
