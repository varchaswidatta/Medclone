import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { Button } from './Button';

export function ErrorAlert({
  error,
  title = 'An Error Occurred',
  onRetry,
  className = '',
}) {
  const errorMessage = typeof error === 'string' ? error : error?.message || 'Unexpected application error';
  const requestId = error?.requestId;
  const errorCode = error?.code;

  return (
    <div
      className={`card ${className}`}
      style={{
        backgroundColor: 'rgba(244, 63, 94, 0.08)',
        borderColor: 'rgba(244, 63, 94, 0.3)',
        marginBottom: '20px',
      }}
      role="alert"
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
        <div style={{ color: '#f43f5e', marginTop: '2px', flexShrink: 0 }}>
          <AlertTriangle size={20} />
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <h4 style={{ fontSize: '0.9375rem', fontWeight: 600, color: '#f43f5e', marginBottom: '4px' }}>
            {title} {errorCode ? `(${errorCode})` : ''}
          </h4>
          <p style={{ fontSize: '0.875rem', color: '#fecdd3', lineHeight: 1.4, wordBreak: 'break-word' }}>
            {errorMessage}
          </p>
          {requestId && (
            <p style={{ fontSize: '0.75rem', color: '#fda4af', marginTop: '6px', fontFamily: 'monospace' }}>
              Reference ID: {requestId}
            </p>
          )}
        </div>
        {onRetry && (
          <Button variant="danger" size="sm" icon={RefreshCw} onClick={onRetry}>
            Retry
          </Button>
        )}
      </div>
    </div>
  );
}
