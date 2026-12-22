'use client';

import React, { useState } from 'react';
import { AppShell } from '../../components/layout/AppShell';
import { useAuth } from '../../context/AuthContext';
import { useWorkspace } from '../../context/WorkspaceContext';
import { PageHeader } from '../../components/ui/PageHeader';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../../components/ui/Card';
import { Badge } from '../../components/ui/Badge';
import { Input } from '../../components/ui/Input';
import { Button } from '../../components/ui/Button';
import { User, Layers, Cpu, ShieldCheck, Check } from 'lucide-react';

export default function SettingsPage() {
  const { user } = useAuth();
  const { activeWorkspace } = useWorkspace();

  const [llmProvider, setLlmProvider] = useState('ollama');
  const [embeddingModel, setEmbeddingModel] = useState('all-MiniLM-L6-v2');
  const [vectorStore, setVectorStore] = useState('chroma');
  const [chunkSize, setChunkSize] = useState('512');
  const [chunkOverlap, setChunkOverlap] = useState('50');
  const [savedSuccess, setSavedSuccess] = useState(false);

  const handleSaveSettings = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 3000);
  };

  return (
    <AppShell>
      <PageHeader
        title="Settings & System Configuration"
        description="Manage your user profile, active workspace parameters, and AI model provider configurations."
        activeWorkspaceName={activeWorkspace?.name}
      />

      {savedSuccess && (
        <div className="mb-6 flex items-center gap-2 rounded-2xl bg-emerald-500/10 p-4 border border-emerald-500/20 text-sm text-emerald-400">
          <Check className="w-4 h-4 shrink-0" />
          <span>Interface and provider preferences updated locally.</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: User & Workspace Cards */}
        <div className="space-y-6 lg:col-span-1">
          {/* User Profile Info */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <User className="w-4 h-4 text-sky-400" />
                <CardTitle>User Profile</CardTitle>
              </div>
              <CardDescription>Authenticated user account details.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div>
                <span className="text-slate-500 block uppercase tracking-wider font-semibold text-[10px]">
                  Full Name
                </span>
                <span className="font-semibold text-slate-200">{user?.name}</span>
              </div>
              <div>
                <span className="text-slate-500 block uppercase tracking-wider font-semibold text-[10px]">
                  Email Address
                </span>
                <span className="font-semibold text-slate-200">{user?.email}</span>
              </div>
              <div>
                <span className="text-slate-500 block uppercase tracking-wider font-semibold text-[10px]">
                  User ID
                </span>
                <span className="font-mono text-slate-400 text-[11px]">{user?.id}</span>
              </div>
              <div className="pt-2 border-t border-slate-800 flex items-center justify-between">
                <span className="text-slate-400 font-medium">Account Status</span>
                <Badge variant="success" size="sm">
                  Active
                </Badge>
              </div>
            </CardContent>
          </Card>

          {/* Active Workspace Info */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-sky-400" />
                <CardTitle>Active Workspace</CardTitle>
              </div>
              <CardDescription>Current workspace parameters & member role.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {activeWorkspace ? (
                <>
                  <div>
                    <span className="text-slate-500 block uppercase tracking-wider font-semibold text-[10px]">
                      Workspace Name
                    </span>
                    <span className="font-semibold text-slate-200">{activeWorkspace.name}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block uppercase tracking-wider font-semibold text-[10px]">
                      Description
                    </span>
                    <span className="text-slate-400">
                      {activeWorkspace.description || 'No description provided.'}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500 block uppercase tracking-wider font-semibold text-[10px]">
                      Workspace ID
                    </span>
                    <span className="font-mono text-slate-400 text-[11px]">
                      {activeWorkspace.id}
                    </span>
                  </div>
                  <div className="pt-2 border-t border-slate-800 flex items-center justify-between">
                    <span className="text-slate-400 font-medium">Your Role</span>
                    <Badge
                      variant={activeWorkspace.role === 'OWNER' ? 'primary' : 'default'}
                      size="sm"
                    >
                      {activeWorkspace.role}
                    </Badge>
                  </div>
                </>
              ) : (
                <p className="text-slate-500 italic">No active workspace selected.</p>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Column: Provider & System Preferences */}
        <div className="lg:col-span-2">
          <form onSubmit={handleSaveSettings}>
            <Card className="mb-6">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Cpu className="w-4 h-4 text-sky-400" />
                  <CardTitle>Provider & Model Settings</CardTitle>
                </div>
                <CardDescription>
                  Configure local vs hosted LLMs, embedding models, and vector database engines.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                    Default LLM Provider
                  </label>
                  <select
                    value={llmProvider}
                    onChange={(e) => setLlmProvider(e.target.value)}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 px-4 py-2.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
                  >
                    <option value="ollama">Local Ollama (llama3.2) - $0.00 / Free First</option>
                    <option value="openai">OpenAI API (gpt-4o-mini)</option>
                    <option value="gemini">Google Gemini API (gemini-1.5-flash)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                    Embedding Model Provider
                  </label>
                  <select
                    value={embeddingModel}
                    onChange={(e) => setEmbeddingModel(e.target.value)}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 px-4 py-2.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
                  >
                    <option value="all-MiniLM-L6-v2">
                      SentenceTransformers (all-MiniLM-L6-v2) - Local CPU/MPS
                    </option>
                    <option value="bge-small-en-v1.5">
                      SentenceTransformers (bge-small-en-v1.5) - Local CPU/MPS
                    </option>
                    <option value="openai-small">
                      Hosted OpenAI (text-embedding-3-small)
                    </option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                    Vector Database Store
                  </label>
                  <select
                    value={vectorStore}
                    onChange={(e) => setVectorStore(e.target.value)}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 px-4 py-2.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
                  >
                    <option value="chroma">Local ChromaDB (Persistent File Storage)</option>
                    <option value="qdrant">Managed Qdrant Vector Store</option>
                  </select>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                  <Input
                    label="Default Chunk Size (Tokens)"
                    type="number"
                    value={chunkSize}
                    onChange={(e) => setChunkSize(e.target.value)}
                  />
                  <Input
                    label="Chunk Overlap (Tokens)"
                    type="number"
                    value={chunkOverlap}
                    onChange={(e) => setChunkOverlap(e.target.value)}
                  />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-sky-400" />
                  <CardTitle>Interface & Security Preferences</CardTitle>
                </div>
                <CardDescription>System theme and telemetry options.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/60 border border-slate-800">
                  <div>
                    <div className="text-xs font-semibold text-slate-200">Dark Technical Theme</div>
                    <div className="text-[11px] text-slate-400">High-contrast dark mode palette enabled for research workflow.</div>
                  </div>
                  <Badge variant="success" size="sm">
                    Enabled
                  </Badge>
                </div>

                <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/60 border border-slate-800">
                  <div>
                    <div className="text-xs font-semibold text-slate-200">Detailed Telemetry Logging</div>
                    <div className="text-[11px] text-slate-400">Log latency breakdown, token usage, and strategy routing metrics.</div>
                  </div>
                  <Badge variant="primary" size="sm">
                    Enabled
                  </Badge>
                </div>

                <div className="pt-2 flex justify-end">
                  <Button type="submit">Save Preferences</Button>
                </div>
              </CardContent>
            </Card>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
