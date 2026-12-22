import React from 'react';
import { CitationResponse } from '../../services/chat';
import { FileText, ChevronRight } from 'lucide-react';

interface CitationCardProps {
  citation: CitationResponse;
  index: number;
  onSelect: (citation: CitationResponse) => void;
}

export const CitationCard: React.FC<CitationCardProps> = ({ citation, index, onSelect }) => {
  const pageLabel = citation.page_number ? `Page ${citation.page_number}` : null;
  const chunkLabel = citation.chunk_index !== undefined && citation.chunk_index !== null ? `Chunk ${citation.chunk_index}` : null;
  const scorePercent = citation.score ? `${Math.round(citation.score * 100)}% match` : null;

  return (
    <button
      onClick={() => onSelect(citation)}
      className="group flex items-center justify-between gap-3 p-2.5 rounded-xl bg-slate-900/80 hover:bg-slate-800/90 border border-slate-800 hover:border-sky-500/50 text-left transition-all w-full sm:w-auto min-w-[220px]"
    >
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-sky-500/10 text-sky-400 font-mono text-xs font-bold border border-sky-500/20">
          [{index}]
        </div>
        <div className="min-w-0">
          <p className="text-xs font-bold text-slate-200 truncate group-hover:text-sky-300 transition-colors">
            {citation.document_name}
          </p>
          <div className="flex items-center gap-2 text-[10px] text-slate-400 font-mono mt-0.5">
            {pageLabel && <span>{pageLabel}</span>}
            {pageLabel && chunkLabel && <span>·</span>}
            {chunkLabel && <span>{chunkLabel}</span>}
            {scorePercent && (
              <span className="text-emerald-400 font-medium">({scorePercent})</span>
            )}
          </div>
        </div>
      </div>
      <ChevronRight className="w-4 h-4 text-slate-500 group-hover:text-sky-400 group-hover:translate-x-0.5 transition-all shrink-0" />
    </button>
  );
};
