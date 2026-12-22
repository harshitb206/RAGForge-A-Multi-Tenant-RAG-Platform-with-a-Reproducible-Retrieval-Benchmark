'use client';

import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { WorkspaceSelector } from './WorkspaceSelector';
import { Avatar } from '../ui/Avatar';
import { LogOut, Menu } from 'lucide-react';

export interface TopBarProps {
  onMenuToggle?: () => void;
  onCreateWorkspaceClick?: () => void;
}

export function TopBar({ onMenuToggle, onCreateWorkspaceClick }: TopBarProps) {
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-slate-800 bg-slate-950/80 px-4 md:px-8 backdrop-blur-xl">
      <div className="flex items-center gap-3 md:gap-4">
        {onMenuToggle && (
          <button
            onClick={onMenuToggle}
            className="md:hidden rounded-xl p-2 text-slate-400 hover:bg-slate-900 hover:text-white transition-colors"
            aria-label="Toggle Navigation Menu"
          >
            <Menu className="w-5 h-5" />
          </button>
        )}
        <WorkspaceSelector onCreateClick={onCreateWorkspaceClick} />
      </div>

      <div className="flex items-center gap-4 md:gap-6">
        {user && (
          <div className="flex items-center gap-3">
            <Avatar name={user.name} size="sm" />
            <div className="hidden sm:block text-left">
              <div className="text-xs font-semibold text-slate-100">{user.name}</div>
              <div className="text-[10px] text-slate-400">{user.email}</div>
            </div>
            <button
              onClick={logout}
              className="ml-2 rounded-xl border border-slate-800 bg-slate-900/60 p-2 text-slate-400 hover:border-slate-700 hover:bg-slate-800 hover:text-rose-400 transition-all"
              title="Sign Out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
