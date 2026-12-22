import { fetchApi } from '../lib/api';

export type RetrievalStrategy = 'dense' | 'bm25' | 'hybrid' | 'adaptive';

export interface AdaptiveMetadata {
  query_type: string;
  confidence: number;
  selected_strategy: string;
  reason: string;
  candidate_top_k: number;
  final_top_k: number;
  signals?: string[];
}

export interface CompressionMetadata {
  original_chunk_count: number;
  compressed_chunk_count: number;
  original_sentence_count: number;
  extracted_sentence_count: number;
  compression_ratio: number;
  method: string;
}

export interface ClaimVerificationDetail {
  claim: string;
  status: 'SUPPORTED' | 'PARTIALLY_SUPPORTED' | 'UNSUPPORTED';
  supported_by_chunk_ids: string[];
  confidence: number;
  reasoning: string;
}

export interface VerificationMetadata {
  status: 'VERIFIED' | 'PARTIALLY_VERIFIED' | 'UNSUPPORTED';
  verdict: string;
  total_claims: number;
  supported_claims: number;
  partially_supported_claims: number;
  unsupported_claims: number;
  grounding_score: number;
  details: ClaimVerificationDetail[];
}

export interface AdvancedRAGConfig {
  enabled?: boolean;
  query_rewriting?: boolean;
  query_expansion?: boolean;
  query_expansion_count?: number;
  multi_query?: boolean;
  multi_query_count?: number;
  hyde?: boolean;
  parent_child?: boolean;
  contextual_retrieval?: boolean;
}

export interface AdvancedRAGMetadata {
  enabled: boolean;
  query_rewriting_enabled?: boolean;
  original_query?: string | null;
  rewritten_query?: string | null;
  query_rewriting_latency_ms?: number;
  query_expansion_enabled?: boolean;
  expanded_queries?: string[];
  query_expansion_latency_ms?: number;
  multi_query_enabled?: boolean;
  multi_queries?: string[];
  multi_query_count?: number;
  multi_query_latency_ms?: number;
  hyde_enabled?: boolean;
  hyde_document?: string | null;
  hyde_document_length?: number;
  hyde_latency_ms?: number;
  parent_child_enabled?: boolean;
  parent_chunks_reconstructed?: number;
  total_parent_context_chars?: number;
  contextual_retrieval_enabled?: boolean;
  contextual_chunks_retrieved?: number;
  transformation_latency_ms?: number;
}

export interface RAGQueryRequest {
  workspace_id: string;
  query: string;
  top_k?: number;
  retrieval_strategy?: RetrievalStrategy;
  reranking_enabled?: boolean;
  adaptive_enabled?: boolean;
  compression_enabled?: boolean;
  verification_enabled?: boolean;
  advanced_rag?: AdvancedRAGConfig;
}

export interface SourceMetadata {
  document_id: string;
  document_name: string;
  chunk_id?: string;
  chunk_index: number;
  page_number: number;
  score: number;
  retrieval_strategy?: string;
  rerank_score?: number | null;
  rerank_rank?: number | null;
}

export interface RetrievalMetrics {
  top_k: number;
  returned_chunks: number;
  retrieval_latency_ms: number;
  retrieval_strategy?: string;
  reranking_enabled?: boolean;
  reranker_provider?: string | null;
  reranker_model?: string | null;
  reranking_latency_ms?: number;
  candidate_chunks?: number;
  reranked_chunks?: number;
  adaptive_enabled?: boolean;
  adaptive?: AdaptiveMetadata | null;
  query_analysis_latency_ms?: number;
  compression_enabled?: boolean;
  compression?: CompressionMetadata | null;
  compression_latency_ms?: number;
  verification_enabled?: boolean;
  verification?: VerificationMetadata | null;
  verification_latency_ms?: number;
  verification_retry_triggered?: boolean;
  advanced_enabled?: boolean;
  advanced?: AdvancedRAGMetadata | null;
  transformation_latency_ms?: number;
}

export interface GenerationMetrics {
  provider: string;
  model: string;
  generation_latency_ms: number;
}

export interface RAGQueryResponse {
  answer: string;
  sources: SourceMetadata[];
  retrieval: RetrievalMetrics;
  generation: GenerationMetrics;
  total_latency_ms: number;
  retrieval_strategy?: string;
  reranking_enabled?: boolean;
  reranking_latency_ms?: number;
  adaptive_enabled?: boolean;
  adaptive?: AdaptiveMetadata | null;
  query_analysis_latency_ms?: number;
  compression_enabled?: boolean;
  compression?: CompressionMetadata | null;
  compression_latency_ms?: number;
  verification_enabled?: boolean;
  verification?: VerificationMetadata | null;
  verification_latency_ms?: number;
  verification_retry_triggered?: boolean;
  advanced_enabled?: boolean;
  advanced?: AdvancedRAGMetadata | null;
}

export const ragService = {
  async query(request: RAGQueryRequest): Promise<RAGQueryResponse> {
    return fetchApi<RAGQueryResponse>('/api/v1/rag/query', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },
};

