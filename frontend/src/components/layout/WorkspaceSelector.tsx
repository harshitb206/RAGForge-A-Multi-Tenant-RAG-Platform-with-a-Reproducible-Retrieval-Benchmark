'use client';

import React, { useState, useRef, useEffect } from 'react';
import { useWorkspace } from '../../context/WorkspaceContext';
import { Badge } from '../ui/Badge';
import { ChevronDown, Plus, Layers, Check } from 'lucide-react';

export interface WorkspaceSelectorProps {
  onCreateClick?: () => void;
}

export function WorkspaceSelector({ onCreateClick }: WorkspaceSelectorProps) {
  const { workspaces, activeWorkspace, selectWorkspaceById, isLoadingWorkspaces } = useWorkspace();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        disabled={isLoadingWorkspaces}
        className="flex items-center gap-2.5 px-3 py-1.5 rounded-xl bg-slate-900/90 border border-slate-800 hover:border-slate-700 text-slate-200 hover:text-white transition-all text-xs font-medium focus:outline-none focus:ring-2 focus:ring-sky-500/30"
      >
        <div className="p-1 rounded-lg bg-sky-500/10 text-sky-400">
          <Layers className="w-3.5 h-3.5" />
        </div>
        <div className="flex items-center gap-2 text-left">
          <span className="max-w-[140px] sm:max-w-[180px] truncate font-semibold">
            {isLoadingWorkspaces
              ? 'Loading Workspaces...'
              : activeWorkspace
              ? activeWorkspace.name
              : 'Select Workspace'}
          </span>
          {activeWorkspace && (
            <Badge
              variant={activeWorkspace.role === 'OWNER' ? 'primary' : 'default'}
              size="sm"
              className="hidden sm:inline-flex"
            >
              {activeWorkspace.role}
            </Badge>
          )}
        </div>
        <ChevronDown className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      {isOpen && (
        <div className="absolute left-0 mt-2 w-64 rounded-2xl border border-slate-800 bg-slate-900/95 backdrop-blur-xl p-2 shadow-2xl z-50 animate-in fade-in slide-in-from-top-2 duration-150">
          <div className="px-3 py-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500 border-b border-slate-800/80 mb-1">
            Workspaces ({workspaces.length})
          </div>

          <div className="max-h-56 overflow-y-auto space-y-1">
            {workspaces.length === 0 ? (
              <div className="px-3 py-3 text-xs text-slate-500 text-center">
                No workspaces available
              </div>
            ) : (
              workspaces.map((ws) => {
                const isSelected = activeWorkspace?.id === ws.id;
                return (
                  <button
                    key={ws.id}
                    onClick={() => {
                      selectWorkspaceById(ws.id);
                      setIsOpen(false);
                    }}
                    className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs transition-colors text-left ${
                      isSelected
                        ? 'bg-sky-500/10 text-sky-300 font-semibold border border-sky-500/20'
                        : 'text-slate-300 hover:bg-slate-800/60 hover:text-white'
                    }`}
                  >
                    <div className="truncate pr-2">
                      <div className="truncate">{ws.name}</div>
                      {ws.description && (
                        <div className="text-[10px] text-slate-500 truncate font-normal">
                          {ws.description}
                        </div>
                      )}
                    </div>
                    <div className="flex items-center gap-1.5 shrink-0">
                      <Badge variant={ws.role === 'OWNER' ? 'primary' : 'default'} size="sm">
                        {ws.role}
                      </Badge>
                      {isSelected && <Check className="w-3.5 h-3.5 text-sky-400" />}
                    </div>
                  </button>
                );
              })
            )}
          </div>

          {onCreateClick && (
            <div className="mt-1 pt-1 border-t border-slate-800">
              <button
                onClick={() => {
                  setIsOpen(false);
                  onCreateClick();
                }}
                className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800/50 hover:bg-slate-800 text-xs font-semibold text-sky-400 hover:text-sky-300 transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Create New Workspace</span>
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
