import React from 'react';

export interface SkeletonProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'text' | 'card' | 'avatar' | 'button';
}

export function Skeleton({
  variant = 'text',
  className = '',
  ...props
}: SkeletonProps) {
  const base = 'animate-pulse bg-slate-800/80 rounded-xl';

  const variants = {
    text: 'h-4 w-full',
    card: 'h-32 w-full',
    avatar: 'h-9 w-9 rounded-xl',
    button: 'h-10 w-28',
  };

  return <div className={`${base} ${variants[variant]} ${className}`} {...props} />;
}
