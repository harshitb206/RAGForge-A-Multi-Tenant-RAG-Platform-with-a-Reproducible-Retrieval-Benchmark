'use client';

import React, { useState } from 'react';
import { AppShell } from '../../components/layout/AppShell';
import { useWorkspace } from '../../context/WorkspaceContext';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { ragService, RAGQueryResponse, RetrievalStrategy } from '../../services/rag';
import {
  Search,
  Sparkles,
  FileText,
  Clock,
  Layers,
  AlertCircle,
  CheckCircle2,
  Cpu,
  Database,
  ArrowRight,
  SlidersHorizontal,
  Zap,
  Scissors,
  ShieldCheck,
  CheckCircle,
  AlertTriangle,
} from 'lucide-react';

export default function SearchPage() {
  const { activeWorkspace } = useWorkspace();
  const [query, setQuery] = useState<string>('');
  const [topK, setTopK] = useState<number>(5);
  const [strategy, setStrategy] = useState<RetrievalStrategy>('hybrid');
  const [rerankingEnabled, setRerankingEnabled] = useState<boolean>(false);
  const [compressionEnabled, setCompressionEnabled] = useState<boolean>(false);
  const [verificationEnabled, setVerificationEnabled] = useState<boolean>(false);
  const [queryRewriting, setQueryRewriting] = useState<boolean>(false);
  const [queryExpansion, setQueryExpansion] = useState<boolean>(false);
  const [multiQuery, setMultiQuery] = useState<boolean>(false);
  const [hydeEnabled, setHydeEnabled] = useState<boolean>(false);
  const [parentChildEnabled, setParentChildEnabled] = useState<boolean>(false);
  const [contextualEnabled, setContextualEnabled] = useState<boolean>(false);

  const [isSearching, setIsSearching] = useState<boolean>(false);
  const [response, setResponse] = useState<RAGQueryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const activeWorkspaceId = activeWorkspace?.id;

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!query.trim() || !activeWorkspaceId) return;

    setIsSearching(true);
    setError(null);
    setResponse(null);

    try {
      const res = await ragService.query({
        workspace_id: activeWorkspaceId,
        query: query.trim(),
        top_k: topK,
        retrieval_strategy: strategy,
        reranking_enabled: rerankingEnabled,
        compression_enabled: compressionEnabled,
        verification_enabled: verificationEnabled,
        advanced_rag: {
          enabled: queryRewriting || queryExpansion || multiQuery || hydeEnabled || parentChildEnabled || contextualEnabled,
          query_rewriting: queryRewriting,
          query_expansion: queryExpansion,
          multi_query: multiQuery,
          hyde: hydeEnabled,
          parent_child: parentChildEnabled,
          contextual_retrieval: contextualEnabled,
        },
      });
      setResponse(res);
    } catch (err: any) {
      console.error('RAG query failed:', err);
      setError(err.message || 'Failed to generate answer. Please check workspace documents.');
    } finally {
      setIsSearching(false);
    }
  };

  const handleExampleClick = (exampleQuery: string) => {
    setQuery(exampleQuery);
  };

  return (
    <AppShell>
      <PageHeader
        title="Search Engine"
        description="Query your workspace knowledge base using Dense, BM25 Lexical, or Hybrid RRF retrieval with optional second-stage Cross-Encoder reranking."
        activeWorkspaceName={activeWorkspace?.name}
      />

      {/* Query Input & Controls Section */}
      <div className="mb-8 space-y-4">
        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-500">
              <Search className="w-5 h-5" />
            </div>
            <Input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask a question about your workspace documents..."
              className="pl-11 pr-4 py-3 bg-slate-900/80 border-slate-800 text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:ring-sky-500/20 text-sm rounded-xl"
              disabled={isSearching || !activeWorkspaceId}
            />
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            {/* Strategy Selector */}
            <select
              value={strategy}
              onChange={(e) => setStrategy(e.target.value as RetrievalStrategy)}
              disabled={isSearching}
              className="bg-slate-900 border border-slate-800 text-slate-300 text-xs rounded-xl px-3 py-3 focus:outline-none focus:border-sky-500 font-medium"
              title="Select Retrieval Strategy"
            >
              <option value="adaptive">Adaptive (Auto-Route)</option>
              <option value="dense">Dense (Vector)</option>
              <option value="bm25">BM25 (Lexical)</option>
              <option value="hybrid">Hybrid (RRF Fusion)</option>
            </select>

            {/* Reranking Toggle Button */}
            <button
              type="button"
              onClick={() => setRerankingEnabled(!rerankingEnabled)}
              disabled={isSearching}
              className={`px-3 py-3 rounded-xl border text-xs font-semibold flex items-center gap-1.5 transition-all ${
                rerankingEnabled
                  ? 'bg-purple-500/10 border-purple-500/40 text-purple-300 shadow-sm shadow-purple-500/10'
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
              title="Toggle second-stage Cross-Encoder reranking"
            >
              <Zap className={`w-3.5 h-3.5 ${rerankingEnabled ? 'text-purple-400 fill-purple-400/20' : 'text-slate-500'}`} />
              <span>Reranking {rerankingEnabled ? 'ON' : 'OFF'}</span>
            </button>

            {/* Compression Toggle Button */}
            <button
              type="button"
              onClick={() => setCompressionEnabled(!compressionEnabled)}
              disabled={isSearching}
              className={`px-3 py-3 rounded-xl border text-xs font-semibold flex items-center gap-1.5 transition-all ${
                compressionEnabled
                  ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-300 shadow-sm shadow-emerald-500/10'
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
              title="Toggle context compression (extract query-relevant sentences)"
            >
              <Scissors className={`w-3.5 h-3.5 ${compressionEnabled ? 'text-emerald-400' : 'text-slate-500'}`} />
              <span>Compression {compressionEnabled ? 'ON' : 'OFF'}</span>
            </button>

            {/* Verification Toggle Button */}
            <button
              type="button"
              onClick={() => setVerificationEnabled(!verificationEnabled)}
              disabled={isSearching}
              className={`px-3 py-3 rounded-xl border text-xs font-semibold flex items-center gap-1.5 transition-all ${
                verificationEnabled
                  ? 'bg-cyan-500/10 border-cyan-500/40 text-cyan-300 shadow-sm shadow-cyan-500/10'
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
              title="Toggle answer verification & claim grounding check"
            >
              <ShieldCheck className={`w-3.5 h-3.5 ${verificationEnabled ? 'text-cyan-400' : 'text-slate-500'}`} />
              <span>Verification {verificationEnabled ? 'ON' : 'OFF'}</span>
            </button>

            {/* Top-K Selector */}
            <select
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value))}
              disabled={isSearching}
              className="bg-slate-900 border border-slate-800 text-slate-300 text-xs rounded-xl px-3 py-3 focus:outline-none focus:border-sky-500 font-mono"
              title="Select Top-K final reranked chunks"
            >
              <option value={3}>Top-3 Chunks</option>
              <option value={5}>Top-5 Chunks</option>
              <option value={8}>Top-8 Chunks</option>
              <option value={10}>Top-10 Chunks</option>
            </select>

            <Button
              type="submit"
              isLoading={isSearching}
              disabled={!query.trim() || !activeWorkspaceId}
              size="md"
              className="px-6 py-3 rounded-xl font-semibold flex items-center gap-2"
            >
              <Sparkles className="w-4 h-4 text-sky-300" />
              <span>Ask RAG</span>
            </Button>
          </div>
        </form>

        {/* Advanced RAG Controls */}
        <div className="flex flex-wrap items-center gap-2.5 p-3 bg-slate-900/60 border border-slate-800/80 rounded-xl text-xs">
          <span className="text-slate-400 font-semibold flex items-center gap-1.5 mr-1">
            <SlidersHorizontal className="w-3.5 h-3.5 text-sky-400" />
            Advanced RAG:
          </span>

          <label className="flex items-center gap-1.5 cursor-pointer text-slate-300 hover:text-white px-2.5 py-1 rounded-lg bg-slate-800/50 border border-slate-700/50">
            <input type="checkbox" checked={queryRewriting} onChange={(e) => setQueryRewriting(e.target.checked)} className="rounded bg-slate-900 border-slate-700 text-sky-500 focus:ring-0" />
            Query Rewrite
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer text-slate-300 hover:text-white px-2.5 py-1 rounded-lg bg-slate-800/50 border border-slate-700/50">
            <input type="checkbox" checked={queryExpansion} onChange={(e) => setQueryExpansion(e.target.checked)} className="rounded bg-slate-900 border-slate-700 text-sky-500 focus:ring-0" />
            Query Expansion
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer text-slate-300 hover:text-white px-2.5 py-1 rounded-lg bg-slate-800/50 border border-slate-700/50">
            <input type="checkbox" checked={multiQuery} onChange={(e) => setMultiQuery(e.target.checked)} className="rounded bg-slate-900 border-slate-700 text-sky-500 focus:ring-0" />
            Multi-Query
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer text-slate-300 hover:text-white px-2.5 py-1 rounded-lg bg-slate-800/50 border border-slate-700/50">
            <input type="checkbox" checked={hydeEnabled} onChange={(e) => setHydeEnabled(e.target.checked)} className="rounded bg-slate-900 border-slate-700 text-sky-500 focus:ring-0" />
            HyDE
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer text-slate-300 hover:text-white px-2.5 py-1 rounded-lg bg-slate-800/50 border border-slate-700/50">
            <input type="checkbox" checked={parentChildEnabled} onChange={(e) => setParentChildEnabled(e.target.checked)} className="rounded bg-slate-900 border-slate-700 text-sky-500 focus:ring-0" />
            Parent-Child
          </label>

          <label className="flex items-center gap-1.5 cursor-pointer text-slate-300 hover:text-white px-2.5 py-1 rounded-lg bg-slate-800/50 border border-slate-700/50">
            <input type="checkbox" checked={contextualEnabled} onChange={(e) => setContextualEnabled(e.target.checked)} className="rounded bg-slate-900 border-slate-700 text-sky-500 focus:ring-0" />
            Contextual Chunk
          </label>
        </div>

        {/* Quick Example Prompt Chips */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="text-slate-500 font-medium shrink-0">Suggestions:</span>
          {[
            'BM25Okapi parameters',
            'How does semantic search work?',
            'BM25 vs semantic embeddings',
            'How does it work?',
          ].map((example, idx) => (
            <button
              key={idx}
              onClick={() => handleExampleClick(example)}
              className="px-3 py-1.5 rounded-xl bg-slate-900/60 border border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700 hover:bg-slate-800/60 transition-all shrink-0 font-medium"
            >
              {example}
            </button>
          ))}
        </div>
      </div>

      {/* Errors */}
      {error && (
        <div className="mb-8 p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-xs text-rose-400 flex items-center gap-3">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Loading Skeleton */}
      {isSearching && (
        <Card className="mb-8 animate-pulse border-sky-500/20 bg-slate-900/40">
          <CardContent className="py-8 space-y-4">
            <div className="flex items-center gap-2 text-sky-400 text-xs font-semibold">
              <Sparkles className="w-4 h-4 animate-spin" />
              <span>
                Executing {strategy === 'adaptive' ? 'ADAPTIVE' : strategy.toUpperCase()} retrieval {rerankingEnabled ? '+ Cross-Encoder Reranking' : ''} & generating answer...
              </span>
            </div>
            <div className="h-4 bg-slate-800 rounded w-3/4"></div>
            <div className="h-4 bg-slate-800 rounded w-1/2"></div>
            <div className="h-4 bg-slate-800 rounded w-5/6"></div>
          </CardContent>
        </Card>
      )}

      {/* RAG Response Output Section */}
      {response && !isSearching && (
        <div className="space-y-6 animate-in fade-in duration-200">
          {/* Adaptive Decision Banner */}
          {response.adaptive && (
            <Card className="border-sky-500/30 bg-gradient-to-r from-sky-950/40 via-slate-900/80 to-purple-950/30">
              <CardContent className="py-4">
                <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Zap className="w-4 h-4 text-amber-400 fill-amber-400/20" />
                      <span className="text-xs font-bold uppercase tracking-wider text-slate-200">
                        Adaptive Router Decision
                      </span>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase border ${
                        response.adaptive.query_type === 'keyword'
                          ? 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                          : response.adaptive.query_type === 'semantic'
                          ? 'bg-sky-500/10 text-sky-300 border-sky-500/30'
                          : response.adaptive.query_type === 'hybrid'
                          ? 'bg-purple-500/10 text-purple-300 border-purple-500/30'
                          : 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                      }`}>
                        Type: {response.adaptive.query_type}
                      </span>
                      <span className="text-[11px] font-mono text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                        Confidence: {(response.adaptive.confidence * 100).toFixed(0)}%
                      </span>
                    </div>
                    <p className="text-xs text-slate-300 font-medium">
                      {response.adaptive.reason}
                    </p>
                  </div>

                  <div className="flex items-center gap-2 shrink-0 flex-wrap">
                    <span className="text-[10px] font-mono text-slate-400 bg-slate-800/80 px-2 py-1 rounded border border-slate-700">
                      Strategy: <strong className="text-sky-300 uppercase">{response.adaptive.selected_strategy}</strong>
                    </span>
                    <span className="text-[10px] font-mono text-slate-400 bg-slate-800/80 px-2 py-1 rounded border border-slate-700">
                      Pool: {response.adaptive.candidate_top_k} → {response.adaptive.final_top_k}
                    </span>
                  </div>
                </div>

                {response.adaptive.signals && response.adaptive.signals.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-slate-800/60 flex items-center gap-1.5 flex-wrap">
                    <span className="text-[10px] font-semibold text-slate-500">Detected Signals:</span>
                    {response.adaptive.signals.map((sig, sidx) => (
                      <span key={sidx} className="text-[10px] font-mono bg-slate-900 text-slate-400 border border-slate-800 px-2 py-0.5 rounded">
                        {sig}
                      </span>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* Phase 10 Answer Verification Status Banner */}
          {(response.verification || response.retrieval.verification) && (
            (() => {
              const ver = response.verification || response.retrieval.verification;
              if (!ver) return null;
              return (
                <Card className={`border ${
                  ver.status === 'VERIFIED'
                    ? 'border-emerald-500/30 bg-emerald-950/20'
                    : ver.status === 'PARTIALLY_VERIFIED'
                    ? 'border-amber-500/30 bg-amber-950/20'
                    : 'border-rose-500/30 bg-rose-950/20'
                }`}>
                  <CardContent className="py-4 space-y-3">
                    <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <ShieldCheck className={`w-4 h-4 ${
                            ver.status === 'VERIFIED' ? 'text-emerald-400' : ver.status === 'PARTIALLY_VERIFIED' ? 'text-amber-400' : 'text-rose-400'
                          }`} />
                          <span className="text-xs font-bold uppercase tracking-wider text-slate-200">
                            Answer Verification Engine
                          </span>
                          <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase border ${
                            ver.status === 'VERIFIED'
                              ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                              : ver.status === 'PARTIALLY_VERIFIED'
                              ? 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                              : 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                          }`}>
                            {ver.status}
                          </span>
                          <span className="text-[11px] font-mono text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20">
                            Grounding: {(ver.grounding_score * 100).toFixed(0)}%
                          </span>
                          {(response.verification_retry_triggered || response.retrieval.verification_retry_triggered) && (
                            <span className="text-[10px] font-mono text-purple-300 bg-purple-500/20 px-2 py-0.5 rounded border border-purple-500/40 animate-pulse">
                              Retry Triggered
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-300 font-medium">
                          {ver.verdict}
                        </p>
                      </div>

                      <div className="flex items-center gap-2 shrink-0 flex-wrap">
                        <span className="text-[10px] font-mono text-slate-400 bg-slate-800/80 px-2 py-1 rounded border border-slate-700">
                          Claims: {ver.supported_claims}/{ver.total_claims} Supported
                        </span>
                        {(response.verification_latency_ms || response.retrieval.verification_latency_ms) !== undefined && (
                          <span className="text-[10px] font-mono text-cyan-400 bg-slate-800/80 px-2 py-1 rounded border border-slate-700">
                            Ver: {response.verification_latency_ms || response.retrieval.verification_latency_ms} ms
                          </span>
                        )}
                      </div>
                    </div>

                    {ver.details && ver.details.length > 0 && (
                      <div className="pt-2 border-t border-slate-800/60 space-y-1.5">
                        <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider block">
                          Verified Claims ({ver.details.length}):
                        </span>
                        <div className="space-y-1 max-h-36 overflow-y-auto pr-1">
                          {ver.details.map((dt, didx) => (
                            <div key={didx} className="text-[11px] p-2 rounded bg-slate-900/80 border border-slate-800/80 flex items-start justify-between gap-2">
                              <span className="text-slate-300 font-medium leading-tight">
                                "{dt.claim}"
                              </span>
                              <span className={`px-1.5 py-0.5 rounded text-[9px] font-mono font-bold uppercase shrink-0 border ${
                                dt.status === 'SUPPORTED'
                                  ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                                  : dt.status === 'PARTIALLY_SUPPORTED'
                                  ? 'bg-amber-500/10 text-amber-400 border-amber-500/30'
                                  : 'bg-rose-500/10 text-rose-400 border-rose-500/30'
                              }`}>
                                {dt.status}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              );
            })()
          )}

          {/* Phase 10 Context Compression Metrics Card */}
          {(response.compression || response.retrieval.compression) && (
            (() => {
              const comp = response.compression || response.retrieval.compression;
              if (!comp) return null;
              return (
                <Card className="border-emerald-500/30 bg-emerald-950/10">
                  <CardContent className="py-3">
                    <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-2">
                        <Scissors className="w-4 h-4 text-emerald-400" />
                        <span className="font-bold text-slate-200">Context Compression Active</span>
                        <span className="text-[10px] font-mono text-emerald-300 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                          {((1 - comp.compression_ratio) * 100).toFixed(0)}% Reduction
                        </span>
                      </div>
                      <div className="flex items-center gap-3 font-mono text-[11px] text-slate-400">
                        <span>Sentences: <strong className="text-emerald-300">{comp.extracted_sentence_count}</strong>/{comp.original_sentence_count}</span>
                        <span>Chunks: <strong className="text-slate-200">{comp.compressed_chunk_count}</strong>/{comp.original_chunk_count}</span>
                        {(response.compression_latency_ms || response.retrieval.compression_latency_ms) !== undefined && (
                          <span className="text-emerald-400">Comp Latency: {response.compression_latency_ms || response.retrieval.compression_latency_ms} ms</span>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              );
            })()
          )}

          {/* Answer Card */}
          <Card className="border-slate-800 bg-slate-900/80 shadow-2xl relative overflow-hidden">
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-sky-500 via-indigo-500 to-purple-500"></div>
            <CardHeader>
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div className="flex items-center gap-2 text-sky-400">
                  <Sparkles className="w-5 h-5" />
                  <CardTitle className="text-base font-bold">Generated Answer</CardTitle>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="primary">
                    <Cpu className="w-3 h-3 mr-1" />
                    {response.generation.provider.toUpperCase()}: {response.generation.model}
                  </Badge>
                  <Badge variant="success" className="uppercase font-mono text-[10px]">
                    Strategy: {response.retrieval_strategy || response.retrieval.retrieval_strategy || strategy}
                  </Badge>
                  {response.retrieval.reranking_enabled && (
                    <Badge variant="default" className="bg-purple-500/20 text-purple-300 border-purple-500/30 uppercase font-mono text-[10px]">
                      Cross-Encoder Reranked
                    </Badge>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-slate-200 leading-relaxed font-sans whitespace-pre-wrap">
                {response.answer}
              </p>
            </CardContent>
          </Card>

          {/* Latency & Metrics Breakdown Bar */}
          <div className="grid grid-cols-2 sm:grid-cols-6 gap-3">
            {response.retrieval.query_analysis_latency_ms !== undefined && (
              <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-center">
                <span className="text-[10px] uppercase font-semibold text-slate-500 block mb-0.5">
                  Analysis Latency
                </span>
                <span className="text-sm font-mono font-bold text-amber-400">
                  {response.retrieval.query_analysis_latency_ms || response.query_analysis_latency_ms || 0} ms
                </span>
              </div>
            )}
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-center">
              <span className="text-[10px] uppercase font-semibold text-slate-500 block mb-0.5">
                Retrieval Latency
              </span>
              <span className="text-sm font-mono font-bold text-sky-400">
                {response.retrieval.retrieval_latency_ms} ms
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-center">
              <span className="text-[10px] uppercase font-semibold text-slate-500 block mb-0.5">
                Rerank Latency
              </span>
              <span className="text-sm font-mono font-bold text-purple-400">
                {response.retrieval.reranking_latency_ms || 0} ms
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-center">
              <span className="text-[10px] uppercase font-semibold text-slate-500 block mb-0.5">
                LLM Generation
              </span>
              <span className="text-sm font-mono font-bold text-indigo-400">
                {response.generation.generation_latency_ms} ms
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-center">
              <span className="text-[10px] uppercase font-semibold text-slate-500 block mb-0.5">
                Total Latency
              </span>
              <span className="text-sm font-mono font-bold text-emerald-400">
                {response.total_latency_ms} ms
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-center col-span-2 sm:col-span-1">
              <span className="text-[10px] uppercase font-semibold text-slate-500 block mb-0.5">
                Candidates → Final
              </span>
              <span className="text-sm font-mono font-bold text-slate-200">
                {response.retrieval.candidate_chunks || response.sources.length} → {response.retrieval.returned_chunks}
              </span>
            </div>
          </div>

          {/* Sources Section */}
          <Card className="border-slate-800 bg-slate-900/40">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-sky-400" />
                  <CardTitle className="text-sm font-bold text-slate-200">
                    Retrieved & Reranked Context ({response.sources.length})
                  </CardTitle>
                </div>
                <Badge variant="default" className="font-mono text-[10px]">
                  Mode: {(response.retrieval_strategy || strategy).toUpperCase()} {response.retrieval.reranking_enabled ? '+ RERANK' : ''}
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              {response.sources.length === 0 ? (
                <div className="py-6 text-center text-xs text-slate-500">
                  No source chunks were retrieved for this query.
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {response.sources.map((src, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 space-y-1.5"
                    >
                      <div className="flex items-center justify-between text-xs font-semibold text-slate-200">
                        <div className="flex items-center gap-2 truncate pr-2">
                          <FileText className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                          <span className="truncate" title={src.document_name}>
                            {src.document_name}
                          </span>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          {src.rerank_score !== undefined && src.rerank_score !== null && (
                            <span className="font-mono text-[10px] text-purple-300 bg-purple-500/10 px-2 py-0.5 rounded border border-purple-500/20" title="Cross-Encoder Rerank Score">
                              Rerank: {src.rerank_score}
                            </span>
                          )}
                          <span className="font-mono text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20" title="First-Stage Retrieval Score">
                            Score: {src.score}
                          </span>
                        </div>
                      </div>

                      <div className="flex items-center justify-between text-[10px] font-mono text-slate-500 pt-1 border-t border-slate-800/60">
                        <span>Page {src.page_number}</span>
                        <span>Chunk #{src.chunk_index + 1}</span>
                        {src.rerank_rank && (
                          <span className="text-purple-400 font-semibold">Rank #{src.rerank_rank}</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Initial Empty State */}
      {!response && !isSearching && (
        <Card className="border-slate-800 bg-slate-900/40">
          <CardContent className="py-12">
            <div className="text-center max-w-md mx-auto space-y-3">
              <div className="p-3 rounded-2xl bg-sky-500/10 text-sky-400 w-fit mx-auto border border-sky-500/20">
                <Search className="w-7 h-7" />
              </div>
              <h3 className="text-base font-bold text-slate-200">
                Ask a question about your indexed documents
              </h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Select between Dense Vector, BM25 Lexical, or Hybrid RRF search, and optionally enable second-stage Cross-Encoder reranking for higher precision.
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </AppShell>
  );
}
