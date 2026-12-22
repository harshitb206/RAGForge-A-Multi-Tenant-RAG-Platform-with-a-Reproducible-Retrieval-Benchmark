'use client';

import React, { useEffect, useState } from 'react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { AppShell } from '../../components/layout/AppShell';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card } from '../../components/ui/Card';
import { StatCard } from '../../components/ui/StatCard';
import { Badge } from '../../components/ui/Badge';
import { BarChart3, Clock, Cpu, FileText, Search, Zap, ThumbsUp, Key } from 'lucide-react';
import {
  AnalyticsOverview,
  SearchHistoryItem,
  getAnalyticsOverview,
  getSearchHistory,
} from '../../services/platform';

function median(values: number[]): number {
  const s = [...values].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

/** Measured cache saving: median latency of cache hits vs. misses in this workspace. */
function cacheSaving(history: SearchHistoryItem[]): string {
  const hits = history.filter((h) => h.cache_hit).map((h) => h.total_latency_ms);
  const misses = history.filter((h) => !h.cache_hit).map((h) => h.total_latency_ms);
  if (hits.length === 0 || misses.length === 0) {
    return 'Not measured yet';
  }
  const hitMs = median(hits);
  const missMs = median(misses);
  if (missMs <= 0) return 'Not measured yet';
  const pct = Math.max(0, (1 - hitMs / missMs) * 100);
  return `${pct.toFixed(0)}% faster (${hitMs.toFixed(0)} ms vs ${missMs.toFixed(0)} ms)`;
}

export default function AnalyticsPage() {
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [history, setHistory] = useState<SearchHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { activeWorkspace } = useWorkspace();
  const activeWorkspaceId = activeWorkspace?.id ?? null;

  useEffect(() => {
    setWorkspaceId(activeWorkspaceId);
    if (activeWorkspaceId) {
      loadAnalytics(activeWorkspaceId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeWorkspaceId]);

  const loadAnalytics = async (wsId: string) => {
    setLoading(true);
    try {
      const data = await getAnalyticsOverview(wsId);
      setOverview(data);
      // The latency-saving figure is secondary: if history fails, keep the rest of the page.
      try {
        setHistory(await getSearchHistory(wsId, 100));
      } catch {
        setHistory([]);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load analytics');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          title="Analytics & Telemetry"
          description="Real-time workspace telemetry, query volume, cache efficiency, and user feedback metrics (Phase 13)"
        />

        {error && (
          <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-lg text-rose-400 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Total Queries"
            value={overview?.total_queries ?? 0}
            subtitle="Executed RAG queries"
            icon={<Search className="w-5 h-5" />}
          />
          <StatCard
            title="Cache Hit Rate"
            value={`${((overview?.cache_hit_rate ?? 0) * 100).toFixed(1)}%`}
            subtitle={`${overview?.cache_hits ?? 0} hits / ${overview?.cache_misses ?? 0} misses`}
            icon={<Zap className="w-5 h-5" />}
          />
          <StatCard
            title="Indexed Documents"
            value={overview?.total_documents ?? 0}
            subtitle="Active knowledge base files"
            icon={<FileText className="w-5 h-5" />}
          />
          <StatCard
            title="Active API Keys"
            value={overview?.active_api_keys ?? 0}
            subtitle="Live API credentials"
            icon={<Key className="w-5 h-5" />}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-slate-200">Semantic Cache Performance</h3>
              <Badge variant="success">Active</Badge>
            </div>
            <div className="space-y-2 text-sm text-slate-400">
              <div className="flex justify-between py-1 border-b border-slate-800">
                <span>Exact & Semantic Hits</span>
                <span className="font-semibold text-slate-200">{overview?.cache_hits ?? 0}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-800">
                <span>Pipeline Misses</span>
                <span className="font-semibold text-slate-200">{overview?.cache_misses ?? 0}</span>
              </div>
              <div className="flex justify-between py-1">
                <span>Latency Savings</span>
                <span className="font-semibold text-emerald-400">{cacheSaving(history)}</span>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-slate-200">User Answer Feedback</h3>
              <Badge variant="purple">Telemetry</Badge>
            </div>
            <div className="space-y-2 text-sm text-slate-400">
              <div className="flex justify-between py-1 border-b border-slate-800">
                <span>Total Feedback Responses</span>
                <span className="font-semibold text-slate-200">{overview?.total_feedback_count ?? 0}</span>
              </div>
              <div className="flex justify-between py-1">
                <span>Active Conversations</span>
                <span className="font-semibold text-slate-200">{overview?.total_conversations ?? 0}</span>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-slate-200">Platform Isolation</h3>
              <Badge variant="purple">SHA-256 Verified</Badge>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              All queries, caches, API keys, document collections, and benchmark evaluation datasets are strictly scoped by workspace ID and SHA-256 config fingerprinting.
            </p>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}