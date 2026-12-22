'use client';

import React, { useEffect, useState } from 'react';
import { AppShell } from '../../components/layout/AppShell';
import { useWorkspace } from '../../context/WorkspaceContext';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { fetchApi } from '../../lib/api';
import { FlaskConical, Play, Download, CheckCircle2, AlertTriangle, Clock, RefreshCw, FileText, BarChart3, Database } from 'lucide-react';

interface Dataset {
  id: string;
  name: string;
  description: string;
  version: number;
  question_count: number;
  questions?: any[];
}

interface RunResponse {
  id: string;
  status: string;
  dataset_id: string;
  dataset_version: number;
  reproducibility_fingerprint: string;
  total_questions: number;
  completed_questions: number;
  failed_questions: number;
  progress_percentage: number;
  summary_metrics: any;
  error_message?: string;
  created_at: string;
}


const PRESETS = [
  { key: 'dense', label: 'Dense Retrieval' },
  { key: 'dense_rerank', label: 'Dense + Rerank' },
  { key: 'bm25', label: 'BM25 Retrieval' },
  { key: 'bm25_rerank', label: 'BM25 + Rerank' },
  { key: 'hybrid', label: 'Hybrid Retrieval' },
  { key: 'hybrid_rerank', label: 'Hybrid + Rerank' },
  { key: 'adaptive', label: 'Adaptive RAG' },
  { key: 'adaptive_compression', label: 'Adaptive + Compression' },
  { key: 'adaptive_compression_verification', label: 'Adaptive + Compression + Verification' },
];

export default function EvaluationPage() {
  const { activeWorkspace } = useWorkspace();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<string>('');
  const [selectedPresets, setSelectedPresets] = useState<string[]>(PRESETS.map((p) => p.key));
  const [activeRun, setActiveRun] = useState<RunResponse | null>(null);
  const [runDetails, setRunDetails] = useState<any | null>(null);
  const [runs, setRuns] = useState<RunResponse[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [isStarting, setIsStarting] = useState<boolean>(false);

  // Fetch Datasets & Past Runs
  useEffect(() => {
    if (activeWorkspace) {
      loadDatasets();
      loadRuns();
    }
  }, [activeWorkspace]);

  // Poll Active Run Status
  useEffect(() => {
    let interval: any;
    if (activeRun && (activeRun.status === 'PENDING' || activeRun.status === 'RUNNING')) {
      interval = setInterval(async () => {
        try {
          const runRes: RunResponse = await fetchApi(`/api/v1/evaluation/runs/${activeRun.id}`, {
            headers: { 'X-Workspace-Id': activeWorkspace?.id || '' },
          });
          setActiveRun((runRes as any).run);
          setRunDetails(runRes);

          if ((runRes as any).run.status === 'COMPLETED' || (runRes as any).run.status === 'FAILED') {
            clearInterval(interval);
            loadRuns();
          }
        } catch (err) {
          console.error('Error polling run:', err);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [activeRun, activeWorkspace]);

  const loadDatasets = async () => {
    if (!activeWorkspace) return;
    try {
      setLoading(true);
      const data: Dataset[] = await fetchApi('/api/v1/evaluation/datasets', {
        headers: { 'X-Workspace-Id': activeWorkspace.id },
      });
      setDatasets(data);
      if (data.length > 0) {
        setSelectedDatasetId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load datasets:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadRuns = async () => {
    if (!activeWorkspace) return;
    try {
      const data: RunResponse[] = await fetchApi('/api/v1/evaluation/runs', {
        headers: { 'X-Workspace-Id': activeWorkspace.id },
      });
      setRuns(data);
    } catch (err) {
      console.error('Failed to load runs:', err);
    }
  };

  const handleStartBenchmark = async () => {
    if (!activeWorkspace || !selectedDatasetId || selectedPresets.length === 0) return;
    try {
      setIsStarting(true);
      const res: RunResponse = await fetchApi('/api/v1/evaluation/runs', {
        method: 'POST',
        headers: { 'X-Workspace-Id': activeWorkspace.id },
        body: JSON.stringify({
          dataset_id: selectedDatasetId,
          preset_keys: selectedPresets,
        }),
      });
      setActiveRun(res);
      setRunDetails(null);
    } catch (err: any) {
      alert(`Benchmark start failed: ${err.message || err}`);
    } finally {
      setIsStarting(false);
    }
  };

  const togglePreset = (key: string) => {
    if (selectedPresets.includes(key)) {
      setSelectedPresets(selectedPresets.filter((k) => k !== key));
    } else {
      setSelectedPresets([...selectedPresets, key]);
    }
  };

  const selectAllPresets = () => setSelectedPresets(PRESETS.map((p) => p.key));
  const deselectAllPresets = () => setSelectedPresets([]);

  const viewRunDetails = async (runId: string) => {
    if (!activeWorkspace) return;
    try {
      const data: any = await fetchApi(`/api/v1/evaluation/runs/${runId}`, {
        headers: { 'X-Workspace-Id': activeWorkspace.id },
      });
      setActiveRun(data.run);
      setRunDetails(data);
    } catch (err) {
      console.error('Failed to load run details:', err);
    }
  };

  const exportRunResults = (runId: string, format: 'json' | 'csv') => {
    if (!activeWorkspace) return;
    const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
    const url = `http://localhost:8000/api/v1/evaluation/runs/${runId}/export?format=${format}`;
    fetch(url, {
      headers: {
        'X-Workspace-Id': activeWorkspace.id,
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
    })
      .then((res) => res.blob())
      .then((blob) => {
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = downloadUrl;
        a.download = `eval_run_${runId}.${format}`;
        document.body.appendChild(a);
        a.click();
        a.remove();
      });
  };

  return (
    <AppShell>
      <PageHeader
        title="Research Benchmark Lab"
        description="Benchmark and quantitatively evaluate Dense, BM25, Hybrid, Cross-Encoder, Adaptive RAG, Context Compression, and Verification."
        activeWorkspaceName={activeWorkspace?.name}
      />

      {/* Top Controls Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        {/* Dataset Selection */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2 mb-1">
              <Database className="w-5 h-5 text-sky-400" />
              <CardTitle className="text-base">Evaluation Dataset</CardTitle>
            </div>
            <CardDescription>Select an annotated dataset for testing.</CardDescription>
          </CardHeader>
          <CardContent>
            {datasets.length === 0 ? (
              <div className="text-sm text-slate-400 py-2">
                No evaluation datasets found in workspace. Create or import a dataset to begin.
              </div>
            ) : (
              <div className="space-y-4">
                <select
                  value={selectedDatasetId}
                  onChange={(e) => setSelectedDatasetId(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2.5 text-sm text-slate-200 focus:outline-none focus:border-sky-500"
                >
                  {datasets.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name} (v{d.version} — {d.question_count} questions)
                    </option>
                  ))}
                </select>

                {selectedDatasetId && (
                  <div className="text-xs text-slate-400 bg-slate-950 p-3 rounded-lg border border-slate-800/60 flex justify-between items-center">
                    <span>
                      Selected Dataset Version: <span className="text-sky-400 font-mono">v{datasets.find((d) => d.id === selectedDatasetId)?.version}</span>
                    </span>
                    <span>
                      Questions: <span className="text-emerald-400 font-mono">{datasets.find((d) => d.id === selectedDatasetId)?.question_count}</span>
                    </span>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Preset Configuration Selector */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <FlaskConical className="w-5 h-5 text-purple-400" />
                <CardTitle className="text-base">Preset Benchmark Configurations</CardTitle>
              </div>
              <CardDescription>Select pipeline strategies to evaluate concurrently.</CardDescription>
            </div>
            <div className="flex gap-2">
              <button onClick={selectAllPresets} className="text-xs text-sky-400 hover:underline">Select All</button>
              <span className="text-slate-600">|</span>
              <button onClick={deselectAllPresets} className="text-xs text-slate-400 hover:underline">Clear</button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
              {PRESETS.map((p) => {
                const checked = selectedPresets.includes(p.key);
                return (
                  <label
                    key={p.key}
                    onClick={() => togglePreset(p.key)}
                    className={`flex items-center gap-2.5 p-2.5 rounded-lg border text-xs cursor-pointer transition-colors ${
                      checked ? 'bg-sky-500/10 border-sky-500/40 text-sky-200' : 'bg-slate-900 border-slate-800 text-slate-400 hover:border-slate-700'
                    }`}
                  >
                    <input type="checkbox" checked={checked} readOnly className="rounded border-slate-700 text-sky-500" />
                    <span className="truncate">{p.label}</span>
                  </label>
                );
              })}
            </div>

            <div className="mt-5 flex justify-end">
              <Button
                onClick={handleStartBenchmark}
                disabled={isStarting || !selectedDatasetId || selectedPresets.length === 0 || (activeRun?.status === 'RUNNING')}
                className="bg-sky-600 hover:bg-sky-500 text-white flex items-center gap-2"
              >
                {isStarting || activeRun?.status === 'RUNNING' ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" /> Running Benchmark...
                  </>
                ) : (
                  <>
                    <Play className="w-4 h-4 fill-current" /> Execute 9-Config Benchmark
                  </>
                )}
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Progress & Live Run Status Panel */}
      {activeRun && (
        <Card className="mb-8 border-sky-500/30 bg-sky-950/20">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-xl bg-sky-500/10 text-sky-400">
                  <BarChart3 className="w-5 h-5" />
                </div>
                <div>
                  <CardTitle className="text-base">Active Benchmark Execution</CardTitle>
                  <CardDescription className="text-xs font-mono mt-0.5 text-slate-400">
                    Fingerprint: {activeRun.reproducibility_fingerprint || 'Computing...'}
                  </CardDescription>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Badge
                  variant={
                    activeRun.status === 'COMPLETED' ? 'success' : activeRun.status === 'FAILED' ? 'danger' : 'warning'
                  }

                >
                  {activeRun.status}
                </Badge>
                {activeRun.status === 'COMPLETED' && (
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={() => exportRunResults(activeRun.id, 'json')}>
                      <Download className="w-3.5 h-3.5 mr-1" /> JSON
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => exportRunResults(activeRun.id, 'csv')}>
                      <Download className="w-3.5 h-3.5 mr-1" /> CSV
                    </Button>
                  </div>
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent>
            {/* Progress Bar */}
            <div className="space-y-2">
              <div className="flex justify-between text-xs text-slate-300">
                <span>
                  Progress: {activeRun.completed_questions} / {activeRun.total_questions} evaluation steps completed
                </span>
                <span className="font-mono text-sky-400">{activeRun.progress_percentage}%</span>
              </div>
              <div className="w-full bg-slate-900 h-2.5 rounded-full overflow-hidden border border-slate-800">
                <div
                  className="bg-gradient-to-r from-sky-500 to-indigo-500 h-full transition-all duration-300"
                  style={{ width: `${activeRun.progress_percentage}%` }}
                />
              </div>
            </div>

            {/* Error Message if Failed */}
            {activeRun.error_message && (
              <div className="mt-4 p-3 rounded-lg bg-red-950/40 border border-red-800/60 text-red-300 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-red-400 flex-shrink-0" />
                <span>{activeRun.error_message}</span>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Summary Matrix Results Table */}
      {activeRun && activeRun.summary_metrics && Object.keys(activeRun.summary_metrics).length > 0 && (
        <Card className="mb-8">
          <CardHeader>
            <CardTitle>Comparative Evaluation Matrix</CardTitle>
            <CardDescription>
              Quantitative metrics comparing retrieval precision, rank quality, answer faithfulness, relevance, and latency.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300 border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 bg-slate-900/60 text-slate-400 uppercase tracking-wider">
                    <th className="py-3 px-4 font-semibold">Valid Sample Count</th>
                    <th className="py-3 px-4 font-semibold">MRR</th>
                    <th className="py-3 px-4 font-semibold">Precision@1</th>
                    <th className="py-3 px-4 font-semibold">Precision@5</th>
                    <th className="py-3 px-4 font-semibold">Recall@5</th>
                    <th className="py-3 px-4 font-semibold">NDCG@5</th>
                    <th className="py-3 px-4 font-semibold">Faithfulness</th>
                    <th className="py-3 px-4 font-semibold">LLM Answer Relevance</th>
                    <th className="py-3 px-4 font-semibold">Mean Latency (ms)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  <tr className="hover:bg-slate-900/40">
                    <td className="py-3 px-4 font-mono text-slate-300">
                      {activeRun.summary_metrics.sample_report || `${activeRun.summary_metrics.valid_sample_count} valid`}
                    </td>
                    <td className="py-3 px-4 font-mono text-sky-400 font-semibold">
                      {activeRun.summary_metrics.mrr_mean ?? 'N/A'}
                    </td>
                    <td className="py-3 px-4 font-mono text-indigo-300">
                      {activeRun.summary_metrics.precision_p1_mean ?? 'N/A'}
                    </td>
                    <td className="py-3 px-4 font-mono text-indigo-300">
                      {activeRun.summary_metrics.precision_p5_mean ?? 'N/A'}
                    </td>
                    <td className="py-3 px-4 font-mono text-purple-300">
                      {activeRun.summary_metrics.recall_r5_mean ?? 'N/A'}
                    </td>
                    <td className="py-3 px-4 font-mono text-emerald-400">
                      {activeRun.summary_metrics.ndcg_ndcg5_mean ?? 'N/A'}
                    </td>
                    <td className="py-3 px-4 font-mono text-amber-300">
                      {activeRun.summary_metrics.faithfulness_mean ?? 'N/A'}
                    </td>
                    <td className="py-3 px-4 font-mono text-sky-300">
                      {activeRun.summary_metrics.answer_relevance_mean ?? 'N/A'}
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-400">
                      {activeRun.summary_metrics.total_latency?.mean ?? 'N/A'} ms
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Historical Runs History */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Benchmark Execution History</CardTitle>
          <CardDescription>Historical reproducible evaluation runs.</CardDescription>
        </CardHeader>
        <CardContent>
          {runs.length === 0 ? (
            <div className="text-sm text-slate-400 py-4 text-center">No previous evaluation runs recorded.</div>
          ) : (
            <div className="space-y-3">
              {runs.map((r) => (
                <div
                  key={r.id}
                  onClick={() => viewRunDetails(r.id)}
                  className="p-3.5 rounded-lg border border-slate-800 bg-slate-900/50 hover:border-slate-700 cursor-pointer flex items-center justify-between transition-colors"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-slate-200">Run {r.id.substring(0, 8)}</span>
                      <Badge variant={r.status === 'COMPLETED' ? 'success' : r.status === 'FAILED' ? 'danger' : 'warning'}>

                        {r.status}
                      </Badge>
                      <span className="text-xs text-slate-500">v{r.dataset_version}</span>
                    </div>
                    <div className="text-xs font-mono text-slate-400">
                      Fingerprint: {r.reproducibility_fingerprint?.substring(0, 16)}...
                    </div>
                  </div>
                  <div className="flex items-center gap-4 text-xs">
                    <span className="text-slate-400">
                      {r.completed_questions} / {r.total_questions} questions
                    </span>
                    <Button variant="outline" size="sm">
                      Inspect Results
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </AppShell>
  );
}
