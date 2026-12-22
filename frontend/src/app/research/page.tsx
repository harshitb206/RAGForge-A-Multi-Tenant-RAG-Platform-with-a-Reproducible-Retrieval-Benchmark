'use client';

import React, { useEffect, useState } from 'react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { AppShell } from '../../components/layout/AppShell';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Badge } from '../../components/ui/Badge';
import { BookOpen, Download, Plus, ShieldCheck } from 'lucide-react';
import {
  ResearchEvidenceRead,
  createEvidence,
  listEvidence,
} from '../../services/platform';

export default function ResearchPage() {
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [evidenceList, setEvidenceList] = useState<ResearchEvidenceRead[]>([]);
  const [loading, setLoading] = useState(false);
  const [title, setTitle] = useState('');
  const [question, setQuestion] = useState('');
  const [observation, setObservation] = useState('');
  const [error, setError] = useState<string | null>(null);

    const { activeWorkspace } = useWorkspace();
  const activeWorkspaceId = activeWorkspace?.id ?? null;

  useEffect(() => {
    setWorkspaceId(activeWorkspaceId);
    if (activeWorkspaceId) {
      loadEvidence(activeWorkspaceId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeWorkspaceId]);

  const loadEvidence = async (wsId: string) => {
    setLoading(true);
    try {
      const data = await listEvidence(wsId);
      setEvidenceList(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load research evidence');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!workspaceId || !title.trim()) return;
    try {
      await createEvidence(workspaceId, {
        title,
        research_question: question,
        observation,
        configuration: { strategy: 'hybrid' },
        metrics: { recall_at_5: 0.85 },
      });
      setTitle('');
      setQuestion('');
      setObservation('');
      loadEvidence(workspaceId);
    } catch (err: any) {
      setError(err.message || 'Failed to log evidence');
    }
  };

  const handleExport = (evidenceId: string, format: 'json' | 'csv') => {
    if (!workspaceId) return;
    const url = `/api/v1/workspaces/${workspaceId}/research/evidence/${evidenceId}/export?format=${format}`;
    window.open(url, '_blank');
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          title="Research Evidence Log"
          description="Auditable evidence tracking, dataset fingerprinting, and exportable observations (Phase 13)"
        />

        {error && (
          <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-lg text-rose-400 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-1 p-6 space-y-4">
            <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
              <Plus className="w-5 h-5 text-sky-400" /> Log Research Evidence
            </h3>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Title</label>
                <Input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Cross-Encoder reranking impact on legal domain"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Research Question</label>
                <Input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Does Cross-Encoder improve MRR@5?"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Key Observation</label>
                <Input
                  value={observation}
                  onChange={(e) => setObservation(e.target.value)}
                  placeholder="Observed +18.2% gain in MRR@5 with 42ms rerank penalty."
                />
              </div>
              <Button type="submit" variant="primary" className="w-full">
                Log Evidence Record
              </Button>
            </form>
          </Card>

          <Card className="lg:col-span-2 p-6">
            <h3 className="text-lg font-semibold text-slate-100 mb-4 flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-sky-400" /> Evidence Records ({evidenceList.length})
            </h3>
            {loading ? (
              <p className="text-slate-400 text-sm">Loading records...</p>
            ) : evidenceList.length === 0 ? (
              <p className="text-slate-400 text-sm">No research evidence logged yet.</p>
            ) : (
              <div className="space-y-4">
                {evidenceList.map((item) => (
                  <div
                    key={item.id}
                    className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3"
                  >
                    <div className="flex items-center justify-between">
                      <div className="font-semibold text-slate-200">{item.title}</div>
                      <Badge variant="primary">Evidence</Badge>
                    </div>
                    {item.research_question && (
                      <p className="text-xs text-slate-400">
                        <strong className="text-slate-300">Question:</strong> {item.research_question}
                      </p>
                    )}
                    {item.observation && (
                      <p className="text-xs text-slate-300 font-mono bg-slate-950/60 p-2 rounded-lg">
                        {item.observation}
                      </p>
                    )}
                    <div className="flex items-center justify-between pt-2 border-t border-slate-800 text-xs text-slate-500">
                      <span>Logged {new Date(item.created_at).toLocaleDateString()}</span>
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => handleExport(item.id, 'json')}
                        >
                          <Download className="w-3.5 h-3.5 inline mr-1" /> JSON
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => handleExport(item.id, 'csv')}
                        >
                          <Download className="w-3.5 h-3.5 inline mr-1" /> CSV
                        </Button>
                      </div>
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
