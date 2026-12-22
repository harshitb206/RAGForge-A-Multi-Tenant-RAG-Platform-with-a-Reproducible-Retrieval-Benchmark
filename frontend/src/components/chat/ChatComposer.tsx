import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader2, SlidersHorizontal, Zap, Scissors, ShieldCheck } from 'lucide-react';
import { Button } from '../ui/Button';
import { RetrievalStrategy } from '../../services/chat';

interface ChatComposerProps {
  onSendMessage: (
    text: string,
    strategy?: RetrievalStrategy,
    rerankingEnabled?: boolean,
    adaptiveEnabled?: boolean,
    compressionEnabled?: boolean,
    verificationEnabled?: boolean
  ) => void;
  isLoading: boolean;
  disabled?: boolean;
}

export const ChatComposer: React.FC<ChatComposerProps> = ({
  onSendMessage,
  isLoading,
  disabled = false,
}) => {
  const [text, setText] = useState('');
  const [strategy, setStrategy] = useState<RetrievalStrategy>('hybrid');
  const [rerankingEnabled, setRerankingEnabled] = useState<boolean>(false);
  const [compressionEnabled, setCompressionEnabled] = useState<boolean>(false);
  const [verificationEnabled, setVerificationEnabled] = useState<boolean>(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  }, [text]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!text.trim() || isLoading || disabled) return;
    const isAdaptive = strategy === 'adaptive';
    onSendMessage(
      text.trim(),
      strategy,
      rerankingEnabled,
      isAdaptive,
      compressionEnabled,
      verificationEnabled
    );
    setText('');

    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <form onSubmit={handleSubmit} className="relative flex flex-col gap-2 p-3 bg-slate-900/90 border border-slate-800 rounded-2xl shadow-xl backdrop-blur-md">
      {/* Strategy Toolbar Header */}
      <div className="flex flex-wrap items-center justify-between px-1 text-xs text-slate-400 gap-2">
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="w-3.5 h-3.5 text-sky-400" />
          <span className="font-semibold text-slate-300">Strategy:</span>
          <select
            value={strategy}
            onChange={(e) => setStrategy(e.target.value as RetrievalStrategy)}
            disabled={disabled || isLoading}
            className="bg-slate-950 border border-slate-800 text-sky-400 font-semibold text-[11px] rounded-lg px-2 py-1 focus:outline-none focus:border-sky-500 cursor-pointer"
          >
            <option value="adaptive">Adaptive (Auto-Route)</option>
            <option value="dense">Dense (Vector)</option>
            <option value="bm25">BM25 (Lexical)</option>
            <option value="hybrid">Hybrid (RRF Fusion)</option>
          </select>
        </div>

        <div className="flex items-center gap-1.5 flex-wrap">
          {/* Reranking Toggle Pill */}
          <button
            type="button"
            onClick={() => setRerankingEnabled(!rerankingEnabled)}
            disabled={disabled || isLoading}
            className={`px-2 py-1 rounded-lg border text-[10px] font-semibold flex items-center gap-1 transition-all ${
              rerankingEnabled
                ? 'bg-purple-500/10 border-purple-500/40 text-purple-300 shadow-sm shadow-purple-500/10'
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-slate-200'
            }`}
            title="Toggle second-stage Cross-Encoder reranking"
          >
            <Zap className={`w-3 h-3 ${rerankingEnabled ? 'text-purple-400 fill-purple-400/20' : 'text-slate-500'}`} />
            <span>Rerank {rerankingEnabled ? 'ON' : 'OFF'}</span>
          </button>

          {/* Compression Toggle Pill */}
          <button
            type="button"
            onClick={() => setCompressionEnabled(!compressionEnabled)}
            disabled={disabled || isLoading}
            className={`px-2 py-1 rounded-lg border text-[10px] font-semibold flex items-center gap-1 transition-all ${
              compressionEnabled
                ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-300 shadow-sm shadow-emerald-500/10'
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-slate-200'
            }`}
            title="Toggle context compression (extract query-relevant sentences)"
          >
            <Scissors className={`w-3 h-3 ${compressionEnabled ? 'text-emerald-400' : 'text-slate-500'}`} />
            <span>Compress {compressionEnabled ? 'ON' : 'OFF'}</span>
          </button>

          {/* Verification Toggle Pill */}
          <button
            type="button"
            onClick={() => setVerificationEnabled(!verificationEnabled)}
            disabled={disabled || isLoading}
            className={`px-2 py-1 rounded-lg border text-[10px] font-semibold flex items-center gap-1 transition-all ${
              verificationEnabled
                ? 'bg-cyan-500/10 border-cyan-500/40 text-cyan-300 shadow-sm shadow-cyan-500/10'
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-slate-200'
            }`}
            title="Toggle answer verification & claim grounding check"
          >
            <ShieldCheck className={`w-3 h-3 ${verificationEnabled ? 'text-cyan-400' : 'text-slate-500'}`} />
            <span>Verify {verificationEnabled ? 'ON' : 'OFF'}</span>
          </button>
        </div>
      </div>

      <div className="flex items-end gap-2">
        <textarea
          ref={textareaRef}
          rows={1}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={disabled ? "Select a workspace to start chatting..." : "Ask something about your documents... (Enter to send, Shift+Enter for newline)"}
          disabled={disabled || isLoading}
          className="w-full resize-none border-0 bg-transparent px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-0 disabled:opacity-50 min-h-[42px] max-h-[160px]"
        />
        <Button
          type="submit"
          disabled={!text.trim() || isLoading || disabled}
          className="h-10 w-10 shrink-0 rounded-xl p-0 flex items-center justify-center bg-sky-500 hover:bg-sky-400 disabled:opacity-40 transition-all shadow-md shadow-sky-500/20"
        >
          {isLoading ? (
            <Loader2 className="w-4 h-4 animate-spin text-white" />
          ) : (
            <Send className="w-4 h-4 text-white" />
          )}
        </Button>
      </div>
    </form>
  );
};
