import React from 'react';
import { X, History, CheckCircle, Clock, FileText, UserCheck, ShieldCheck } from 'lucide-react';

export default function VersionHistoryDrawer({ isOpen, onClose, auditData }) {
  if (!isOpen || !auditData) return null;

  const predictions = auditData.predictions || [];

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
        maxWidth: '850px',
        width: '100%',
        maxHeight: '90vh',
        overflowY: 'auto',
        padding: '2rem',
        border: '1px solid rgba(6, 182, 212, 0.3)',
        background: '#0c1222'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <History size={24} color="var(--cyan-primary)" />
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Clinical Case Audit Trail & Version History</h2>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Case #{auditData.patient_id} &bull; {auditData.modality} &bull; Ingested: {auditData.created_at}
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

        {/* Timeline */}
        {predictions.map((p, pIdx) => (
          <div key={p.prediction_id || pIdx} style={{ marginBottom: '1.5rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
              <span className="badge badge-indigo">AI PREDICTION #{p.prediction_id}</span>
              <span style={{ fontSize: '0.85rem', fontWeight: 700 }}>
                {p.ai_diagnosis} ({Math.round(p.confidence * 100)}% Confidence)
              </span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', paddingLeft: '1rem', borderLeft: '2px solid rgba(6, 182, 212, 0.3)' }}>
              {p.reports?.map((r, rIdx) => {
                const isApproved = r.status === 'approved';
                const isDraft = r.status === 'draft';

                return (
                  <div
                    key={r.id || rIdx}
                    style={{
                      background: isApproved ? 'rgba(16, 185, 129, 0.08)' : 'rgba(14, 20, 36, 0.6)',
                      border: `1px solid ${isApproved ? 'rgba(16, 185, 129, 0.3)' : 'var(--border-subtle)'}`,
                      borderRadius: 'var(--radius-md)',
                      padding: '1rem'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span className={`badge ${isApproved ? 'badge-emerald' : (isDraft ? 'badge-cyan' : 'badge-amber')}`}>
                          v{r.version} {r.status.toUpperCase()}
                        </span>
                        <span style={{ fontSize: '0.85rem', fontWeight: 700 }}>
                          {r.final_diagnosis}
                        </span>
                      </div>
                      <span className="mono" style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                        {r.signed_at || r.created_at}
                      </span>
                    </div>

                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                      <p><b>Reviewer:</b> {r.doctor_name} {r.doctor_license ? `(${r.doctor_license})` : ''}</p>
                      {r.doctor_notes && (
                        <p style={{ marginTop: '0.25rem', color: 'var(--text-primary)', fontStyle: 'italic' }}>
                          "{r.doctor_notes}"
                        </p>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ))}

        <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.5rem' }}>
          <button onClick={onClose} className="btn btn-secondary">
            Close Audit Trail
          </button>
        </div>
      </div>
    </div>
  );
}
