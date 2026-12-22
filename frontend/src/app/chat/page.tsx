'use client';

import React, { useState, useEffect, useRef } from 'react';
import { AppShell } from '../../components/layout/AppShell';
import { useWorkspace } from '../../context/WorkspaceContext';
import { PageHeader } from '../../components/ui/PageHeader';
import { ChatSidebar } from '../../components/chat/ChatSidebar';
import { MessageBubble } from '../../components/chat/MessageBubble';
import { ChatComposer } from '../../components/chat/ChatComposer';
import { SourcePreviewModal } from '../../components/chat/SourcePreviewModal';
import { chatService, ConversationResponse, MessageResponse, CitationResponse } from '../../services/chat';
import { EmptyState } from '../../components/ui/EmptyState';
import { MessageSquare, Sparkles, Bot, AlertCircle } from 'lucide-react';

export default function ChatPage() {
  const { activeWorkspace } = useWorkspace();

  const [conversations, setConversations] = useState<ConversationResponse[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageResponse[]>([]);
  const [selectedCitation, setSelectedCitation] = useState<CitationResponse | null>(null);

  const [isLoadingConvs, setIsLoadingConvs] = useState(false);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState('');

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // 1. Fetch Conversations when active workspace changes
  useEffect(() => {
    if (!activeWorkspace) {
      setConversations([]);
      setActiveConversationId(null);
      setMessages([]);
      return;
    }

    const loadConversations = async () => {
      setIsLoadingConvs(true);
      setError('');
      try {
        const res = await chatService.listConversations(activeWorkspace.id);
        setConversations(res.conversations);
        if (res.conversations.length > 0) {
          setActiveConversationId(res.conversations[0].id);
        } else {
          setActiveConversationId(null);
          setMessages([]);
        }
      } catch (err: any) {
        setError(err.message || 'Failed to load workspace conversations.');
      } finally {
        setIsLoadingConvs(false);
      }
    };

    loadConversations();
  }, [activeWorkspace?.id]);

  // 2. Fetch Messages when active conversation changes
  useEffect(() => {
    if (!activeWorkspace || !activeConversationId) {
      setMessages([]);
      return;
    }

    const loadMessages = async () => {
      setIsLoadingMessages(true);
      try {
        const conv = await chatService.getConversation(activeConversationId, activeWorkspace.id);
        setMessages(conv.messages || []);
      } catch (err: any) {
        setError(err.message || 'Failed to load conversation history.');
      } finally {
        setIsLoadingMessages(false);
      }
    };

    loadMessages();
  }, [activeConversationId, activeWorkspace?.id]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isSending]);

  // Handle New Conversation Creation
  const handleCreateNewChat = async () => {
    if (!activeWorkspace) return;
    setIsSending(true);
    setError('');
    try {
      const newConv = await chatService.createConversation(activeWorkspace.id);
      setConversations((prev) => [newConv, ...prev]);
      setActiveConversationId(newConv.id);
      setMessages([]);
    } catch (err: any) {
      setError(err.message || 'Failed to create conversation.');
    } finally {
      setIsSending(false);
    }
  };

  // Handle Sending Chat Message
  const handleSendMessage = async (
    text: string,
    strategy?: any,
    rerankingEnabled?: boolean,
    adaptiveEnabled?: boolean,
    compressionEnabled?: boolean,
    verificationEnabled?: boolean
  ) => {
    if (!activeWorkspace) return;
    setError('');

    let currentConvId = activeConversationId;

    // Auto-create conversation if none selected
    if (!currentConvId) {
      try {
        const newConv = await chatService.createConversation(activeWorkspace.id);
        setConversations((prev) => [newConv, ...prev]);
        setActiveConversationId(newConv.id);
        currentConvId = newConv.id;
      } catch (err: any) {
        setError(err.message || 'Failed to initialize conversation.');
        return;
      }
    }

    // Optimistic User Message
    const tempUserMsg: MessageResponse = {
      id: `temp-${Date.now()}`,
      conversation_id: currentConvId,
      role: 'USER',
      content: text,
      created_at: new Date().toISOString(),
      citations: [],
    };

    setMessages((prev) => [...prev, tempUserMsg]);
    setIsSending(true);

    try {
      const res = await chatService.sendMessage(
        activeWorkspace.id,
        currentConvId,
        text,
        strategy,
        rerankingEnabled,
        adaptiveEnabled,
        compressionEnabled,
        verificationEnabled
      );
      // Replace messages with server messages
      setMessages((prev) =>
        prev.filter((m) => m.id !== tempUserMsg.id).concat([res.user_message, res.assistant_message])
      );

      // Refresh conversations list to update title if changed
      const convListRes = await chatService.listConversations(activeWorkspace.id);
      setConversations(convListRes.conversations);
    } catch (err: any) {
      setError(err.message || 'Failed to process chat message.');
      // Remove optimistic message on failure
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));
    } finally {
      setIsSending(false);
    }
  };

  const handleRenameConversation = async (id: string, newTitle: string) => {
    if (!activeWorkspace) return;
    try {
      const updated = await chatService.updateConversation(id, activeWorkspace.id, newTitle);
      setConversations((prev) => prev.map((c) => (c.id === id ? updated : c)));
    } catch (err: any) {
      setError(err.message || 'Failed to rename conversation.');
    }
  };

  const handleDeleteConversation = async (id: string) => {
    if (!activeWorkspace) return;
    try {
      await chatService.deleteConversation(id, activeWorkspace.id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (activeConversationId === id) {
        const remaining = conversations.filter((c) => c.id !== id);
        setActiveConversationId(remaining.length > 0 ? remaining[0].id : null);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to delete conversation.');
    }
  };

  const activeConvTitle = conversations.find((c) => c.id === activeConversationId)?.title || 'Conversational RAG';

  return (
    <AppShell>
      <PageHeader
        title="Conversational RAG"
        description="Interact with your workspace knowledge base with multi-turn conversation context and grounded inline citations."
        activeWorkspaceName={activeWorkspace?.name}
      />

      {error && (
        <div className="mb-4 rounded-2xl bg-rose-500/10 p-3.5 border border-rose-500/20 text-xs text-rose-400 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Main Chat Layout */}
      <div className="flex flex-col md:flex-row gap-4 h-[calc(100vh-210px)]">
        {/* Sidebar */}
        <ChatSidebar
          conversations={conversations}
          activeConversationId={activeConversationId}
          onSelectConversation={setActiveConversationId}
          onCreateNewChat={handleCreateNewChat}
          onRenameConversation={handleRenameConversation}
          onDeleteConversation={handleDeleteConversation}
          isLoading={isLoadingConvs}
        />

        {/* Chat Area */}
        <div className="flex-1 flex flex-col bg-slate-950/60 border border-slate-800 rounded-2xl p-4 overflow-hidden shadow-xl">
          {/* Active Conversation Header */}
          <div className="pb-3 mb-2 border-b border-slate-800/80 flex items-center justify-between">
            <div className="flex items-center gap-2 min-w-0">
              <Sparkles className="w-4 h-4 text-sky-400 shrink-0" />
              <h3 className="text-sm font-bold text-slate-100 truncate">{activeConvTitle}</h3>
            </div>
            {activeWorkspace && (
              <span className="text-[11px] font-mono text-slate-500 hidden sm:inline">
                Workspace: {activeWorkspace.name}
              </span>
            )}
          </div>

          {/* Messages Stream */}
          <div className="flex-1 overflow-y-auto pr-2 space-y-4 custom-scrollbar">
            {!activeWorkspace ? (
              <EmptyState
                icon={<Bot className="w-8 h-8 text-slate-500" />}
                title="No Workspace Selected"
                description="Please select an active workspace from the top navigation bar to start chatting."
                badge="Workspace Required"
              />
            ) : messages.length === 0 && !isSending && !isLoadingMessages ? (
              <EmptyState
                icon={<MessageSquare className="w-8 h-8 text-sky-400" />}
                title="Conversational RAG Assistant"
                description="Ask questions about your uploaded workspace documents. Grounded responses will be synthesized with inline source citations."
                badge="Phase 6 Baseline RAG"
              />
            ) : (
              <>
                {messages.map((msg) => (
                  <MessageBubble
                    key={msg.id}
                    message={msg}
                    onSelectCitation={setSelectedCitation}
                  />
                ))}

                {isSending && (
                  <div className="flex items-center gap-3 my-4">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-sky-600 text-white animate-pulse">
                      <Bot className="w-4 h-4" />
                    </div>
                    <div className="p-3.5 rounded-2xl bg-slate-900 border border-slate-800 text-xs text-slate-400 font-mono flex items-center gap-2">
                      <span className="animate-bounce">●</span>
                      <span className="animate-bounce delay-100">●</span>
                      <span className="animate-bounce delay-200">●</span>
                      <span className="ml-2 text-slate-500">Searching workspace documents & synthesizing response...</span>
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </>
            )}
          </div>

          {/* Bottom Composer */}
          <div className="pt-3">
            <ChatComposer
              onSendMessage={handleSendMessage}
              isLoading={isSending}
              disabled={!activeWorkspace}
            />
          </div>
        </div>
      </div>

      {/* Source Preview Modal */}
      <SourcePreviewModal
        citation={selectedCitation}
        onClose={() => setSelectedCitation(null)}
      />
    </AppShell>
  );
}
