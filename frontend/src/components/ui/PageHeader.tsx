import React from 'react';
import { Badge } from './Badge';

export interface PageHeaderProps {
  title: string;
  description?: string;
  activeWorkspaceName?: string;
  actions?: React.ReactNode;
}

export function PageHeader({
  title,
  description,
  activeWorkspaceName,
  actions,
}: PageHeaderProps) {
  return (
    <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
      <div>
        <div className="flex items-center gap-3">
          <h1 className="text-2xl md:text-3xl font-extrabold text-slate-100 tracking-tight">
            {title}
          </h1>
          {activeWorkspaceName && (
            <Badge variant="primary" size="md">
              WS: {activeWorkspaceName}
            </Badge>
          )}
        </div>
        {description && (
          <p className="text-sm text-slate-400 mt-1 max-w-2xl leading-relaxed">
            {description}
          </p>
        )}
      </div>
      {actions && <div className="flex items-center gap-3 shrink-0">{actions}</div>}
    </div>
  );
}
