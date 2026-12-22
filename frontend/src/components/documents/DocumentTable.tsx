'use client';

import React, { useState } from 'react';
import {
  FileText,
  FileCode,
  FileSpreadsheet,
  Eye,
  RotateCw,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  Clock,
  RefreshCw,
} from 'lucide-react';
import { DocumentItem } from '../../services/documents';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Modal } from '../ui/Modal';

export interface DocumentTableProps {
  documents: DocumentItem[];
  onViewDetails: (documentId: string) => void;
  onReprocess: (documentId: string) => Promise<void>;
  onDelete: (documentId: string) => Promise<void>;
  isLoading?: boolean;
}

export function DocumentTable({
  documents,
  onViewDetails,
  onReprocess,
  onDelete,
  isLoading = false,
}: DocumentTableProps) {
  const [deleteModalDoc, setDeleteModalDoc] = useState<DocumentItem | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [reprocessingId, setReprocessingId] = useState<string | null>(null);

  const handleDeleteConfirm = async () => {
    if (!deleteModalDoc) return;
    setIsDeleting(true);
    try {
      await onDelete(deleteModalDoc.id);
      setDeleteModalDoc(null);
    } catch (err) {
      console.error('Delete failed:', err);
    } finally {
      setIsDeleting(false);
    }
  };

  const handleReprocessClick = async (docId: string) => {
    setReprocessingId(docId);
    try {
      await onReprocess(docId);
    } catch (err) {
      console.error('Reprocess failed:', err);
    } finally {
      setReprocessingId(null);
    }
  };

  const getFileIcon = (fileType: string) => {
    switch (fileType) {
      case 'PDF':
        return <FileText className="w-4 h-4 text-rose-400" />;
      case 'DOCX':
        return <FileText className="w-4 h-4 text-sky-400" />;
      case 'MD':
        return <FileCode className="w-4 h-4 text-purple-400" />;
      case 'TXT':
      default:
        return <FileSpreadsheet className="w-4 h-4 text-emerald-400" />;
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'COMPLETED':
        return (
          <Badge variant="success">
            <CheckCircle2 className="w-3 h-3 mr-1" /> Ready
          </Badge>
        );
      case 'PROCESSING':
        return (
          <Badge variant="warning">
            <RefreshCw className="w-3 h-3 mr-1 animate-spin" /> Processing...
          </Badge>
        );
      case 'FAILED':
        return (
          <Badge variant="danger">
            <AlertTriangle className="w-3 h-3 mr-1" /> Failed
          </Badge>
        );
      case 'UPLOADED':
      default:
        return (
          <Badge variant="default">
            <Clock className="w-3 h-3 mr-1" /> Uploaded
          </Badge>
        );
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  if (isLoading) {
    return (
      <div className="p-8 text-center text-xs text-slate-500 font-mono">
        Loading knowledge base documents...
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <div className="p-12 text-center border border-dashed border-slate-800 rounded-2xl bg-slate-900/40">
        <FileText className="w-8 h-8 text-slate-600 mx-auto mb-3" />
        <h3 className="text-sm font-bold text-slate-300">No documents found</h3>
        <p className="text-xs text-slate-500 mt-1 max-w-sm mx-auto">
          Upload documents above to populate your workspace knowledge base for RAG ingestion.
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-900/60 shadow-xl">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-950/80 uppercase text-[10px] tracking-wider text-slate-500 font-semibold border-b border-slate-800">
            <tr>
              <th scope="col" className="py-3.5 px-4">Document Name</th>
              <th scope="col" className="py-3.5 px-3">Type</th>
              <th scope="col" className="py-3.5 px-3">Size</th>
              <th scope="col" className="py-3.5 px-3">Status</th>
              <th scope="col" className="py-3.5 px-3">Chunks</th>
              <th scope="col" className="py-3.5 px-3">Uploaded</th>
              <th scope="col" className="py-3.5 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {documents.map((doc) => (
              <tr
                key={doc.id}
                className="hover:bg-slate-800/40 transition-colors duration-150"
              >
                {/* Filename & Icon */}
                <td className="py-3.5 px-4 font-medium text-slate-100">
                  <div className="flex items-center gap-2.5 max-w-xs truncate">
                    <div className="p-1.5 rounded-lg bg-slate-950 border border-slate-800 shrink-0">
                      {getFileIcon(doc.file_type)}
                    </div>
                    <span className="truncate" title={doc.original_filename}>
                      {doc.original_filename}
                    </span>
                  </div>
                </td>

                {/* File Type */}
                <td className="py-3.5 px-3">
                  <span className="font-mono text-[11px] font-semibold text-slate-400 bg-slate-950 px-2 py-0.5 rounded border border-slate-800">
                    {doc.file_type}
                  </span>
                </td>

                {/* File Size */}
                <td className="py-3.5 px-3 font-mono text-[11px] text-slate-400">
                  {formatFileSize(doc.file_size)}
                </td>

                {/* Status */}
                <td className="py-3.5 px-3">{getStatusBadge(doc.status)}</td>

                {/* Chunks */}
                <td className="py-3.5 px-3 font-mono text-[11px] text-sky-400 font-bold">
                  {doc.chunk_count ?? 0}
                </td>

                {/* Uploaded Date */}
                <td className="py-3.5 px-3 text-[11px] text-slate-400">
                  {new Date(doc.created_at).toLocaleDateString()}
                </td>

                {/* Actions */}
                <td className="py-3.5 px-4 text-right">
                  <div className="flex items-center justify-end gap-1.5">
                    {/* View Details */}
                    <button
                      onClick={() => onViewDetails(doc.id)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors"
                      title="Inspect Document Metadata & Chunks"
                    >
                      <Eye className="w-4 h-4" />
                    </button>

                    {/* Reprocess */}
                    <button
                      onClick={() => handleReprocessClick(doc.id)}
                      disabled={reprocessingId === doc.id || doc.status === 'PROCESSING'}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-sky-400 hover:bg-sky-500/10 transition-colors disabled:opacity-40"
                      title="Reprocess Document"
                    >
                      <RotateCw
                        className={`w-4 h-4 ${
                          reprocessingId === doc.id ? 'animate-spin text-sky-400' : ''
                        }`}
                      />
                    </button>

                    {/* Delete */}
                    <button
                      onClick={() => setDeleteModalDoc(doc)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
                      title="Delete Document"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Delete Confirmation Modal */}
      {deleteModalDoc && (
        <Modal
          isOpen={!!deleteModalDoc}
          onClose={() => setDeleteModalDoc(null)}
          title="Delete document?"
          description="This will remove the document, its chunks, and its search index. This action cannot be undone."
          maxWidth="md"
        >
          <div className="space-y-4 pt-2">
            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center gap-3">
              <div className="p-2 rounded-lg bg-rose-500/10 text-rose-400">
                <Trash2 className="w-5 h-5" />
              </div>
              <div>
                <div className="text-xs font-bold text-slate-100">
                  {deleteModalDoc.original_filename}
                </div>
                <div className="text-[10px] text-slate-500">
                  {deleteModalDoc.chunk_count || 0} chunks indexed in ChromaDB
                </div>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <Button
                variant="ghost"
                onClick={() => setDeleteModalDoc(null)}
                disabled={isDeleting}
              >
                Cancel
              </Button>
              <Button
                variant="danger"
                onClick={handleDeleteConfirm}
                isLoading={isDeleting}
              >
                Delete Document
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </>
  );
}
