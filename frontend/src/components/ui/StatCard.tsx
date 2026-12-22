import React from 'react';
import { Card } from './Card';
import { Badge } from './Badge';

export interface StatCardProps {
  title: string;
  value: string | number;
  subtitle: string;
  icon?: React.ReactNode;
  badgeText?: string;
  badgeVariant?: 'default' | 'primary' | 'success' | 'warning' | 'danger' | 'outline' | 'purple';
}

export function StatCard({
  title,
  value,
  subtitle,
  icon,
  badgeText = 'Phase 4+',
  badgeVariant = 'outline',
}: StatCardProps) {
  return (
    <Card className="relative overflow-hidden">
      <div className="flex items-start justify-between">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            {title}
          </span>
          <div className="mt-2 text-3xl font-extrabold text-slate-100 font-mono tracking-tight">
            {value}
          </div>
        </div>
        {icon && (
          <div className="p-2.5 rounded-xl bg-slate-800/60 border border-slate-700/50 text-sky-400">
            {icon}
          </div>
        )}
      </div>

      <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
        <span className="text-slate-400 font-medium">{subtitle}</span>
        <Badge variant={badgeVariant} size="sm">
          {badgeText}
        </Badge>
      </div>
    </Card>
  );
}
