import { fetchApi } from '../lib/api';

export interface ChunkSummary {
  id: string;
  chunk_index: number;
  character_count: number;
  token_count?: number;
  page_number?: number;
  content: string;
  metadata_json?: Record<string, any>;
}

export interface DocumentItem {
  id: string;
  workspace_id: string;
  uploaded_by: string;
  filename: string;
  original_filename: string;
  file_type: 'PDF' | 'DOCX' | 'TXT' | 'MD';
  mime_type: string;
  file_size: number;
  status: 'UPLOADED' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
  error_message?: string;
  page_count?: number;
  character_count?: number;
  chunk_count?: number;
  created_at: string;
  updated_at: string;
  processed_at?: string;
}

export interface DocumentDetail extends DocumentItem {
  chunks: ChunkSummary[];
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const documentService = {
  async uploadDocument(workspaceId: string, file: File): Promise<DocumentItem> {
    const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
    const formData = new FormData();
    formData.append('workspace_id', workspaceId);
    formData.append('file', file);

    const headers: Record<string, string> = {};
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}/api/v1/documents`, {
      method: 'POST',
      headers,
      body: formData,
      credentials: 'include',
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      const errorMsg = data.detail || data.message || 'Failed to upload document';
      throw new Error(errorMsg);
    }

    return data as DocumentItem;
  },

  async listDocuments(workspaceId: string): Promise<DocumentItem[]> {
    return fetchApi<DocumentItem[]>(`/api/v1/documents?workspace_id=${workspaceId}`);
  },

  async getDocumentDetail(documentId: string, workspaceId: string): Promise<DocumentDetail> {
    return fetchApi<DocumentDetail>(
      `/api/v1/documents/${documentId}?workspace_id=${workspaceId}`
    );
  },

  async deleteDocument(documentId: string, workspaceId: string): Promise<void> {
    return fetchApi<void>(
      `/api/v1/documents/${documentId}?workspace_id=${workspaceId}`,
      { method: 'DELETE' }
    );
  },

  async reprocessDocument(documentId: string, workspaceId: string): Promise<DocumentItem> {
    return fetchApi<DocumentItem>(
      `/api/v1/documents/${documentId}/reprocess?workspace_id=${workspaceId}`,
      { method: 'POST' }
    );
  },
};
