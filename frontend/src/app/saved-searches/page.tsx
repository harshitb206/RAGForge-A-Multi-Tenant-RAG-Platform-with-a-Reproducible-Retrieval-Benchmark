'use client';

import React, { useEffect, useState } from 'react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { AppShell } from '../../components/layout/AppShell';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Bookmark, History, Trash2, Zap } from 'lucide-react';
import {
  SavedSearchRead,
  SearchHistoryItem,
  deleteSavedSearch,
  getSearchHistory,
  listSavedSearches,
} from '../../services/platform';

export default function SavedSearchesPage() {
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [savedSearches, setSavedSearches] = useState<SavedSearchRead[]>([]);
  const [history, setHistory] = useState<SearchHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

   const { activeWorkspace } = useWorkspace();
  const activeWorkspaceId = activeWorkspace?.id ?? null;

  useEffect(() => {
    setWorkspaceId(activeWorkspaceId);
    if (activeWorkspaceId) {
      loadData(activeWorkspaceId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeWorkspaceId]);

  const loadData = async (wsId: string) => {
    setLoading(true);
    try {
      const [saved, hist] = await Promise.all([
        listSavedSearches(wsId),
        getSearchHistory(wsId),
      ]);
      setSavedSearches(saved);
      setHistory(hist);
    } catch (err: any) {
      setError(err.message || 'Failed to load searches');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteSaved = async (id: string) => {
    if (!workspaceId) return;
    try {
      await deleteSavedSearch(workspaceId, id);
      loadData(workspaceId);
    } catch (err: any) {
      setError(err.message || 'Failed to delete saved search');
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          title="Saved Searches & History"
          description="Bookmark complex RAG queries and review historical search logs (Phase 13)"
        />

        {error && (
          <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-lg text-rose-400 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Saved Searches */}
          <Card className="p-6 space-y-4">
            <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
              <Bookmark className="w-5 h-5 text-sky-400" /> Bookmarked Searches ({savedSearches.length})
            </h3>
            {loading ? (
              <p className="text-slate-400 text-sm">Loading...</p>
            ) : savedSearches.length === 0 ? (
              <p className="text-slate-400 text-sm">No saved searches yet.</p>
            ) : (
              <div className="space-y-3">
                {savedSearches.map((s) => (
                  <div
                    key={s.id}
                    className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex items-center justify-between"
                  >
                    <div>
                      <div className="font-semibold text-slate-200">{s.name}</div>
                      <div className="text-xs text-slate-400 font-mono mt-1">"{s.query}"</div>
                      <div className="flex gap-2 mt-2">
                        <Badge variant="primary">{s.retrieval_strategy}</Badge>
                        {s.reranking_enabled && <Badge variant="success">Reranked</Badge>}
                        {s.compression_enabled && <Badge variant="warning">Compressed</Badge>}
                      </div>
                    </div>
                    <button
                      onClick={() => handleDeleteSaved(s.id)}
                      className="text-rose-400 hover:text-rose-300 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* Search History */}
          <Card className="p-6 space-y-4">
            <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
              <History className="w-5 h-5 text-sky-400" /> Search History ({history.length})
            </h3>
            {loading ? (
              <p className="text-slate-400 text-sm">Loading history...</p>
            ) : history.length === 0 ? (
              <p className="text-slate-400 text-sm">No search history recorded.</p>
            ) : (
              <div className="space-y-3 max-h-[500px] overflow-y-auto pr-2">
                {history.map((h) => (
                  <div
                    key={h.id}
                    className="p-3 rounded-xl bg-slate-900/40 border border-slate-800/80 text-xs flex items-center justify-between"
                  >
                    <div className="space-y-1">
                      <div className="font-medium text-slate-300 font-mono">"{h.query}"</div>
                      <div className="text-slate-500 flex items-center gap-2">
                        <span>Strategy: {h.retrieval_strategy}</span> • 
                        <span>Latency: {h.total_latency_ms}ms</span>
                        {h.cache_hit && (
                          <span className="text-emerald-400 font-semibold flex items-center gap-1">
                            <Zap className="w-3 h-3" /> Cache Hit ({h.cache_type})
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="text-slate-500 text-[10px]">
                      {new Date(h.created_at).toLocaleTimeString()}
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
