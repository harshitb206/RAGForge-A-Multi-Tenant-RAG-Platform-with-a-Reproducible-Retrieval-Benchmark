import React, { useState } from 'react';
import { ConversationResponse } from '../../services/chat';
import { Plus, MessageSquare, Trash2, Edit3, Check, X, Sparkles } from 'lucide-react';
import { Button } from '../ui/Button';

interface ChatSidebarProps {
  conversations: ConversationResponse[];
  activeConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onCreateNewChat: () => void;
  onRenameConversation: (id: string, newTitle: string) => void;
  onDeleteConversation: (id: string) => void;
  isLoading: boolean;
}

export const ChatSidebar: React.FC<ChatSidebarProps> = ({
  conversations,
  activeConversationId,
  onSelectConversation,
  onCreateNewChat,
  onRenameConversation,
  onDeleteConversation,
  isLoading,
}) => {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState('');

  const handleStartRename = (conv: ConversationResponse, e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(conv.id);
    setEditTitle(conv.title);
  };

  const handleSaveRename = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (editTitle.trim()) {
      onRenameConversation(id, editTitle.trim());
    }
    setEditingId(null);
  };

  const handleCancelRename = (e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(null);
  };

  const handleDelete = (id: string, title: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirm(`Delete conversation "${title}"?`)) {
      onDeleteConversation(id);
    }
  };

  return (
    <div className="w-full md:w-72 lg:w-80 shrink-0 flex flex-col bg-slate-900/70 border border-slate-800 rounded-2xl p-3 h-[calc(100vh-140px)] shadow-xl">
      {/* New Chat Button */}
      <Button
        onClick={onCreateNewChat}
        disabled={isLoading}
        className="w-full justify-center gap-2 bg-sky-500 hover:bg-sky-400 text-white font-semibold py-2.5 rounded-xl shadow-lg shadow-sky-500/20 mb-3 transition-all"
      >
        <Plus className="w-4 h-4" />
        <span>New Conversation</span>
      </Button>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto space-y-1 pr-1 custom-scrollbar">
        {conversations.length === 0 ? (
          <div className="py-8 text-center text-xs text-slate-500 px-4">
            <MessageSquare className="w-6 h-6 mx-auto mb-2 text-slate-600 opacity-60" />
            <p>No conversations yet.</p>
            <p className="text-[11px] text-slate-600 mt-1">Click "+ New Conversation" to start.</p>
          </div>
        ) : (
          conversations.map((conv) => {
            const isActive = conv.id === activeConversationId;
            const isEditing = editingId === conv.id;

            return (
              <div
                key={conv.id}
                onClick={() => !isEditing && onSelectConversation(conv.id)}
                className={`group relative flex items-center justify-between p-3 rounded-xl cursor-pointer border transition-all ${
                  isActive
                    ? 'bg-sky-500/10 border-sky-500/40 text-sky-300 font-medium shadow-sm'
                    : 'bg-transparent border-transparent hover:bg-slate-800/60 text-slate-300 hover:text-slate-100'
                }`}
              >
                <div className="flex items-center gap-2.5 min-w-0 flex-1 pr-2">
                  <MessageSquare className={`w-4 h-4 shrink-0 ${isActive ? 'text-sky-400' : 'text-slate-500'}`} />
                  
                  {isEditing ? (
                    <input
                      type="text"
                      autoFocus
                      value={editTitle}
                      onChange={(e) => setEditTitle(e.target.value)}
                      onClick={(e) => e.stopPropagation()}
                      className="w-full bg-slate-950 border border-sky-500 text-xs text-slate-100 rounded px-1.5 py-0.5 focus:outline-none"
                    />
                  ) : (
                    <span className="text-xs truncate font-medium">{conv.title}</span>
                  )}
                </div>

                {/* Actions */}
                {isEditing ? (
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      onClick={(e) => handleSaveRename(conv.id, e)}
                      className="p-1 text-emerald-400 hover:text-emerald-300"
                    >
                      <Check className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={handleCancelRename}
                      className="p-1 text-rose-400 hover:text-rose-300"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ) : (
                  <div className="hidden group-hover:flex items-center gap-1 shrink-0 bg-slate-900/90 px-1 py-0.5 rounded-lg border border-slate-800">
                    <button
                      onClick={(e) => handleStartRename(conv, e)}
                      className="p-1 text-slate-400 hover:text-sky-400 transition-colors"
                      title="Rename"
                    >
                      <Edit3 className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={(e) => handleDelete(conv.id, conv.title, e)}
                      className="p-1 text-slate-400 hover:text-rose-400 transition-colors"
                      title="Delete"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
