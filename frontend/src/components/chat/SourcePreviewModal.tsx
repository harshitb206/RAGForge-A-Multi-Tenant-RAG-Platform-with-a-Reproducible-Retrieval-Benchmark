import React from 'react';
import { Modal } from '../ui/Modal';
import { Badge } from '../ui/Badge';
import { CitationResponse } from '../../services/chat';
import { FileText, Hash, Percent, Layers, Clock } from 'lucide-react';

interface SourcePreviewModalProps {
  citation: CitationResponse | null;
  onClose: () => void;
}

export const SourcePreviewModal: React.FC<SourcePreviewModalProps> = ({ citation, onClose }) => {
  if (!citation) return null;

  const scorePercent = citation.score ? `${Math.round(citation.score * 100)}%` : 'N/A';

  return (
    <Modal
      isOpen={!!citation}
      onClose={onClose}
      title="Source Citation Details"
      description="Document metadata and chunk metrics returned by baseline dense retrieval."
    >
      <div className="space-y-4">
        {/* Document Header Info */}
        <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-sky-400" />
              <span className="text-sm font-bold text-slate-100">{citation.document_name}</span>
            </div>
            <Badge variant="purple" size="sm">
              Relevance {scorePercent}
            </Badge>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-2 border-t border-slate-800/80 text-xs text-slate-400 font-mono">
            <div>
              <span className="block text-[10px] text-slate-500 uppercase">Page</span>
              <span className="text-slate-200 font-semibold">{citation.page_number ?? 'N/A'}</span>
            </div>
            <div>
              <span className="block text-[10px] text-slate-500 uppercase">Chunk Index</span>
              <span className="text-slate-200 font-semibold">#{citation.chunk_index ?? 0}</span>
            </div>
            <div>
              <span className="block text-[10px] text-slate-500 uppercase">Score</span>
              <span className="text-emerald-400 font-semibold">{citation.score?.toFixed(4) ?? '0.0000'}</span>
            </div>
          </div>
        </div>

        {/* Detailed Identifiers */}
        <div className="p-3.5 rounded-xl bg-slate-900/50 border border-slate-800/80 text-xs font-mono space-y-2 text-slate-400">
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Document ID:</span>
            <span className="text-slate-300 truncate max-w-[240px]">{citation.document_id || 'N/A'}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Chunk ID:</span>
            <span className="text-slate-300 truncate max-w-[240px]">{citation.chunk_id || 'N/A'}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">Indexed At:</span>
            <span className="text-slate-300">{new Date(citation.created_at).toLocaleString()}</span>
          </div>
        </div>
      </div>
    </Modal>
  );
};
