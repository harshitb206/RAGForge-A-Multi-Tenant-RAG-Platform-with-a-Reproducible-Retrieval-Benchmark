'use client';

import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { useAuth } from './AuthContext';
import { Workspace, workspaceService } from '../services/workspace';

interface WorkspaceContextType {
  workspaces: Workspace[];
  activeWorkspace: Workspace | null;
  isLoadingWorkspaces: boolean;
  error: string | null;
  setActiveWorkspace: (workspace: Workspace | null) => void;
  selectWorkspaceById: (id: string) => void;
  refreshWorkspaces: () => Promise<Workspace[]>;
  createWorkspace: (name: string, description?: string) => Promise<Workspace>;
  updateWorkspace: (id: string, name?: string, description?: string) => Promise<Workspace>;
  deleteWorkspace: (id: string) => Promise<void>;
}

const WorkspaceContext = createContext<WorkspaceContextType | undefined>(undefined);

const STORAGE_KEY = 'ragforge_active_workspace_id';

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeWorkspace, setActiveWorkspaceState] = useState<Workspace | null>(null);
  const [isLoadingWorkspaces, setIsLoadingWorkspaces] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const setActiveWorkspace = useCallback((ws: Workspace | null) => {
    setActiveWorkspaceState(ws);
    if (ws) {
      localStorage.setItem(STORAGE_KEY, ws.id);
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  const refreshWorkspaces = useCallback(async (): Promise<Workspace[]> => {
    if (!user) {
      setWorkspaces([]);
      setActiveWorkspaceState(null);
      return [];
    }

    setIsLoadingWorkspaces(true);
    setError(null);
    try {
      const list = await workspaceService.listWorkspaces();
      setWorkspaces(list);

      const savedId = localStorage.getItem(STORAGE_KEY);
      let selected: Workspace | null = null;

      if (savedId) {
        selected = list.find((w) => w.id === savedId) || null;
      }

      if (!selected && list.length > 0) {
        selected = list[0];
      }

      setActiveWorkspaceState(selected);
      if (selected) {
        localStorage.setItem(STORAGE_KEY, selected.id);
      } else {
        localStorage.removeItem(STORAGE_KEY);
      }

      return list;
    } catch (err: any) {
      const msg = err.message || 'Failed to load workspaces';
      setError(msg);
      return [];
    } finally {
      setIsLoadingWorkspaces(false);
    }
  }, [user]);

  useEffect(() => {
    if (user) {
      refreshWorkspaces();
    } else {
      setWorkspaces([]);
      setActiveWorkspaceState(null);
      setIsLoadingWorkspaces(false);
    }
  }, [user, refreshWorkspaces]);

  const selectWorkspaceById = useCallback(
    (id: string) => {
      const found = workspaces.find((w) => w.id === id);
      if (found) {
        setActiveWorkspace(found);
      }
    },
    [workspaces, setActiveWorkspace]
  );

  const createWorkspace = async (name: string, description?: string): Promise<Workspace> => {
    const newWs = await workspaceService.createWorkspace(name, description);
    const updatedList = await refreshWorkspaces();
    const created = updatedList.find((w) => w.id === newWs.id) || newWs;
    setActiveWorkspace(created);
    return created;
  };

  const updateWorkspace = async (
    id: string,
    name?: string,
    description?: string
  ): Promise<Workspace> => {
    const updated = await workspaceService.updateWorkspace(id, name, description);
    const updatedList = await refreshWorkspaces();
    if (activeWorkspace?.id === id) {
      const refreshedActive = updatedList.find((w) => w.id === id) || updated;
      setActiveWorkspace(refreshedActive);
    }
    return updated;
  };

  const deleteWorkspace = async (id: string): Promise<void> => {
    await workspaceService.deleteWorkspace(id);
    const updatedList = await refreshWorkspaces();
    if (activeWorkspace?.id === id) {
      const nextActive = updatedList.length > 0 ? updatedList[0] : null;
      setActiveWorkspace(nextActive);
    }
  };

  return (
    <WorkspaceContext.Provider
      value={{
        workspaces,
        activeWorkspace,
        isLoadingWorkspaces,
        error,
        setActiveWorkspace,
        selectWorkspaceById,
        refreshWorkspaces,
        createWorkspace,
        updateWorkspace,
        deleteWorkspace,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  const context = useContext(WorkspaceContext);
  if (!context) {
    throw new Error('useWorkspace must be used within a WorkspaceProvider');
  }
  return context;
}
