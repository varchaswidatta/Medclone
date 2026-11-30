import React from 'react';
import { Badge } from '../common/Badge';

export function AuditTable({ logs = [] }) {
  if (!logs || logs.length === 0) {
    return (
      <div style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>
        No audit log records found.
      </div>
    );
  }

  const getActionBadgeVariant = (action) => {
    if (action.includes('REGISTER') || action.includes('LOGIN')) return 'cyan';
    if (action.includes('PREDICTION') || action.includes('REPORT')) return 'emerald';
    if (action.includes('ERROR') || action.includes('FAILED')) return 'rose';
    return 'neutral';
  };

  return (
    <div className="table-container">
      <table className="data-table">
        <thead>
          <tr>
            <th>Timestamp</th>
            <th>Action</th>
            <th>Resource</th>
            <th>User Role</th>
            <th>IP Address</th>
            <th>Details</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((log) => {
            const dateStr = log.timestamp ? new Date(log.timestamp).toLocaleString() : '—';
            return (
              <tr key={log.id}>
                <td style={{ fontSize: '0.75rem', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
                  {dateStr}
                </td>
                <td>
                  <Badge variant={getActionBadgeVariant(log.action_type)}>
                    {log.action_type}
                  </Badge>
                </td>
                <td style={{ fontSize: '0.8125rem', color: 'var(--text-primary)' }}>
                  {log.resource_type} {log.resource_id ? `#${log.resource_id.substring(0, 8)}` : ''}
                </td>
                <td>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: log.user_role === 'ADMIN' ? 'var(--color-amber)' : 'var(--color-cyan)' }}>
                    {log.user_role || 'SYSTEM'}
                  </span>
                </td>
                <td style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  {log.ip_address || '127.0.0.1'}
                </td>
                <td style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', maxWidth: '280px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {log.event_details ? JSON.stringify(log.event_details) : '—'}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
