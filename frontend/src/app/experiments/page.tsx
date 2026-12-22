'use client';

import React, { useEffect, useState } from 'react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { AppShell } from '../../components/layout/AppShell';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Badge } from '../../components/ui/Badge';
import { Microscope, Play, Plus, CheckCircle2 } from 'lucide-react';
import {
  ExperimentRead,
  createExperiment,
  listExperiments,
  runExperiment,
} from '../../services/platform';

export default function ExperimentsPage() {
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [experiments, setExperiments] = useState<ExperimentRead[]>([]);
  const [loading, setLoading] = useState(false);
  const [name, setName] = useState('');
  const [hypothesis, setHypothesis] = useState('');
  const [datasetId, setDatasetId] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [runningId, setRunningId] = useState<string | null>(null);

    const { activeWorkspace } = useWorkspace();
  const activeWorkspaceId = activeWorkspace?.id ?? null;

  useEffect(() => {
    setWorkspaceId(activeWorkspaceId);
    if (activeWorkspaceId) {
      loadExperiments(activeWorkspaceId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeWorkspaceId]);

  const loadExperiments = async (wsId: string) => {
    setLoading(true);
    try {
      const data = await listExperiments(wsId);
      setExperiments(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load experiments');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!workspaceId || !name.trim() || !datasetId.trim()) return;
    try {
      await createExperiment(workspaceId, { name, hypothesis, dataset_id: datasetId });
      setName('');
      setHypothesis('');
      setDatasetId('');
      loadExperiments(workspaceId);
    } catch (err: any) {
      setError(err.message || 'Failed to create experiment');
    }
  };

  const handleRun = async (expId: string) => {
    if (!workspaceId) return;
    setRunningId(expId);
    try {
      await runExperiment(workspaceId, expId, { config_name: 'hybrid' });
      loadExperiments(workspaceId);
    } catch (err: any) {
      setError(err.message || 'Failed to run experiment');
    } finally {
      setRunningId(null);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          title="Research Experiments"
          description="Systematic hypothesis testing and benchmark evaluation tracking (Phase 13)"
        />

        {error && (
          <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-lg text-rose-400 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-1 p-6 space-y-4">
            <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
              <Plus className="w-5 h-5 text-sky-400" /> New Experiment
            </h3>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Experiment Name</label>
                <Input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Hybrid vs Dense Recall Test"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Dataset UUID</label>
                <Input
                  value={datasetId}
                  onChange={(e) => setDatasetId(e.target.value)}
                  placeholder="Evaluation Dataset UUID"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Research Hypothesis</label>
                <Input
                  value={hypothesis}
                  onChange={(e) => setHypothesis(e.target.value)}
                  placeholder="e.g. Reranking improves MRR@5 by >15%"
                />
              </div>
              <Button type="submit" variant="primary" className="w-full">
                Create Experiment
              </Button>
            </form>
          </Card>

          <Card className="lg:col-span-2 p-6">
            <h3 className="text-lg font-semibold text-slate-100 mb-4 flex items-center gap-2">
              <Microscope className="w-5 h-5 text-sky-400" /> Active Experiments ({experiments.length})
            </h3>
            {loading ? (
              <p className="text-slate-400 text-sm">Loading experiments...</p>
            ) : experiments.length === 0 ? (
              <p className="text-slate-400 text-sm">No experiments logged yet.</p>
            ) : (
              <div className="space-y-4">
                {experiments.map((exp) => (
                  <div
                    key={exp.id}
                    className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3"
                  >
                    <div className="flex items-center justify-between">
                      <div className="font-semibold text-slate-200">{exp.name}</div>
                      <Badge variant={exp.status === 'COMPLETED' ? 'success' : 'primary'}>
                        {exp.status}
                      </Badge>
                    </div>
                    {exp.hypothesis && (
                      <p className="text-xs text-slate-400 font-mono">
                        Hypothesis: {exp.hypothesis}
                      </p>
                    )}
                    <div className="flex items-center justify-between pt-2 border-t border-slate-800 text-xs text-slate-500">
                      <span>Runs: {exp.runs.length}</span>
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={runningId === exp.id}
                        onClick={() => handleRun(exp.id)}
                      >
                        {runningId === exp.id ? (
                          'Running Benchmark...'
                        ) : (
                          <>
                            <Play className="w-3.5 h-3.5 inline mr-1" /> Run Evaluation
                          </>
                        )}
                      </Button>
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
