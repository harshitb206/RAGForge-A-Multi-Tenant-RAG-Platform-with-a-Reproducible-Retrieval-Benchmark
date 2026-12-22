'use client';

import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, CheckCircle2, AlertCircle, X } from 'lucide-react';
import { Button } from '../ui/Button';

export interface FileUploaderProps {
  onUpload: (file: File) => Promise<void>;
  isUploading: boolean;
  maxSizeMB?: number;
}

const ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.txt', '.md'];

export function FileUploader({
  onUpload,
  isUploading,
  maxSizeMB = 25,
}: FileUploaderProps) {
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const validateFile = (file: File): boolean => {
    setError(null);
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      setError(`File format '${ext}' not supported. Allowed formats: PDF, DOCX, TXT, MD.`);
      return false;
    }
    const maxBytes = maxSizeMB * 1024 * 1024;
    if (file.size > maxBytes) {
      setError(`File size (${(file.size / 1024 / 1024).toFixed(1)}MB) exceeds maximum limit of ${maxSizeMB}MB.`);
      return false;
    }
    return true;
  };

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const file = files[0];
    if (validateFile(file)) {
      setSelectedFile(file);
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFiles(e.dataTransfer.files);
    }
  };

  const handleStartUpload = async () => {
    if (!selectedFile) return;
    try {
      await onUpload(selectedFile);
      setSelectedFile(null);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Upload failed.');
    }
  };

  return (
    <div className="w-full space-y-4">
      {/* Drag and Drop Zone */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`relative flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-all cursor-pointer ${
          dragActive
            ? 'border-sky-500 bg-sky-500/10 scale-[1.01]'
            : 'border-slate-800 bg-slate-900/40 hover:border-slate-700 hover:bg-slate-900/70'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt,.md"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />

        <div className="p-3 rounded-2xl bg-sky-500/10 text-sky-400 border border-sky-500/20 mb-3">
          <UploadCloud className="w-8 h-8" />
        </div>

        <h3 className="text-base font-bold text-slate-100 mb-1">
          Drag & drop your document here
        </h3>
        <p className="text-xs text-slate-400 mb-4">
          Supports <span className="font-semibold text-slate-200">PDF, DOCX, TXT, Markdown</span> files up to {maxSizeMB}MB
        </p>

        <span className="inline-flex items-center gap-1 text-xs font-semibold text-sky-400 bg-sky-500/10 px-3 py-1.5 rounded-xl border border-sky-500/20">
          Browse Files from Computer
        </span>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl bg-rose-500/10 p-3 border border-rose-500/20 text-xs text-rose-400">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Selected File Confirmation Box */}
      {selectedFile && !error && (
        <div className="flex items-center justify-between p-4 rounded-xl bg-slate-900 border border-slate-800 shadow-lg animate-in fade-in duration-150">
          <div className="flex items-center gap-3 truncate pr-4">
            <div className="p-2 rounded-lg bg-sky-500/10 text-sky-400 shrink-0">
              <FileText className="w-5 h-5" />
            </div>
            <div className="truncate text-left">
              <div className="text-xs font-bold text-slate-100 truncate">
                {selectedFile.name}
              </div>
              <div className="text-[10px] text-slate-400">
                {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => setSelectedFile(null)}
              disabled={isUploading}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
              title="Cancel Selection"
            >
              <X className="w-4 h-4" />
            </button>

            <Button
              onClick={handleStartUpload}
              isLoading={isUploading}
              size="sm"
            >
              Start Ingestion
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
