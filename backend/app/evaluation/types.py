from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, Field

# The 9 Standard Preset Benchmark Configurations
PRESET_CONFIGURATIONS: Dict[str, Dict[str, Any]] = {
    "dense": {
        "key": "dense",
        "name": "Dense Retrieval",
        "description": "Baseline dense vector search using SentenceTransformers embeddings.",
        "adaptive_enabled": False,
        "retrieval_strategy": "dense",
        "reranking_enabled": False,
        "compression_enabled": False,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "dense_rerank": {
        "key": "dense_rerank",
        "name": "Dense + Rerank",
        "description": "Dense vector search followed by Cross-Encoder reranking.",
        "adaptive_enabled": False,
        "retrieval_strategy": "dense",
        "reranking_enabled": True,
        "compression_enabled": False,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "bm25": {
        "key": "bm25",
        "name": "BM25 Retrieval",
        "description": "Sparse lexical keyword matching using BM25Okapi.",
        "adaptive_enabled": False,
        "retrieval_strategy": "bm25",
        "reranking_enabled": False,
        "compression_enabled": False,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "bm25_rerank": {
        "key": "bm25_rerank",
        "name": "BM25 + Rerank",
        "description": "BM25 keyword search followed by Cross-Encoder reranking.",
        "adaptive_enabled": False,
        "retrieval_strategy": "bm25",
        "reranking_enabled": True,
        "compression_enabled": False,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "hybrid": {
        "key": "hybrid",
        "name": "Hybrid Retrieval",
        "description": "Reciprocal Rank Fusion (RRF) combining Dense and BM25 search.",
        "adaptive_enabled": False,
        "retrieval_strategy": "hybrid",
        "reranking_enabled": False,
        "compression_enabled": False,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "hybrid_rerank": {
        "key": "hybrid_rerank",
        "name": "Hybrid + Rerank",
        "description": "Hybrid RRF retrieval followed by Cross-Encoder reranking.",
        "adaptive_enabled": False,
        "retrieval_strategy": "hybrid",
        "reranking_enabled": True,
        "compression_enabled": False,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "adaptive": {
        "key": "adaptive",
        "name": "Adaptive RAG",
        "description": "Dynamic query classification and routing layer.",
        "adaptive_enabled": True,
        "retrieval_strategy": "hybrid",
        "reranking_enabled": True,
        "compression_enabled": False,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "adaptive_compression": {
        "key": "adaptive_compression",
        "name": "Adaptive + Compression",
        "description": "Adaptive RAG combined with sentence-level context compression.",
        "adaptive_enabled": True,
        "retrieval_strategy": "hybrid",
        "reranking_enabled": True,
        "compression_enabled": True,
        "verification_enabled": False,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
    "adaptive_compression_verification": {
        "key": "adaptive_compression_verification",
        "name": "Adaptive + Compression + Verification",
        "description": "Full RAGForge pipeline: Adaptive routing, Cross-Encoder, Context Compression, and Answer Verification.",
        "adaptive_enabled": True,
        "retrieval_strategy": "hybrid",
        "reranking_enabled": True,
        "compression_enabled": True,
        "verification_enabled": True,
        "candidate_top_k": 20,
        "final_top_k": 5,
    },
}


class GroundTruthSchema(BaseModel):
    ground_truth_chunk_ids: List[str] = Field(default_factory=list)
    ground_truth_document_ids: List[str] = Field(default_factory=list)
    ground_truth_text_snippets: List[str] = Field(default_factory=list)
    expected_answer: Optional[str] = None
    relevance_grades: Dict[str, float] = Field(default_factory=dict)


class QuestionCreateSchema(BaseModel):
    query_text: str
    expected_query_type: Optional[str] = None
    ground_truth: GroundTruthSchema


class QuestionResponseSchema(BaseModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    query_text: str
    expected_query_type: Optional[str] = None
    created_at: datetime
    ground_truth: Optional[GroundTruthSchema] = None

    class Config:
        from_attributes = True


class DatasetCreateSchema(BaseModel):
    name: str
    description: Optional[str] = None
    questions: List[QuestionCreateSchema] = Field(default_factory=list)


class DatasetResponseSchema(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: Optional[str] = None
    version: int
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    question_count: int = 0

    class Config:
        from_attributes = True


class EvaluationRunConfig(BaseModel):
    preset_keys: List[str] = Field(default_factory=lambda: list(PRESET_CONFIGURATIONS.keys()))
    custom_configs: List[Dict[str, Any]] = Field(default_factory=list)


class EvaluationRunRequest(BaseModel):
    dataset_id: uuid.UUID
    run_name: Optional[str] = None
    preset_keys: Optional[List[str]] = Field(default_factory=lambda: list(PRESET_CONFIGURATIONS.keys()))
    custom_configs: Optional[List[Dict[str, Any]]] = None


class EvaluationRunResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    dataset_id: uuid.UUID
    dataset_version: int
    status: str
    reproducibility_fingerprint: str
    total_questions: int
    completed_questions: int
    failed_questions: int
    progress_percentage: float
    summary_metrics: Dict[str, Any] = Field(default_factory=dict)
    config_snapshot: Dict[str, Any] = Field(default_factory=dict)
    models_snapshot: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class EvaluationSummaryMetrics(BaseModel):
    valid_sample_count: int
    total_sample_count: int
    sample_report: str
    mrr_mean: float
    precision_p1_mean: float
    precision_p5_mean: float
    recall_r5_mean: float
    ndcg_ndcg5_mean: float
    faithfulness_mean: float
    answer_relevance_mean: float
    total_latency: Dict[str, float]



class EvaluationResultResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    question_id: uuid.UUID
    query_text: Optional[str] = None
    matching_method: str
    retrieval_metrics: Dict[str, Any]
    faithfulness_metrics: Dict[str, Any]
    answer_relevance_metrics: Dict[str, Any]
    stage_latencies: Dict[str, Any]
    total_latency_ms: float
    retrieved_chunks_snapshot: List[Dict[str, Any]]
    generated_answer: Optional[str]
    is_failed: bool
    error_details: Dict[str, Any]

    class Config:
        from_attributes = True
