'use client';

import React, { useEffect, useState } from 'react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { AppShell } from '../../components/layout/AppShell';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Badge } from '../../components/ui/Badge';
import { FolderKanban, Plus, Trash2, FileText, FolderOpen } from 'lucide-react';
import {
  CollectionRead,
  createCollection,
  deleteCollection,
  listCollections,
} from '../../services/platform';

export default function CollectionsPage() {
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [collections, setCollections] = useState<CollectionRead[]>([]);
  const [loading, setLoading] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState<string | null>(null);

    const { activeWorkspace } = useWorkspace();
  const activeWorkspaceId = activeWorkspace?.id ?? null;

  useEffect(() => {
    setWorkspaceId(activeWorkspaceId);
    if (activeWorkspaceId) {
      loadCollections(activeWorkspaceId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeWorkspaceId]);

  const loadCollections = async (wsId: string) => {
    setLoading(true);
    try {
      const data = await listCollections(wsId);
      setCollections(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load collections');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!workspaceId || !name.trim()) return;
    try {
      await createCollection(workspaceId, { name, description });
      setName('');
      setDescription('');
      loadCollections(workspaceId);
    } catch (err: any) {
      setError(err.message || 'Failed to create collection');
    }
  };

  const handleDelete = async (collectionId: string) => {
    if (!workspaceId) return;
    try {
      await deleteCollection(workspaceId, collectionId);
      loadCollections(workspaceId);
    } catch (err: any) {
      setError(err.message || 'Failed to delete collection');
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          title="Document Collections"
          description="Group and isolate documents into logical domain collections for targeted retrieval (Phase 13)"
        />

        {error && (
          <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-lg text-rose-400 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-1 p-6 space-y-4">
            <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
              <Plus className="w-5 h-5 text-sky-400" /> Create Collection
            </h3>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Collection Name</label>
                <Input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Legal Contracts"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Description</label>
                <Input
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Optional description"
                />
              </div>
              <Button type="submit" variant="primary" className="w-full">
                Create Collection
              </Button>
            </form>
          </Card>

          <Card className="lg:col-span-2 p-6">
            <h3 className="text-lg font-semibold text-slate-100 mb-4 flex items-center gap-2">
              <FolderOpen className="w-5 h-5 text-sky-400" /> Active Collections ({collections.length})
            </h3>

            {loading ? (
              <p className="text-slate-400 text-sm">Loading collections...</p>
            ) : collections.length === 0 ? (
              <p className="text-slate-400 text-sm">No collections created yet.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {collections.map((col) => (
                  <div
                    key={col.id}
                    className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between"
                  >
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-semibold text-slate-200">{col.name}</span>
                        <Badge variant="primary">
                          <FileText className="w-3 h-3 inline mr-1" />
                          {col.document_count} docs
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-400 mb-4">
                        {col.description || 'No description'}
                      </p>
                    </div>
                    <div className="flex justify-between items-center text-xs text-slate-500 pt-3 border-t border-slate-800">
                      <span>Created {new Date(col.created_at).toLocaleDateString()}</span>
                      <button
                        onClick={() => handleDelete(col.id)}
                        className="text-rose-400 hover:text-rose-300 transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
