import { fetchApi } from '../lib/api';
import { AdaptiveMetadata, CompressionMetadata, VerificationMetadata } from './rag';

export type RetrievalStrategy = 'dense' | 'bm25' | 'hybrid' | 'adaptive';

export interface CitationResponse {
  id: string;
  message_id: string;
  document_id?: string | null;
  chunk_id?: string | null;
  document_name: string;
  page_number?: number | null;
  chunk_index?: number | null;
  score?: number | null;
  rerank_score?: number | null;
  rerank_rank?: number | null;
  created_at: string;
}

export interface MessageResponse {
  id: string;
  conversation_id: string;
  role: 'USER' | 'ASSISTANT';
  content: string;
  created_at: string;
  retrieval_latency_ms?: number | null;
  reranking_latency_ms?: number | null;
  generation_latency_ms?: number | null;
  total_latency_ms?: number | null;
  llm_provider?: string | null;
  llm_model?: string | null;
  retrieval_strategy?: string | null;
  reranking_enabled?: boolean | null;
  adaptive_enabled?: boolean | null;
  adaptive?: AdaptiveMetadata | null;
  query_analysis_latency_ms?: number | null;
  compression_enabled?: boolean | null;
  compression?: CompressionMetadata | null;
  compression_latency_ms?: number | null;
  verification_enabled?: boolean | null;
  verification?: VerificationMetadata | null;
  verification_latency_ms?: number | null;
  verification_retry_triggered?: boolean | null;
  citations: CitationResponse[];
}

export interface ConversationResponse {
  id: string;
  workspace_id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: MessageResponse[];
}

export interface ConversationListResponse {
  conversations: ConversationResponse[];
  total: number;
}

export interface ChatResponse {
  conversation_id: string;
  user_message: MessageResponse;
  assistant_message: MessageResponse;
}

export const chatService = {
  async createConversation(workspaceId: string, title?: string): Promise<ConversationResponse> {
    return fetchApi<ConversationResponse>('/api/v1/conversations', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId, title }),
    });
  },

  async listConversations(workspaceId: string): Promise<ConversationListResponse> {
    return fetchApi<ConversationListResponse>(`/api/v1/conversations?workspace_id=${workspaceId}`, {
      method: 'GET',
    });
  },

  async getConversation(conversationId: string, workspaceId: string): Promise<ConversationResponse> {
    return fetchApi<ConversationResponse>(`/api/v1/conversations/${conversationId}?workspace_id=${workspaceId}`, {
      method: 'GET',
    });
  },

  async updateConversation(conversationId: string, workspaceId: string, title: string): Promise<ConversationResponse> {
    return fetchApi<ConversationResponse>(`/api/v1/conversations/${conversationId}?workspace_id=${workspaceId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    });
  },

  async deleteConversation(conversationId: string, workspaceId: string): Promise<void> {
    await fetchApi<void>(`/api/v1/conversations/${conversationId}?workspace_id=${workspaceId}`, {
      method: 'DELETE',
    });
  },

  async sendMessage(
    workspaceId: string,
    conversationId: string,
    message: string,
    retrievalStrategy?: RetrievalStrategy,
    rerankingEnabled?: boolean,
    adaptiveEnabled?: boolean,
    compressionEnabled?: boolean,
    verificationEnabled?: boolean
  ): Promise<ChatResponse> {
    return fetchApi<ChatResponse>('/api/v1/chat', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: workspaceId,
        conversation_id: conversationId,
        message,
        retrieval_strategy: retrievalStrategy,
        reranking_enabled: rerankingEnabled,
        adaptive_enabled: adaptiveEnabled,
        compression_enabled: compressionEnabled,
        verification_enabled: verificationEnabled,
      }),
    });
  },
};

