import React from 'react';
import { Link } from 'react-router-dom';
import { CaseStatusBadge } from './CaseStatusBadge';
import { Eye, FileText, Calendar, User } from 'lucide-react';
import { Button } from '../common/Button';

export function CaseTable({ cases = [] }) {
  if (!cases || cases.length === 0) {
    return null;
  }

  return (
    <div className="table-container">
      <table className="data-table">
        <thead>
          <tr>
            <th>Case ID</th>
            <th>Patient ID</th>
            <th>Modality</th>
            <th>Anatomical Site</th>
            <th>Status</th>
            <th>Created At</th>
            <th style={{ textAlign: 'right' }}>Actions</th>
          </tr>
        </thead>
        <tbody>
          {cases.map((c) => {
            const dateStr = c.created_at ? new Date(c.created_at).toLocaleDateString() : '—';
            return (
              <tr key={c.id}>
                <td>
                  <span className="telemetry-num" style={{ fontWeight: 600, color: 'var(--color-cyan)' }}>
                    #{c.id.substring(0, 8)}
                  </span>
                </td>
                <td>
                  <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>
                    {c.patient_synthetic_id}
                  </span>
                </td>
                <td>{c.modality || 'Radiography'}</td>
                <td>{c.body_part || 'Thorax'}</td>
                <td>
                  <CaseStatusBadge status={c.status} />
                </td>
                <td style={{ color: 'var(--text-muted)', fontSize: '0.8125rem' }}>
                  {dateStr}
                </td>
                <td style={{ textAlign: 'right' }}>
                  <Link to={`/cases/${c.id}`} className="btn btn-secondary btn-sm" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                    <Eye size={14} />
                    <span>Inspect</span>
                  </Link>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
