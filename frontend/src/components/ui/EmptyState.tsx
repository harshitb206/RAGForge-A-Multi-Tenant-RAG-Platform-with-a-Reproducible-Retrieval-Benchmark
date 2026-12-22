import React from 'react';

export interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
  badge?: string;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  badge,
}: EmptyStateProps) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-900/30 p-10 text-center flex flex-col items-center justify-center max-w-xl mx-auto">
      {icon && (
        <div className="mb-4 p-4 rounded-2xl bg-slate-800/40 border border-slate-700/50 text-sky-400">
          {icon}
        </div>
      )}
      {badge && (
        <span className="mb-2 text-[10px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700">
          {badge}
        </span>
      )}
      <h3 className="text-lg font-bold text-slate-200 mb-2">{title}</h3>
      <p className="text-sm text-slate-400 mb-6 leading-relaxed max-w-md">{description}</p>
      {action}
    </div>
  );
}
