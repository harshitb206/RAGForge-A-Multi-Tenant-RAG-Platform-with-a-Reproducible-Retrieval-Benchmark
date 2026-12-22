import React from 'react';
import { MessageResponse, CitationResponse } from '../../services/chat';
import { CitationCard } from './CitationCard';
import { Badge } from '../ui/Badge';
import { User, Bot, Zap, Cpu, Clock, Layers, Scissors, ShieldCheck } from 'lucide-react';

interface MessageBubbleProps {
  message: MessageResponse;
  onSelectCitation: (citation: CitationResponse) => void;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message, onSelectCitation }) => {
  const isUser = message.role === 'USER';

  return (
    <div className={`flex gap-3 my-4 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-sky-600 text-white shadow-lg shadow-indigo-500/20">
          <Bot className="w-4 h-4" />
        </div>
      )}

      <div className={`max-w-[85%] sm:max-w-[75%] space-y-2 ${isUser ? 'items-end' : 'items-start'}`}>
        {/* Message Card */}
        <div
          className={`p-4 rounded-2xl text-sm leading-relaxed ${
            isUser
              ? 'bg-sky-600 text-white font-medium rounded-tr-none shadow-md shadow-sky-600/10'
              : 'bg-slate-900 border border-slate-800 text-slate-100 rounded-tl-none shadow-lg shadow-black/20'
          }`}
        >
          {/* Text Content */}
          <div className="whitespace-pre-wrap break-words">{message.content}</div>

          {/* Verification Panel */}
          {!isUser && message.verification && (
            <div className={`mt-3 p-2.5 rounded-xl border text-xs space-y-1 ${
              message.verification.status === 'VERIFIED'
                ? 'bg-emerald-950/40 border-emerald-500/30'
                : message.verification.status === 'PARTIALLY_VERIFIED'
                ? 'bg-amber-950/40 border-amber-500/30'
                : 'bg-rose-950/40 border-rose-500/30'
            }`}>
              <div className="flex items-center justify-between text-[11px] font-semibold">
                <span className="flex items-center gap-1.5 font-bold uppercase tracking-wider text-[10px]">
                  <ShieldCheck className={`w-3.5 h-3.5 ${
                    message.verification.status === 'VERIFIED' ? 'text-emerald-400' : message.verification.status === 'PARTIALLY_VERIFIED' ? 'text-amber-400' : 'text-rose-400'
                  }`} />
                  Verifier: {message.verification.status}
                </span>
                <div className="flex items-center gap-1">
                  <span className="font-mono text-[10px] text-cyan-400 bg-cyan-500/10 px-1.5 py-0.5 rounded border border-cyan-500/20">
                    Grounding: {(message.verification.grounding_score * 100).toFixed(0)}%
                  </span>
                  {message.verification_retry_triggered && (
                    <span className="font-mono text-[9px] text-purple-300 bg-purple-500/20 px-1.5 py-0.5 rounded border border-purple-500/30 animate-pulse">
                      Retry
                    </span>
                  )}
                </div>
              </div>
              <p className="text-[11px] text-slate-300 font-normal">
                {message.verification.verdict}
              </p>
            </div>
          )}

          {/* Adaptive Decision Pill */}
          {!isUser && message.adaptive && (
            <div className="mt-3 p-2.5 rounded-xl bg-slate-950/80 border border-sky-500/20 text-xs space-y-1">
              <div className="flex items-center justify-between text-[11px] font-semibold text-slate-300">
                <span className="flex items-center gap-1.5 text-amber-400 font-bold uppercase tracking-wider text-[10px]">
                  <Zap className="w-3 h-3 fill-amber-400/20" />
                  Adaptive Router ({message.adaptive.query_type})
                </span>
                <span className="font-mono text-[10px] text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded">
                  {(message.adaptive.confidence * 100).toFixed(0)}% conf
                </span>
              </div>
              <p className="text-[11px] text-slate-400 font-normal">
                {message.adaptive.reason}
              </p>
            </div>
          )}

          {/* Assistant Latency, Strategy & Provider Badges */}
          {!isUser && (message.total_latency_ms || message.llm_provider || message.retrieval_strategy) && (
            <div className="flex flex-wrap items-center gap-2 pt-3 mt-3 border-t border-slate-800/80 text-[11px] font-mono text-slate-400">
              {message.adaptive_enabled && (
                <div className="flex items-center gap-1 bg-amber-950/60 px-2 py-0.5 rounded-md border border-amber-800/60 text-amber-300 uppercase font-semibold text-[10px]">
                  <Zap className="w-3 h-3 text-amber-400" />
                  <span>ADAPTIVE</span>
                </div>
              )}
              {message.retrieval_strategy && (
                <div className="flex items-center gap-1 bg-slate-950/80 px-2 py-0.5 rounded-md border border-slate-800 text-sky-400 uppercase font-semibold text-[10px]">
                  <Layers className="w-3 h-3" />
                  <span>{message.retrieval_strategy}</span>
                </div>
              )}
              {message.reranking_enabled && (
                <div className="flex items-center gap-1 bg-purple-950/60 px-2 py-0.5 rounded-md border border-purple-800/60 text-purple-300 uppercase font-semibold text-[10px]">
                  <Zap className="w-3 h-3 text-purple-400" />
                  <span>RERANKED</span>
                </div>
              )}
              {message.compression && (
                <div className="flex items-center gap-1 bg-emerald-950/60 px-2 py-0.5 rounded-md border border-emerald-800/60 text-emerald-300 uppercase font-semibold text-[10px]" title={`Compressed context: ${message.compression.extracted_sentence_count} sentences`}>
                  <Scissors className="w-3 h-3 text-emerald-400" />
                  <span>COMPRESSED ({((1 - message.compression.compression_ratio) * 100).toFixed(0)}%)</span>
                </div>
              )}
              {message.verification && (
                <div className="flex items-center gap-1 bg-cyan-950/60 px-2 py-0.5 rounded-md border border-cyan-800/60 text-cyan-300 uppercase font-semibold text-[10px]">
                  <ShieldCheck className="w-3 h-3 text-cyan-400" />
                  <span>VERIFIED</span>
                </div>
              )}
              {message.llm_provider && (
                <div className="flex items-center gap-1 bg-slate-950/80 px-2 py-0.5 rounded-md border border-slate-800 text-slate-300">
                  <Cpu className="w-3 h-3 text-indigo-400" />
                  <span>{message.llm_provider.toUpperCase()}: {message.llm_model}</span>
                </div>
              )}
              {message.total_latency_ms !== undefined && message.total_latency_ms !== null && message.total_latency_ms > 0 && (
                <div className="flex items-center gap-1 bg-slate-950/80 px-2 py-0.5 rounded-md border border-slate-800 text-emerald-400">
                  <Zap className="w-3 h-3" />
                  <span>{message.total_latency_ms}ms</span>
                </div>
              )}
              <span className="text-[10px] text-slate-500 ml-auto">
                {new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
          )}
        </div>

        {/* Inline Citation Badges */}
        {!isUser && message.citations && message.citations.length > 0 && (
          <div className="pt-2 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
              <span>Sources ({message.citations.length})</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {message.citations.map((citation, idx) => (
                <CitationCard
                  key={citation.id || idx}
                  citation={citation}
                  index={idx + 1}
                  onSelect={onSelectCitation}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      {isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-slate-200 border border-slate-700">
          <User className="w-4 h-4" />
        </div>
      )}
    </div>
  );
};
