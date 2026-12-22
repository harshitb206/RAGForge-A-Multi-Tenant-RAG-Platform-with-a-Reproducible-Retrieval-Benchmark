import { fetchApi } from '../lib/api';

export interface Workspace {
  id: string;
  name: string;
  description?: string;
  owner_id: string;
  created_at: string;
  updated_at: string;
  role: 'OWNER' | 'MEMBER';
}

export const workspaceService = {
  async listWorkspaces(): Promise<Workspace[]> {
    return fetchApi<Workspace[]>('/api/v1/workspaces');
  },

  async getWorkspace(id: string): Promise<Workspace> {
    return fetchApi<Workspace>(`/api/v1/workspaces/${id}`);
  },

  async createWorkspace(name: string, description?: string): Promise<Workspace> {
    return fetchApi<Workspace>('/api/v1/workspaces', {
      method: 'POST',
      body: JSON.stringify({ name, description }),
    });
  },

  async updateWorkspace(id: string, name?: string, description?: string): Promise<Workspace> {
    return fetchApi<Workspace>(`/api/v1/workspaces/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ name, description }),
    });
  },

  async deleteWorkspace(id: string): Promise<void> {
    return fetchApi<void>(`/api/v1/workspaces/${id}`, {
      method: 'DELETE',
    });
  },
};
