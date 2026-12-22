'use client';

import React, { useEffect, useState } from 'react';
import { AppShell } from '../../../components/layout/AppShell';
import { PageHeader } from '../../../components/ui/PageHeader';
import { Card } from '../../../components/ui/Card';
import { Button } from '../../../components/ui/Button';
import { Input } from '../../../components/ui/Input';
import { Badge } from '../../../components/ui/Badge';
import { Key, Plus, Trash2, Copy, Check } from 'lucide-react';
import {
  APIKeyCreateResponse,
  APIKeyRead,
  createApiKey,
  listApiKeys,
  revokeApiKey,
} from '../../../services/platform';

export default function APIKeysPage() {
  const [keys, setKeys] = useState<APIKeyRead[]>([]);
  const [loading, setLoading] = useState(false);
  const [name, setName] = useState('');
  const [newKey, setNewKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadKeys();
  }, []);

  const loadKeys = async () => {
    setLoading(true);
    try {
      const data = await listApiKeys();
      setKeys(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load API keys');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    try {
      const resp: APIKeyCreateResponse = await createApiKey(name);
      setNewKey(resp.key);
      setName('');
      loadKeys();
    } catch (err: any) {
      setError(err.message || 'Failed to generate API key');
    }
  };

  const handleRevoke = async (keyId: string) => {
    try {
      await revokeApiKey(keyId);
      loadKeys();
    } catch (err: any) {
      setError(err.message || 'Failed to revoke key');
    }
  };

  const handleCopy = () => {
    if (newKey) {
      navigator.clipboard.writeText(newKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <PageHeader
          title="API Key Management"
          description="Generate and manage secure rf_live_ API keys for external program access (Phase 13)"
        />

        {error && (
          <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-lg text-rose-400 text-sm">
            {error}
          </div>
        )}

        {newKey && (
          <div className="p-4 bg-amber-500/10 border border-amber-500/30 rounded-xl space-y-2 text-amber-200 text-sm">
            <div className="font-semibold text-amber-400">
              ⚠️ Save your API Key immediately! It will NEVER be shown again.
            </div>
            <div className="flex items-center gap-2">
              <code className="bg-slate-950 p-2 rounded-lg font-mono text-xs text-sky-400 flex-1 break-all select-all">
                {newKey}
              </code>
              <Button size="sm" variant="secondary" onClick={handleCopy}>
                {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
              </Button>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-1 p-6 space-y-4">
            <h3 className="text-lg font-semibold text-slate-100 flex items-center gap-2">
              <Plus className="w-5 h-5 text-sky-400" /> Generate API Key
            </h3>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Key Name / Description</label>
                <Input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Production RAG Service"
                  required
                />
              </div>
              <Button type="submit" variant="primary" className="w-full">
                Generate API Key
              </Button>
            </form>
          </Card>

          <Card className="lg:col-span-2 p-6">
            <h3 className="text-lg font-semibold text-slate-100 mb-4 flex items-center gap-2">
              <Key className="w-5 h-5 text-sky-400" /> Active API Keys ({keys.length})
            </h3>
            {loading ? (
              <p className="text-slate-400 text-sm">Loading keys...</p>
            ) : keys.length === 0 ? (
              <p className="text-slate-400 text-sm">No API keys generated yet.</p>
            ) : (
              <div className="space-y-3">
                {keys.map((k) => (
                  <div
                    key={k.id}
                    className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex items-center justify-between"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-slate-200">{k.name}</span>
                        <Badge variant={k.is_revoked ? 'danger' : 'success'}>
                          {k.is_revoked ? 'Revoked' : 'Active'}
                        </Badge>
                      </div>
                      <div className="text-xs text-slate-400 font-mono mt-1">
                        Prefix: <code className="text-sky-400">{k.key_prefix}...</code>
                      </div>
                      <div className="text-[10px] text-slate-500 mt-1">
                        Created {new Date(k.created_at).toLocaleDateString()}
                        {k.last_used_at && ` • Last used ${new Date(k.last_used_at).toLocaleDateString()}`}
                      </div>
                    </div>
                    {!k.is_revoked && (
                      <button
                        onClick={() => handleRevoke(k.id)}
                        className="text-rose-400 hover:text-rose-300 transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
