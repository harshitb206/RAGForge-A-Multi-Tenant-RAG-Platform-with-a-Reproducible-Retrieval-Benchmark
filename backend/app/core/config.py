import os
from typing import List, Optional, Union
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # General Settings
    APP_NAME: str = "RAGForge"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "ragforge_dev_secret_key_change_in_production_32bytes_min"

    # Backend Server
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # Auth & JWT Configuration
    JWT_SECRET_KEY: str = "ragforge_dev_secret_key_change_in_production_32bytes_min"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours for dev

    # Database Configuration (PostgreSQL 16)
    POSTGRES_USER: str = "ragforge"
    POSTGRES_PASSWORD: str = "ragforge_dev_pass"
    POSTGRES_DB: str = "ragforge_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = "postgresql+asyncpg://ragforge:ragforge_dev_pass@localhost:5432/ragforge_db"

    @property
    def SYNC_DATABASE_URL(self) -> str:
        return self.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql+psycopg2://").replace("postgresql://", "postgresql+psycopg2://")

    # Database Connection Pooling Configuration
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    DB_POOL_PRE_PING: bool = True

    # Cache & Rate Limiter (Redis 7)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_URL: str = "redis://localhost:6379/0"

    # Rate Limiting Configuration
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120
    RATE_LIMIT_AUTH_PER_MINUTE: int = 15
    RATE_LIMIT_STORAGE_TYPE: str = "redis"

    # Vector Database & File Storage
    CHROMA_PERSIST_DIRECTORY: str = "./chroma_db"
    UPLOAD_STORAGE_DIR: str = "./uploads"

    # Provider Choices
    DEFAULT_LLM_PROVIDER: str = "ollama"
    DEFAULT_EMBEDDING_PROVIDER: str = "sentence_transformers"
    DEFAULT_VECTOR_STORE: str = "chroma"
    DEFAULT_RERANKER: str = "cross_encoder"

    # Model Configuration
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    SENTENCE_TRANSFORMER_MODEL: str = "all-MiniLM-L6-v2"
    # Some embedding models need task prefixes (e.g. e5: "query: " / "passage: ", bge: a query instruction).
    EMBEDDING_QUERY_PREFIX: str = ""
    EMBEDDING_DOCUMENT_PREFIX: str = ""
    EMBEDDING_MAX_SEQ_LENGTH: int = 0  # 0 = model default (MiniLM truncates at 256 tokens)
    CROSS_ENCODER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # RAG & Document Ingestion Defaults
    MAX_UPLOAD_SIZE_MB: int = 25
    DEFAULT_CHUNK_SIZE: int = 800
    DEFAULT_CHUNK_OVERLAP: int = 120
    DEFAULT_TOP_K: int = 10
    RERANK_TOP_N: int = 4

    # Phase 5 RAG & LLM Provider Configuration
    LLM_PROVIDER: str = "mock"  # Options: mock, openai, gemini
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"
    RAG_DEFAULT_TOP_K: int = 5
    RAG_MAX_TOP_K: int = 10
    RAG_MAX_CONTEXT_CHARS: int = 20000

    # Phase 6 Chat Configuration
    CHAT_HISTORY_MAX_MESSAGES: int = 10
    CHAT_MAX_MESSAGE_LENGTH: int = 4000

    # Phase 7 Retrieval Strategy Configuration
    RETRIEVAL_STRATEGY: str = "hybrid"  # Options: dense, bm25, hybrid
    RRF_K: int = 60  # used by multi-query fusion (advanced RAG); hybrid retrieval uses HYBRID_RRF_K
    BM25_TOP_K: int = 10
    HYBRID_DENSE_TOP_K: int = 10
    HYBRID_BM25_TOP_K: int = 10
    # Hybrid defaults below were chosen on BEIR SciFact's train queries and validated on its held-out
    # test queries (python -m bench.sweep; see bench/README.md). They are one dataset's optimum: re-run
    # the sweep on your own data before trusting them. Original behaviour: basic / 0 / 60 / 1.0.
    HYBRID_FETCH_K: int = 100  # candidates per retriever fed to fusion; 0 = max(2 * top_k, HYBRID_DENSE_TOP_K)
    HYBRID_RRF_K: int = 10
    RRF_DENSE_WEIGHT: float = 1.0
    RRF_BM25_WEIGHT: float = 1.5
    BM25_ANALYZER: str = "english"  # Options: basic, english (stop-words + stemming)

    # Phase 8 Reranking Configuration
    RERANKING_ENABLED: bool = False
    RERANKER_PROVIDER: str = "local"  # Options: local, noop
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    RERANKER_CANDIDATES: int = 20
    RERANKER_TOP_K: int = 5
    RERANKER_DEVICE: str = "auto"

    # Phase 9 Adaptive RAG Configuration
    ADAPTIVE_RAG_ENABLED: bool = False
    ADAPTIVE_DEFAULT_STRATEGY: str = "dense"
    ADAPTIVE_DEFAULT_RERANKING_ENABLED: bool = False
    ADAPTIVE_KEYWORD_STRATEGY: str = "bm25"
    ADAPTIVE_SEMANTIC_STRATEGY: str = "dense"
    ADAPTIVE_HYBRID_STRATEGY: str = "hybrid"
    ADAPTIVE_AMBIGUOUS_STRATEGY: str = "hybrid"
    ADAPTIVE_KEYWORD_TOP_K: int = 10
    ADAPTIVE_SEMANTIC_TOP_K: int = 10
    ADAPTIVE_HYBRID_TOP_K: int = 10
    ADAPTIVE_AMBIGUOUS_TOP_K: int = 20
    ADAPTIVE_CONFIDENCE_THRESHOLD: float = 0.60

    # Phase 10 Context Compression Configuration
    CONTEXT_COMPRESSION_ENABLED: bool = False
    CONTEXT_COMPRESSION_PROVIDER: str = "local"  # Options: local, noop
    CONTEXT_COMPRESSION_MAX_CHARS: int = 4000
    CONTEXT_COMPRESSION_MIN_RELEVANCE: float = 0.15
    CONTEXT_COMPRESSION_TOP_SENTENCES: int = 5

    # Phase 10 Answer Verification Configuration
    ANSWER_VERIFICATION_ENABLED: bool = False
    ANSWER_VERIFICATION_PROVIDER: str = "local"  # Options: local, noop
    ANSWER_VERIFICATION_THRESHOLD: float = 0.70
    ANSWER_VERIFICATION_RETRY_ENABLED: bool = False

    # Phase 12 Advanced RAG Configuration
    ADVANCED_RAG_ENABLED: bool = False
    QUERY_REWRITING_ENABLED: bool = False
    QUERY_EXPANSION_ENABLED: bool = False
    QUERY_EXPANSION_COUNT: int = 3
    MULTI_QUERY_ENABLED: bool = False
    MULTI_QUERY_COUNT: int = 3
    HYDE_ENABLED: bool = False
    HYDE_MAX_TOKENS: int = 512
    PARENT_CHILD_ENABLED: bool = False
    CONTEXTUAL_RETRIEVAL_ENABLED: bool = False

    # Phase 13 Premium Platform & Research Operations Configuration
    API_KEY_PREFIX: str = "rf_live_"
    SEMANTIC_CACHE_ENABLED: bool = False
    SEMANTIC_CACHE_THRESHOLD: float = 0.92
    SEMANTIC_CACHE_TTL_SECONDS: int = 3600
    SEMANTIC_CACHE_TOP_K: int = 1
    ANALYTICS_ENABLED: bool = True
    EXPERIMENT_TRACKING_ENABLED: bool = True
    RESEARCH_EVIDENCE_ENABLED: bool = True


    @model_validator(mode="after")
    def _reject_default_secrets_in_production(self) -> "Settings":
        """Refuse to boot in production with the well-known development secrets."""
        if self.ENVIRONMENT.lower() == "production":
            weak = {"SECRET_KEY": self.SECRET_KEY, "JWT_SECRET_KEY": self.JWT_SECRET_KEY}
            bad = [
                name for name, value in weak.items()
                if "change" in value.lower() or "dev_secret" in value.lower() or len(value) < 32
            ]
            if bad:
                raise ValueError(
                    f"Refusing to start in production with default/weak secret(s): {', '.join(bad)}. "
                    "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
                )
        return self


settings = Settings()




