import { fetchApi } from '../lib/api';

// --- API Keys ---
export interface APIKeyRead {
  id: string;
  name: string;
  key_prefix: string;
  is_revoked: boolean;
  last_used_at: string | null;
  created_at: string;
}

export interface APIKeyCreateResponse extends APIKeyRead {
  key: string; // Plaintext key shown ONLY once
}

export async function createApiKey(name: string): Promise<APIKeyCreateResponse> {
  return fetchApi<APIKeyCreateResponse>('/api/v1/api-keys', {
    method: 'POST',
    body: JSON.stringify({ name }),
  });
}

export async function listApiKeys(): Promise<APIKeyRead[]> {
  return fetchApi<APIKeyRead[]>('/api/v1/api-keys');
}

export async function revokeApiKey(keyId: string): Promise<void> {
  await fetchApi(`/api/v1/api-keys/${keyId}`, { method: 'DELETE' });
}

// --- Collections ---
export interface CollectionRead {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  document_count: number;
  created_at: string;
  updated_at: string;
}

export async function createCollection(
  workspaceId: string,
  data: { name: string; description?: string }
): Promise<CollectionRead> {
  return fetchApi<CollectionRead>(`/api/v1/workspaces/${workspaceId}/collections`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function listCollections(workspaceId: string): Promise<CollectionRead[]> {
  return fetchApi<CollectionRead[]>(`/api/v1/workspaces/${workspaceId}/collections`);
}

export async function getCollection(
  workspaceId: string,
  collectionId: string
): Promise<CollectionRead> {
  return fetchApi<CollectionRead>(
    `/api/v1/workspaces/${workspaceId}/collections/${collectionId}`
  );
}

export async function deleteCollection(
  workspaceId: string,
  collectionId: string
): Promise<void> {
  await fetchApi(`/api/v1/workspaces/${workspaceId}/collections/${collectionId}`, {
    method: 'DELETE',
  });
}

export async function assignDocumentsToCollection(
  workspaceId: string,
  collectionId: string,
  documentIds: string[]
): Promise<void> {
  await fetchApi(
    `/api/v1/workspaces/${workspaceId}/collections/${collectionId}/documents`,
    {
      method: 'POST',
      body: JSON.stringify({ document_ids: documentIds }),
    }
  );
}

// --- Saved Searches ---
export interface SavedSearchRead {
  id: string;
  workspace_id: string;
  name: string;
  query: string;
  retrieval_strategy: string;
  reranking_enabled: boolean;
  compression_enabled: boolean;
  verification_enabled: boolean;
  advanced_rag_config: Record<string, any> | null;
  collection_id: string | null;
  created_at: string;
}

export async function createSavedSearch(
  workspaceId: string,
  data: {
    name: string;
    query: string;
    retrieval_strategy?: string;
    reranking_enabled?: boolean;
    compression_enabled?: boolean;
    verification_enabled?: boolean;
    advanced_rag_config?: Record<string, any>;
    collection_id?: string;
  }
): Promise<SavedSearchRead> {
  return fetchApi<SavedSearchRead>(`/api/v1/workspaces/${workspaceId}/saved-searches`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function listSavedSearches(workspaceId: string): Promise<SavedSearchRead[]> {
  return fetchApi<SavedSearchRead[]>(`/api/v1/workspaces/${workspaceId}/saved-searches`);
}

export async function deleteSavedSearch(
  workspaceId: string,
  savedSearchId: string
): Promise<void> {
  await fetchApi(`/api/v1/workspaces/${workspaceId}/saved-searches/${savedSearchId}`, {
    method: 'DELETE',
  });
}

// --- Search History ---
export interface SearchHistoryItem {
  id: string;
  workspace_id: string;
  user_id: string;
  query: string;
  retrieval_strategy: string;
  reranking_enabled: boolean;
  total_latency_ms: number;
  retrieved_chunks: number;
  cache_hit: boolean;
  cache_type: string | null;
  created_at: string;
}

export async function getSearchHistory(
  workspaceId: string,
  limit: number = 20,
  offset: number = 0
): Promise<SearchHistoryItem[]> {
  return fetchApi<SearchHistoryItem[]>(
    `/api/v1/workspaces/${workspaceId}/search-history?limit=${limit}&offset=${offset}`
  );
}

// --- Feedback ---
export interface FeedbackRead {
  id: string;
  workspace_id: string;
  rating: string;
  feedback_text: string | null;
  reason: string | null;
  created_at: string;
}

export async function submitFeedback(
  workspaceId: string,
  data: {
    rating: string;
    feedback_text?: string;
    reason?: string;
    query_log_id?: string;
    conversation_id?: string;
    message_id?: string;
  }
): Promise<FeedbackRead> {
  return fetchApi<FeedbackRead>(`/api/v1/workspaces/${workspaceId}/feedback`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function listFeedback(workspaceId: string): Promise<FeedbackRead[]> {
  return fetchApi<FeedbackRead[]>(`/api/v1/workspaces/${workspaceId}/feedback`);
}

// --- Experiments ---
export interface ExperimentRunRead {
  id: string;
  experiment_id: string;
  evaluation_run_id: string | null;
  configuration: Record<string, any>;
  parameters: Record<string, any>;
  model_versions: Record<string, any>;
  metrics: Record<string, any>;
  reproducibility_fingerprint: string;
  status: string;
  started_at: string;
  completed_at: string | null;
}

export interface ExperimentRead {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  hypothesis: string | null;
  dataset_id: string;
  status: string;
  created_at: string;
  completed_at: string | null;
  runs: ExperimentRunRead[];
}

export async function createExperiment(
  workspaceId: string,
  data: { name: string; description?: string; hypothesis?: string; dataset_id: string }
): Promise<ExperimentRead> {
  return fetchApi<ExperimentRead>(`/api/v1/workspaces/${workspaceId}/experiments`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function listExperiments(workspaceId: string): Promise<ExperimentRead[]> {
  return fetchApi<ExperimentRead[]>(`/api/v1/workspaces/${workspaceId}/experiments`);
}

export async function getExperiment(
  workspaceId: string,
  experimentId: string
): Promise<ExperimentRead> {
  return fetchApi<ExperimentRead>(
    `/api/v1/workspaces/${workspaceId}/experiments/${experimentId}`
  );
}

export async function runExperiment(
  workspaceId: string,
  experimentId: string,
  data: { config_name?: string; override_config?: Record<string, any> } = {}
): Promise<ExperimentRunRead> {
  return fetchApi<ExperimentRunRead>(
    `/api/v1/workspaces/${workspaceId}/experiments/${experimentId}/run`,
    {
      method: 'POST',
      body: JSON.stringify(data),
    }
  );
}

// --- Research Operations ---
export interface ResearchEvidenceRead {
  id: string;
  workspace_id: string;
  title: string;
  research_question: string | null;
  experiment_id: string | null;
  dataset_id: string | null;
  dataset_version: number | null;
  dataset_fingerprint: string | null;
  configuration: Record<string, any>;
  metrics: Record<string, any>;
  observation: string | null;
  limitation: string | null;
  notes: string | null;
  created_at: string;
}

export async function createEvidence(
  workspaceId: string,
  data: Partial<ResearchEvidenceRead>
): Promise<ResearchEvidenceRead> {
  return fetchApi<ResearchEvidenceRead>(`/api/v1/workspaces/${workspaceId}/research/evidence`, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function listEvidence(workspaceId: string): Promise<ResearchEvidenceRead[]> {
  return fetchApi<ResearchEvidenceRead[]>(`/api/v1/workspaces/${workspaceId}/research/evidence`);
}

// --- Analytics ---
export interface AnalyticsOverview {
  total_queries: number;
  total_documents: number;
  total_conversations: number;
  total_users: number;
  active_api_keys: number;
  total_feedback_count: number;
  cache_hits: number;
  cache_misses: number;
  cache_hit_rate: number;
}

export async function getAnalyticsOverview(workspaceId: string): Promise<AnalyticsOverview> {
  return fetchApi<AnalyticsOverview>(`/api/v1/workspaces/${workspaceId}/analytics/overview`);
}
