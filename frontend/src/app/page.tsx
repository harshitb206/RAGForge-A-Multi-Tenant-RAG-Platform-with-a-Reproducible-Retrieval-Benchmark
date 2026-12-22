import React from 'react';
import Link from 'next/link';

export default function HomePage() {
  const pipelineSteps = [
    { name: 'Ingestion', desc: 'PyMuPDF / DOCX text extraction' },
    { name: 'Chunking', desc: 'Recursive token split (512 t)' },
    { name: 'Embedding', desc: 'SentenceTransformers vectors' },
    { name: 'Retrieval', desc: 'Dense + BM25 Hybrid (RRF)' },
    { name: 'Reranking', desc: 'Cross-Encoder precision model' },
    { name: 'Generation', desc: 'Local Ollama / Open-source LLMs' },
    { name: 'Validation', desc: 'Context relevance & hallucination guard' },
  ];

  const strategies = [
    {
      title: 'Baseline RAG',
      tag: 'Invariant Control',
      desc: 'Simple dense vector search with static Top-K context retrieval.',
    },
    {
      title: 'Hybrid Retrieval',
      tag: 'Exact + Semantic',
      desc: 'Reciprocal Rank Fusion (RRF) merging BM25 lexical & dense scores.',
    },
    {
      title: 'Reranked RAG',
      tag: 'Cross-Encoder',
      desc: 'Deep precision reranking with dynamic relevance score filtering.',
    },
    {
      title: 'Adaptive RAG',
      tag: 'Query Complexity Router',
      desc: 'Cost and latency-aware dynamic strategy selection & context compression.',
    },
  ];

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      {/* Top Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950/80 px-6 py-4 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500 font-bold text-slate-950 text-xl shadow-lg shadow-sky-500/20">
              R
            </div>
            <div className="flex flex-col text-left">
              <span className="font-bold text-lg tracking-tight text-slate-100">
                RAGForge
              </span>
              <span className="text-[10px] text-slate-400 font-medium tracking-wider">
                Retrieval Intelligence Platform
              </span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <Link
              href="/login"
              className="text-xs font-semibold text-slate-300 hover:text-white transition-colors"
            >
              Sign In
            </Link>
            <Link
              href="/register"
              className="rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-sky-600/30 hover:bg-sky-500 transition-all"
            >
              Get Started
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative px-6 pt-20 pb-16 text-center max-w-5xl mx-auto">
        <div className="inline-flex items-center gap-2 rounded-full border border-sky-500/30 bg-sky-500/10 px-4 py-1.5 text-xs font-semibold text-sky-400 mb-8">
          <span className="h-1.5 w-1.5 rounded-full bg-sky-400 animate-ping" />
          <span>Research Platform Phase 3 Active</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-sky-400 via-sky-100 to-indigo-300 mb-6 leading-tight">
          Adaptive Retrieval Intelligence for Modern Knowledge Systems
        </h1>

        <p className="text-base sm:text-xl text-slate-400 max-w-3xl mx-auto mb-10 leading-relaxed">
          An Adaptive Hybrid Retrieval-Augmented Generation Platform for Efficient, Explainable, and Cost-Aware Document Question Answering.
        </p>

        <div className="flex flex-wrap gap-4 justify-center">
          <Link
            href="/dashboard"
            className="rounded-xl bg-sky-600 px-6 py-3.5 text-sm font-semibold text-white shadow-xl shadow-sky-600/30 hover:bg-sky-500 transition-all"
          >
            Launch Dashboard
          </Link>
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-xl border border-slate-700 bg-slate-900/80 px-6 py-3.5 text-sm font-semibold text-slate-300 hover:border-slate-600 hover:bg-slate-800 hover:text-white transition-all"
          >
            FastAPI API Docs ↗
          </a>
        </div>
      </section>

      {/* RAG Pipeline Flow Diagram */}
      <section className="px-6 py-16 max-w-7xl mx-auto w-full">
        <div className="text-center mb-10">
          <h2 className="text-2xl font-extrabold text-slate-100 tracking-tight">
            End-to-End RAG Pipeline Architecture
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Modular multi-stage retrieval and validation pipeline layout.
          </p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          {pipelineSteps.map((step, idx) => (
            <div
              key={step.name}
              className="rounded-2xl border border-slate-800 bg-slate-900/50 p-4 text-center backdrop-blur-md flex flex-col justify-between"
            >
              <div>
                <span className="text-[10px] font-mono font-bold text-sky-400 block mb-1">
                  0{idx + 1}
                </span>
                <h4 className="text-xs font-bold text-slate-200 mb-1">{step.name}</h4>
                <p className="text-[10px] text-slate-400 leading-tight">{step.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Strategy Progression Section */}
      <section className="px-6 py-16 bg-slate-900/30 border-y border-slate-800/80">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-2xl font-extrabold text-slate-100 tracking-tight">
              Retrieval Strategy Spectrum
            </h2>
            <p className="text-sm text-slate-400 mt-1 max-w-xl mx-auto">
              Compare baseline fixed configurations against adaptive dynamic routing.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {strategies.map((strat) => (
              <div
                key={strat.title}
                className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 backdrop-blur-md hover:border-sky-500/40 transition-all"
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-semibold text-sky-400">{strat.tag}</span>
                </div>
                <h3 className="text-lg font-bold text-slate-100 mb-2">{strat.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{strat.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto border-t border-slate-800/80 py-8 px-6 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div>RAGForge Capstone Platform • Phase 3 Frontend Shell</div>
          <div>macOS Native • Docker Desktop • Python 3.11 • Next.js 14</div>
        </div>
      </footer>
    </div>
  );
}
