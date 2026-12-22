'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { AppShell } from '../../components/layout/AppShell';
import { useWorkspace } from '../../context/WorkspaceContext';
import { PageHeader } from '../../components/ui/PageHeader';
import { StatCard } from '../../components/ui/StatCard';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { EmptyState } from '../../components/ui/EmptyState';
import { Modal } from '../../components/ui/Modal';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { Workspace } from '../../services/workspace';
import {
  FileText,
  Layers,
  Search,
  Zap,
  ArrowRight,
  MessageSquare,
  FlaskConical,
  Activity,
  CheckCircle2,
  Clock,
  Plus,
  Trash2,
  Edit3,
} from 'lucide-react';

export default function DashboardPage() {
  const {
    workspaces,
    activeWorkspace,
    selectWorkspaceById,
    updateWorkspace,
    deleteWorkspace,
    isLoadingWorkspaces,
  } = useWorkspace();

  // Edit Modal State
  const [editingWs, setEditingWs] = useState<Workspace | null>(null);
  const [editName, setEditName] = useState('');
  const [editDesc, setEditDesc] = useState('');
  const [updating, setUpdating] = useState(false);
  const [error, setError] = useState('');

  const handleUpdateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingWs) return;

    setUpdating(true);
    setError('');

    try {
      await updateWorkspace(editingWs.id, editName, editDesc);
      setEditingWs(null);
    } catch (err: any) {
      setError(err.message || 'Failed to update workspace.');
    } finally {
      setUpdating(false);
    }
  };

  const handleDeleteWorkspace = async (id: string, name: string) => {
    if (!confirm(`Are you sure you want to delete workspace "${name}"?`)) return;

    try {
      await deleteWorkspace(id);
    } catch (err: any) {
      setError(err.message || 'Failed to delete workspace.');
    }
  };

  const pipelineSteps = [
    { name: 'Documents', phase: 'Phase 4', status: 'Planned' },
    { name: 'Chunking', phase: 'Phase 4', status: 'Planned' },
    { name: 'Embeddings', phase: 'Phase 5', status: 'Planned' },
    { name: 'Retrieval', phase: 'Phase 5', status: 'Planned' },
    { name: 'Reranking', phase: 'Phase 8', status: 'Planned' },
    { name: 'Generation', phase: 'Phase 5', status: 'Planned' },
    { name: 'Validation', phase: 'Phase 10', status: 'Planned' },
  ];

  const strategies = [
    {
      name: 'Baseline RAG',
      tag: 'Invariant Control',
      desc: 'Dense vector search with static Top-K context assembly.',
      phase: 'Phase 5',
    },
    {
      name: 'Hybrid Retrieval',
      tag: 'Keyword + Vector',
      desc: 'Reciprocal Rank Fusion (RRF) combining BM25 & dense embeddings.',
      phase: 'Phase 7',
    },
    {
      name: 'Reranked RAG',
      tag: 'Cross-Encoder',
      desc: 'Precision reranking with dynamic score thresholding.',
      phase: 'Phase 8',
    },
    {
      name: 'Adaptive RAG',
      tag: 'Research Routing',
      desc: 'Query complexity router with context compression & verification.',
      phase: 'Phase 9',
    },
  ];

  return (
    <AppShell>
      {/* Header */}
      <PageHeader
        title="Dashboard"
        description="Overview of your active RAG workspace, statistics, and pipeline state."
        activeWorkspaceName={activeWorkspace?.name}
      />

      {error && (
        <div className="mb-6 rounded-2xl bg-rose-500/10 p-4 border border-rose-500/20 text-sm text-rose-400">
          {error}
        </div>
      )}

      {/* 1. Statistics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6 mb-8">
        <StatCard
          title="Documents"
          value={0}
          subtitle="No documents ingested"
          icon={<FileText className="w-5 h-5" />}
          badgeText="Phase 4"
        />
        <StatCard
          title="Chunks"
          value={0}
          subtitle="Awaiting ingestion"
          icon={<Layers className="w-5 h-5" />}
          badgeText="Phase 4"
        />
        <StatCard
          title="Queries"
          value={0}
          subtitle="Baseline RAG queries"
          icon={<Search className="w-5 h-5" />}
          badgeText="Phase 5"
        />
        <StatCard
          title="Search Latency"
          value="<1s"
          subtitle="Vector retrieval & generation"
          icon={<Zap className="w-5 h-5" />}
          badgeText="Phase 5"
        />
      </div>

      {/* 2. RAG Pipeline & Retrieval Strategy Visualizations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Pipeline Status */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>RAG Pipeline Architecture</CardTitle>
              <Badge variant="outline">Config: Not Configured</Badge>
            </div>
            <CardDescription>
              Modular execution flow designed for end-to-end document question answering.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3 py-2">
              {pipelineSteps.map((step, idx) => (
                <div
                  key={step.name}
                  className="flex items-center justify-between p-3 rounded-xl bg-slate-950/60 border border-slate-800/80"
                >
                  <div className="flex items-center gap-3">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-[11px] font-mono font-bold text-slate-400">
                      0{idx + 1}
                    </span>
                    <span className="text-sm font-semibold text-slate-200">{step.name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] text-slate-500 font-mono">{step.phase}</span>
                    <Badge variant="outline" size="sm">
                      {step.status}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Retrieval Strategy Spectrum */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Retrieval Strategy Spectrum</CardTitle>
              <Badge variant="purple">Current: Not Configured</Badge>
            </div>
            <CardDescription>
              Spectrum of retrieval algorithms evaluated by the adaptive router engine.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3 py-1">
              {strategies.map((strat) => (
                <div
                  key={strat.name}
                  className="p-3.5 rounded-xl bg-slate-950/60 border border-slate-800/80 space-y-1"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-sky-400">{strat.name}</span>
                      <Badge variant="primary" size="sm">
                        {strat.tag}
                      </Badge>
                    </div>
                    <span className="text-[10px] font-mono text-slate-500">{strat.phase}</span>
                  </div>
                  <p className="text-xs text-slate-400 leading-relaxed">{strat.desc}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 3. Quick Actions */}
      <div className="mb-8">
        <h2 className="text-lg font-bold text-slate-100 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <Link href="/documents" className="block group">
            <Card hoverable className="h-full">
              <div className="flex items-center justify-between mb-3">
                <div className="p-2.5 rounded-xl bg-sky-500/10 text-sky-400 border border-sky-500/20">
                  <FileText className="w-5 h-5" />
                </div>
                <Badge variant="outline" size="sm">
                  Coming in Phase 4
                </Badge>
              </div>
              <h4 className="text-base font-bold text-slate-100 group-hover:text-sky-300 transition-colors">
                Upload Documents
              </h4>
              <p className="text-xs text-slate-400 mt-1 mb-4">
                Ingest PDFs, DOCX, and Markdown files into knowledge base.
              </p>
              <div className="flex items-center gap-1 text-xs font-semibold text-sky-400 group-hover:translate-x-1 transition-transform">
                <span>View Knowledge Base</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </Card>
          </Link>

          <Link href="/search" className="block group">
            <Card hoverable className="h-full">
              <div className="flex items-center justify-between mb-3">
                <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                  <Search className="w-5 h-5" />
                </div>
                <Badge variant="outline" size="sm">
                  Coming in Phase 7
                </Badge>
              </div>
              <h4 className="text-base font-bold text-slate-100 group-hover:text-indigo-300 transition-colors">
                Start Search
              </h4>
              <p className="text-xs text-slate-400 mt-1 mb-4">
                Execute hybrid vector & BM25 retrieval queries.
              </p>
              <div className="flex items-center gap-1 text-xs font-semibold text-indigo-400 group-hover:translate-x-1 transition-transform">
                <span>Explore Search</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </Card>
          </Link>

          <Link href="/chat" className="block group">
            <Card hoverable className="h-full">
              <div className="flex items-center justify-between mb-3">
                <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  <MessageSquare className="w-5 h-5" />
                </div>
                <Badge variant="success" size="sm">
                  Phase 6 Active
                </Badge>

              </div>
              <h4 className="text-base font-bold text-slate-100 group-hover:text-emerald-300 transition-colors">
                Open Chat
              </h4>
              <p className="text-xs text-slate-400 mt-1 mb-4">
                Conversational RAG interface with citation extraction.
              </p>
              <div className="flex items-center gap-1 text-xs font-semibold text-emerald-400 group-hover:translate-x-1 transition-transform">
                <span>Open Interface</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </Card>
          </Link>

          <Link href="/evaluation" className="block group">
            <Card hoverable className="h-full">
              <div className="flex items-center justify-between mb-3">
                <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
                  <FlaskConical className="w-5 h-5" />
                </div>
                <Badge variant="outline" size="sm">
                  Coming in Phase 11
                </Badge>
              </div>
              <h4 className="text-base font-bold text-slate-100 group-hover:text-amber-300 transition-colors">
                Run Evaluation
              </h4>
              <p className="text-xs text-slate-400 mt-1 mb-4">
                Benchmark precision, recall, latency, tokens, and cost.
              </p>
              <div className="flex items-center gap-1 text-xs font-semibold text-amber-400 group-hover:translate-x-1 transition-transform">
                <span>Open Benchmark Lab</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
            </Card>
          </Link>
        </div>
      </div>

      {/* 4. Recent Activity & Workspace Management */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Activity Feed */}
        <Card className="lg:col-span-1">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Recent Activity</CardTitle>
              <Activity className="w-4 h-4 text-slate-500" />
            </div>
            <CardDescription>Log of ingestion, search, and evaluation events.</CardDescription>
          </CardHeader>
          <CardContent>
            <EmptyState
              icon={<Clock className="w-6 h-6" />}
              title="No activity yet"
              description="Your document ingestion, searches, chats, and evaluations will appear here."
              badge="Event Stream"
            />
          </CardContent>
        </Card>

        {/* Workspaces Management */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Workspaces Management</CardTitle>
                <CardDescription>
                  Switch between or manage your accessible workspaces.
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            {isLoadingWorkspaces ? (
              <div className="py-8 text-center text-xs text-slate-500">Loading workspaces...</div>
            ) : workspaces.length === 0 ? (
              <div className="text-center py-6">
                <p className="text-xs text-slate-400 mb-3">No workspaces found.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {workspaces.map((ws) => {
                  const isActive = activeWorkspace?.id === ws.id;
                  return (
                    <div
                      key={ws.id}
                      className={`p-4 rounded-xl border transition-all ${
                        isActive
                          ? 'bg-sky-500/10 border-sky-500/40 shadow-lg shadow-sky-500/5'
                          : 'bg-slate-950/60 border-slate-800/80 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-start justify-between mb-2">
                        <Badge variant={ws.role === 'OWNER' ? 'primary' : 'default'} size="sm">
                          {ws.role}
                        </Badge>
                        {isActive && (
                          <Badge variant="success" size="sm">
                            Active
                          </Badge>
                        )}
                      </div>

                      <h4 className="text-base font-bold text-slate-100 mb-1">{ws.name}</h4>
                      <p className="text-xs text-slate-400 line-clamp-2 min-h-[32px] mb-4">
                        {ws.description || 'No description provided.'}
                      </p>

                      <div className="flex items-center justify-between pt-3 border-t border-slate-800/80 text-xs">
                        <button
                          onClick={() => selectWorkspaceById(ws.id)}
                          disabled={isActive}
                          className={`font-semibold text-xs transition-colors ${
                            isActive
                              ? 'text-sky-400 cursor-default'
                              : 'text-slate-300 hover:text-white'
                          }`}
                        >
                          {isActive ? 'Currently Active' : 'Switch Workspace'}
                        </button>

                        {ws.role === 'OWNER' && (
                          <div className="flex items-center gap-2">
                            <button
                              onClick={() => {
                                setEditingWs(ws);
                                setEditName(ws.name);
                                setEditDesc(ws.description || '');
                              }}
                              className="text-slate-400 hover:text-sky-400 p-1 transition-colors"
                              title="Edit Workspace"
                            >
                              <Edit3 className="w-3.5 h-3.5" />
                            </button>
                            <button
                              onClick={() => handleDeleteWorkspace(ws.id, ws.name)}
                              className="text-slate-400 hover:text-rose-400 p-1 transition-colors"
                              title="Delete Workspace"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Edit Workspace Modal */}
      <Modal
        isOpen={!!editingWs}
        onClose={() => setEditingWs(null)}
        title="Edit Workspace"
        description="Update workspace details. Only workspace owners can edit."
      >
        <form onSubmit={handleUpdateWorkspace} className="space-y-4">
          <Input
            label="Workspace Name"
            required
            value={editName}
            onChange={(e) => setEditName(e.target.value)}
          />

          <div className="space-y-1.5">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
              Description
            </label>
            <textarea
              rows={3}
              value={editDesc}
              onChange={(e) => setEditDesc(e.target.value)}
              className="w-full rounded-xl border border-slate-800 bg-slate-950/80 px-4 py-2.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button
              type="button"
              variant="ghost"
              onClick={() => setEditingWs(null)}
            >
              Cancel
            </Button>
            <Button type="submit" isLoading={updating}>
              Save Changes
            </Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
