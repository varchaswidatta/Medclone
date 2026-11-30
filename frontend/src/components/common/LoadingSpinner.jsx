import React from 'react';

export function LoadingSpinner({ message = 'Loading...', size = 'md' }) {
  const sizeClasses = {
    sm: 'w-4 h-4 border-2',
    md: 'w-8 h-8 border-3',
    lg: 'w-12 h-12 border-4',
  }[size] || 'w-8 h-8 border-3';

  return (
    <div className="flex flex-col items-center justify-center p-8 gap-3 text-slate-400">
      <div
        className={`animate-spin rounded-full border-cyan-500 border-t-transparent ${sizeClasses}`}
        style={{
          width: size === 'sm' ? 16 : size === 'lg' ? 48 : 32,
          height: size === 'sm' ? 16 : size === 'lg' ? 48 : 32,
          borderWidth: size === 'sm' ? 2 : size === 'lg' ? 4 : 3,
          borderColor: '#06b6d4',
          borderTopColor: 'transparent',
          borderRadius: '50%',
        }}
        role="status"
        aria-label={message}
      />
      {message && <p className="text-sm font-medium text-slate-400">{message}</p>}
    </div>
  );
}
