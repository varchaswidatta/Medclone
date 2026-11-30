import React, { useState } from 'react';
import { X, Database, Search, Filter, Clock, CheckCircle, AlertCircle, FileText, ChevronRight } from 'lucide-react';

export default function CaseHistoryDashboard({ isOpen, onClose, cases, onSelectCase, onInspectAudit }) {
  if (!isOpen) return null;

  const [searchTerm, setSearchTerm] = useState('');
  const [filterSpecies, setFilterSpecies] = useState('all');

  const filteredCases = cases.filter((c) => {
    const matchesSearch =
      c.patient_id?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.diagnosis?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.modality?.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesSpecies = filterSpecies === 'all' || c.species === filterSpecies;
    return matchesSearch && matchesSpecies;
  });

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      zIndex: 110,
      background: 'rgba(3, 7, 18, 0.85)',
      backdropFilter: 'blur(12px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1.5rem'
    }}>
      <div className="glass-panel" style={{
        maxWidth: '1000px',
        width: '100%',
        maxHeight: '92vh',
        overflowY: 'auto',
        padding: '2rem',
        border: '1px solid rgba(6, 182, 212, 0.3)',
        background: '#0c1222'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <Database size={24} color="var(--cyan-primary)" />
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Clinical Case History (Database Records)</h2>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                PostgreSQL persistence: Ingested scans, AI predictions, report versions, and signing clinicians
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="btn btn-secondary btn-sm"
            style={{ borderRadius: '50%', width: '32px', height: '32px', padding: 0 }}
          >
            <X size={16} />
          </button>
        </div>

        {/* Search & Filter Bar */}
        <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1.25rem' }}>
          <div style={{ flex: 1, position: 'relative' }}>
            <Search size={16} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '12px' }} />
            <input
              type="text"
              placeholder="Search by Patient ID, Diagnosis, or Modality..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              style={{
                width: '100%',
                padding: '0.55rem 0.75rem 0.55rem 2.25rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem'
              }}
            />
          </div>

          <select
            value={filterSpecies}
            onChange={(e) => setFilterSpecies(e.target.value)}
            style={{
              padding: '0.55rem 1rem',
              borderRadius: 'var(--radius-sm)',
              background: 'rgba(14, 20, 36, 0.8)',
              border: '1px solid var(--border-subtle)',
              color: 'var(--text-primary)',
              fontSize: '0.85rem'
            }}
          >
            <option value="all">All Domains</option>
            <option value="human">Human Medicine</option>
            <option value="veterinary">Veterinary Mode</option>
          </select>
        </div>

        {/* Table */}
        <div style={{ overflowX: 'auto', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: 'rgba(14, 20, 36, 0.9)', borderBottom: '1px solid var(--border-subtle)', color: 'var(--text-muted)' }}>
                <th style={{ padding: '0.75rem 1rem' }}>Patient ID</th>
                <th style={{ padding: '0.75rem' }}>Format</th>
                <th style={{ padding: '0.75rem' }}>Domain</th>
                <th style={{ padding: '0.75rem' }}>Latest Diagnosis</th>
                <th style={{ padding: '0.75rem' }}>Version</th>
                <th style={{ padding: '0.75rem' }}>Status</th>
                <th style={{ padding: '0.75rem' }}>Signed By</th>
                <th style={{ padding: '0.75rem', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredCases.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
                    No case records found in database. Ingest a scan in the studio to populate history.
                  </td>
                </tr>
              ) : (
                filteredCases.map((c) => {
                  const isApproved = c.report_status === 'approved';
                  return (
                    <tr
                      key={c.upload_id}
                      style={{ borderBottom: '1px solid rgba(148, 163, 184, 0.08)' }}
                    >
                      <td style={{ padding: '0.75rem 1rem', fontWeight: 600 }} className="mono">
                        {c.patient_id}
                      </td>
                      <td style={{ padding: '0.75rem' }}>
                        <span className="badge badge-cyan" style={{ fontSize: '0.65rem' }}>{c.format}</span>
                      </td>
                      <td style={{ padding: '0.75rem' }}>
                        <span className={`badge ${c.species === 'veterinary' ? 'badge-amber' : 'badge-indigo'}`} style={{ fontSize: '0.65rem' }}>
                          {c.species}
                        </span>
                      </td>
                      <td style={{ padding: '0.75rem', fontWeight: 600 }}>
                        {c.diagnosis}
                      </td>
                      <td style={{ padding: '0.75rem' }} className="mono">
                        v{c.report_version}
                      </td>
                      <td style={{ padding: '0.75rem' }}>
                        <span className={`badge ${isApproved ? 'badge-emerald' : 'badge-amber'}`} style={{ fontSize: '0.65rem' }}>
                          {c.report_status?.toUpperCase()}
                        </span>
                      </td>
                      <td style={{ padding: '0.75rem', color: 'var(--text-secondary)' }}>
                        {c.doctor_signed || 'AI Draft'}
                      </td>
                      <td style={{ padding: '0.75rem', textAlign: 'right' }}>
                        <button
                          onClick={() => onInspectAudit(c.upload_id)}
                          className="btn btn-secondary btn-sm"
                          style={{ fontSize: '0.7rem', padding: '0.25rem 0.5rem' }}
                        >
                          Audit History <ChevronRight size={12} />
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.25rem' }}>
          <button onClick={onClose} className="btn btn-secondary">
            Close History Dashboard
          </button>
        </div>
      </div>
    </div>
  );
}
