'use client';

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { AppShell } from '../../components/layout/AppShell';
import { useWorkspace } from '../../context/WorkspaceContext';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { FileUploader } from '../../components/documents/FileUploader';
import { DocumentTable } from '../../components/documents/DocumentTable';
import { DocumentDetailModal } from '../../components/documents/DocumentDetailModal';
import {
  documentService,
  DocumentItem,
  DocumentDetail,
} from '../../services/documents';
import { FileText, Database, Layers, CheckCircle2, AlertCircle } from 'lucide-react';

export default function DocumentsPage() {
  const { activeWorkspace } = useWorkspace();
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Inspection modal state
  const [selectedDocDetail, setSelectedDocDetail] = useState<DocumentDetail | null>(null);
  const [isDetailOpen, setIsDetailOpen] = useState<boolean>(false);
  const [isDetailLoading, setIsDetailLoading] = useState<boolean>(false);

  const activeWorkspaceId = activeWorkspace?.id;

  const fetchDocuments = useCallback(async () => {
    if (!activeWorkspaceId) return;
    try {
      setError(null);
      const docs = await documentService.listDocuments(activeWorkspaceId);
      setDocuments(docs);
    } catch (err: any) {
      console.error('Failed to fetch documents:', err);
      setError(err.message || 'Failed to load knowledge base documents.');
    } finally {
      setIsLoading(false);
    }
  }, [activeWorkspaceId]);

  useEffect(() => {
    if (activeWorkspaceId) {
      setIsLoading(true);
      fetchDocuments();
    }
  }, [activeWorkspaceId, fetchDocuments]);

  // Status Polling Interval for Processing Documents
  useEffect(() => {
    const hasProcessing = documents.some((doc) => doc.status === 'PROCESSING');
    if (!hasProcessing || !activeWorkspaceId) return;

    const timer = setInterval(() => {
      fetchDocuments();
    }, 3000);

    return () => clearInterval(timer);
  }, [documents, activeWorkspaceId, fetchDocuments]);

  const handleUpload = async (file: File) => {
    if (!activeWorkspaceId) return;
    setIsUploading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const newDoc = await documentService.uploadDocument(activeWorkspaceId, file);
      setSuccessMsg(`'${file.name}' uploaded successfully. Ingestion in progress.`);
      await fetchDocuments();
    } catch (err: any) {
      setError(err.message || 'Failed to upload document.');
      throw err;
    } finally {
      setIsUploading(false);
    }
  };

  const handleDelete = async (documentId: string) => {
    if (!activeWorkspaceId) return;
    setError(null);
    try {
      await documentService.deleteDocument(documentId, activeWorkspaceId);
      setSuccessMsg('Document deleted successfully.');
      setDocuments((prev) => prev.filter((d) => d.id !== documentId));
    } catch (err: any) {
      setError(err.message || 'Failed to delete document.');
    }
  };

  const handleReprocess = async (documentId: string) => {
    if (!activeWorkspaceId) return;
    setError(null);
    try {
      await documentService.reprocessDocument(documentId, activeWorkspaceId);
      setSuccessMsg('Document reprocessing queued.');
      await fetchDocuments();
    } catch (err: any) {
      setError(err.message || 'Failed to reprocess document.');
    }
  };

  const handleViewDetails = async (documentId: string) => {
    if (!activeWorkspaceId) return;
    setIsDetailOpen(true);
    setIsDetailLoading(true);
    setSelectedDocDetail(null);
    try {
      const detail = await documentService.getDocumentDetail(documentId, activeWorkspaceId);
      setSelectedDocDetail(detail);
    } catch (err: any) {
      setError(err.message || 'Failed to load document detail.');
      setIsDetailOpen(false);
    } finally {
      setIsDetailLoading(false);
    }
  };

  // Stats calculation
  const totalDocs = documents.length;
  const totalChunks = documents.reduce((acc, doc) => acc + (doc.chunk_count || 0), 0);
  const completedDocs = documents.filter((d) => d.status === 'COMPLETED').length;

  return (
    <AppShell>
      <PageHeader
        title="Knowledge Base"
        description="Upload documents, extract structure, recursive-chunk content, and index into ChromaDB."
        activeWorkspaceName={activeWorkspace?.name}
      />

      {/* Notifications */}
      {error && (
        <div className="mb-6 flex items-center justify-between p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-xs text-rose-400">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button onClick={() => setError(null)} className="text-slate-400 hover:text-white">
            Dismiss
          </button>
        </div>
      )}

      {successMsg && (
        <div className="mb-6 flex items-center justify-between p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-400">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{successMsg}</span>
          </div>
          <button onClick={() => setSuccessMsg(null)} className="text-slate-400 hover:text-white">
            Dismiss
          </button>
        </div>
      )}

      {/* Stats Header Bar */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between mb-2">
              <div className="p-2 rounded-xl bg-sky-500/10 text-sky-400">
                <FileText className="w-5 h-5" />
              </div>
              <Badge variant="primary">{completedDocs}/{totalDocs} Ready</Badge>
            </div>
            <CardTitle>Total Documents</CardTitle>
            <CardDescription>
              Stored in PostgreSQL & workspace directory.
            </CardDescription>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between mb-2">
              <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-400">
                <Layers className="w-5 h-5" />
              </div>
              <Badge variant="purple">{totalChunks} Chunks</Badge>
            </div>
            <CardTitle>Vector Chunks</CardTitle>
            <CardDescription>
              Recursive character split with 800 size & 120 overlap.
            </CardDescription>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between mb-2">
              <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400">
                <Database className="w-5 h-5" />
              </div>
              <Badge variant="success">ChromaDB Isolated</Badge>
            </div>
            <CardTitle>Vector Collection</CardTitle>
            <CardDescription>
              Local SentenceTransformers embedding index.
            </CardDescription>
          </CardHeader>
        </Card>
      </div>

      {/* Document Uploader Area */}
      <div className="mb-8">
        <h3 className="text-sm font-bold text-slate-200 mb-3">Upload Document</h3>
        <FileUploader onUpload={handleUpload} isUploading={isUploading} maxSizeMB={25} />
      </div>

      {/* Document Knowledge Base Table */}
      <div>
        <h3 className="text-sm font-bold text-slate-200 mb-3">Knowledge Base Documents</h3>
        <DocumentTable
          documents={documents}
          onViewDetails={handleViewDetails}
          onReprocess={handleReprocess}
          onDelete={handleDelete}
          isLoading={isLoading}
        />
      </div>

      {/* Document Detail Modal */}
      <DocumentDetailModal
        documentDetail={selectedDocDetail}
        isOpen={isDetailOpen}
        onClose={() => setIsDetailOpen(false)}
        isLoading={isDetailLoading}
      />
    </AppShell>
  );
}
