import React from 'react';

export function Badge({
  children,
  variant = 'cyan',
  className = '',
  icon: Icon,
  ...props
}) {
  const variantClass = {
    cyan: 'badge-cyan',
    emerald: 'badge-emerald',
    rose: 'badge-rose',
    amber: 'badge-amber',
    neutral: 'badge-neutral',
  }[variant] || 'badge-cyan';

  return (
    <span className={`badge ${variantClass} ${className}`} {...props}>
      {Icon && <Icon size={12} />}
      <span>{children}</span>
    </span>
  );
}
