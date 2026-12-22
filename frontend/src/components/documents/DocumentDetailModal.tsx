'use client';

import React from 'react';
import { Modal } from '../ui/Modal';
import { Badge } from '../ui/Badge';
import { DocumentDetail } from '../../services/documents';
import { FileText, Layers, Clock, AlertTriangle, CheckCircle2 } from 'lucide-react';

export interface DocumentDetailModalProps {
  documentDetail: DocumentDetail | null;
  isOpen: boolean;
  onClose: () => void;
  isLoading?: boolean;
}

export function DocumentDetailModal({
  documentDetail,
  isOpen,
  onClose,
  isLoading = false,
}: DocumentDetailModalProps) {
  if (!isOpen) return null;

  const doc = documentDetail;

  const getStatusBadge = (status?: string) => {
    switch (status) {
      case 'COMPLETED':
        return <Badge variant="success">Ready</Badge>;
      case 'PROCESSING':
        return <Badge variant="warning">Processing...</Badge>;
      case 'FAILED':
        return <Badge variant="danger">Failed</Badge>;
      default:
        return <Badge variant="default">Uploaded</Badge>;
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={doc ? doc.original_filename : 'Document Inspection'}
      description="Detailed metadata, page counts, and extracted chunk previews."
      maxWidth="lg"
    >
      {isLoading || !doc ? (
        <div className="py-12 text-center text-xs text-slate-500">
          Loading document metadata & chunks...
        </div>
      ) : (
        <div className="space-y-6">
          {/* Metadata Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 rounded-xl bg-slate-950/80 border border-slate-800 text-xs">
            <div>
              <span className="text-[10px] uppercase font-semibold text-slate-500 block">Status</span>
              <div className="mt-1">{getStatusBadge(doc.status)}</div>
            </div>
            <div>
              <span className="text-[10px] uppercase font-semibold text-slate-500 block">File Type</span>
              <span className="font-semibold text-slate-200 mt-1 block">{doc.file_type}</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-semibold text-slate-500 block">File Size</span>
              <span className="font-semibold text-slate-200 mt-1 block">
                {(doc.file_size / 1024).toFixed(1)} KB
              </span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-semibold text-slate-500 block">Uploaded</span>
              <span className="text-slate-400 mt-1 block">
                {new Date(doc.created_at).toLocaleDateString()}
              </span>
            </div>
          </div>

          {/* Stats Bar */}
          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Page Count</span>
              <span className="text-lg font-bold font-mono text-slate-100">{doc.page_count || 1}</span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Character Count</span>
              <span className="text-lg font-bold font-mono text-slate-100">
                {(doc.character_count || 0).toLocaleString()}
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Chunk Count</span>
              <span className="text-lg font-bold font-mono text-sky-400">{doc.chunk_count || 0}</span>
            </div>
          </div>

          {/* Error Details */}
          {doc.error_message && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-xs text-rose-400 space-y-1">
              <div className="font-bold flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" />
                <span>Processing Error</span>
              </div>
              <p className="font-mono text-[11px] leading-relaxed">{doc.error_message}</p>
            </div>
          )}

          {/* Extracted Chunks Preview List */}
          <div>
            <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider mb-3 flex items-center gap-2">
              <Layers className="w-4 h-4 text-sky-400" />
              <span>Extracted Chunks ({doc.chunks?.length || 0})</span>
            </h4>

            {!doc.chunks || doc.chunks.length === 0 ? (
              <div className="py-6 text-center text-xs text-slate-500 bg-slate-950/40 rounded-xl border border-slate-800">
                No chunks generated yet.
              </div>
            ) : (
              <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                {doc.chunks.map((chunk) => (
                  <div
                    key={chunk.id}
                    className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 space-y-1.5"
                  >
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-mono font-bold text-sky-400">
                        Chunk #{chunk.chunk_index + 1}
                      </span>
                      <div className="flex items-center gap-3 text-slate-500 font-mono">
                        <span>Page {chunk.page_number || 1}</span>
                        <span>{chunk.character_count} chars</span>
                      </div>
                    </div>
                    <p className="text-xs text-slate-300 font-mono leading-relaxed bg-slate-900/60 p-2 rounded-lg border border-slate-800/60 line-clamp-3">
                      {chunk.content}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </Modal>
  );
}
