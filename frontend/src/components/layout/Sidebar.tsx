'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard,
  FileText,
  Search,
  MessageSquare,
  BarChart3,
  FlaskConical,
  Settings,
  ChevronLeft,
  ChevronRight,
  X,
  Sparkles,
  FolderKanban,
  Bookmark,
  Microscope,
  Key,
  BookOpen,
} from 'lucide-react';

export interface SidebarProps {
  mobileOpen?: boolean;
  onMobileClose?: () => void;
}

interface NavItem {
  name: string;
  href: string;
  icon: React.ElementType;
  badge?: string;
}

interface NavGroup {
  group: string;
  items: NavItem[];
}

const navGroups: NavGroup[] = [
  {
    group: 'Overview',
    items: [{ name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard }],
  },
  {
    group: 'Knowledge',
    items: [
      { name: 'Documents', href: '/documents', icon: FileText, badge: 'Phase 4' },
      { name: 'Collections', href: '/collections', icon: FolderKanban, badge: 'Phase 13' },
    ],
  },
  {
    group: 'Retrieval',
    items: [
      { name: 'Search', href: '/search', icon: Search, badge: 'Phase 7' },
      { name: 'Saved Searches', href: '/saved-searches', icon: Bookmark, badge: 'Phase 13' },
      { name: 'Chat', href: '/chat', icon: MessageSquare, badge: 'Phase 6' },
    ],
  },
  {
    group: 'Research',
    items: [
      { name: 'Analytics', href: '/analytics', icon: BarChart3, badge: 'Phase 13' },
      { name: 'Experiments', href: '/experiments', icon: Microscope, badge: 'Phase 13' },
      { name: 'Evidence Log', href: '/research', icon: BookOpen, badge: 'Phase 13' },
      { name: 'Evaluation', href: '/evaluation', icon: FlaskConical, badge: 'Phase 11' },
    ],
  },
  {
    group: 'System',
    items: [
      { name: 'API Keys', href: '/settings/api-keys', icon: Key, badge: 'Phase 13' },
      { name: 'Settings', href: '/settings', icon: Settings },
    ],
  },
];

export function Sidebar({ mobileOpen = false, onMobileClose }: SidebarProps) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        {/* Brand Logo & Header */}
        <div className="flex items-center justify-between pb-6 border-b border-slate-800/80 mb-6 px-1">
          <Link href="/dashboard" className="flex items-center gap-3 group">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-500 font-bold text-slate-950 text-xl shadow-lg shadow-sky-500/20 group-hover:scale-105 transition-transform">
              R
            </div>
            {!collapsed && (
              <div className="flex flex-col text-left">
                <span className="font-bold text-base tracking-tight text-slate-100 group-hover:text-sky-400 transition-colors">
                  RAGForge
                </span>
                <span className="text-[10px] font-medium text-slate-400 tracking-wider">
                  Retrieval Intelligence
                </span>
              </div>
            )}
          </Link>

          {onMobileClose ? (
            <button
              onClick={onMobileClose}
              className="md:hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>
          ) : (
            <button
              onClick={() => setCollapsed(!collapsed)}
              className="hidden md:flex h-7 w-7 items-center justify-center rounded-lg border border-slate-800 bg-slate-900 text-slate-400 hover:border-slate-700 hover:bg-slate-800 hover:text-white transition-all"
              title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
            >
              {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
            </button>
          )}
        </div>

        {/* Navigation Item Groups */}
        <nav className="space-y-6">
          {navGroups.map((group) => (
            <div key={group.group} className="space-y-1.5">
              {!collapsed && (
                <div className="px-3 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                  {group.group}
                </div>
              )}
              {group.items.map((item) => {
                const isActive = pathname === item.href;
                const Icon = item.icon;

                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={onMobileClose}
                    className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-xs font-semibold transition-all group ${
                      isActive
                        ? 'bg-sky-500/10 text-sky-400 border border-sky-500/20 shadow-md shadow-sky-500/5'
                        : 'text-slate-400 hover:bg-slate-900/80 hover:text-slate-100 border border-transparent'
                    }`}
                    title={collapsed ? item.name : undefined}
                  >
                    <Icon
                      className={`w-4 h-4 shrink-0 transition-colors ${
                        isActive ? 'text-sky-400' : 'text-slate-400 group-hover:text-slate-200'
                      }`}
                    />
                    {!collapsed && (
                      <div className="flex w-full items-center justify-between truncate">
                        <span className="truncate">{item.name}</span>
                        {item.badge && (
                          <span className="text-[9px] font-semibold uppercase px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700/80 shrink-0">
                            {item.badge}
                          </span>
                        )}
                      </div>
                    )}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>
      </div>

      {/* Footer Banner */}
      {!collapsed && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-3.5 backdrop-blur-md">
          <div className="flex items-center gap-2 mb-1.5">
            <Sparkles className="w-3.5 h-3.5 text-sky-400" />
            <span className="text-xs font-bold text-slate-200">Adaptive RAG Core</span>
          </div>
          <p className="text-[11px] text-slate-400 leading-tight">
            Phase 3 SaaS UI active. Baseline and hybrid engines ready for Phase 4+.
          </p>
        </div>
      )}
    </div>
  );

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside
        className={`hidden md:flex flex-col border-r border-slate-800 bg-slate-950 transition-all duration-300 ${
          collapsed ? 'w-20' : 'w-64'
        }`}
      >
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div
            className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm animate-in fade-in duration-200"
            onClick={onMobileClose}
          />
          <aside className="fixed inset-y-0 left-0 w-72 bg-slate-950 border-r border-slate-800 z-50 animate-in slide-in-from-left duration-200">
            {sidebarContent}
          </aside>
        </div>
      )}
    </>
  );
}
