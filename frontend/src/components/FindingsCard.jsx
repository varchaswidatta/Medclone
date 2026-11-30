import React from 'react';
import { Activity, ShieldAlert, HeartPulse, MapPin, Bug, CheckCircle2, AlertCircle } from 'lucide-react';

export default function FindingsCard({ diagnosis }) {
  if (!diagnosis) return null;

  const confidencePct = Math.round(diagnosis.confidence * 100);
  const pathogens = diagnosis.common_pathogens || {};
  const bacterial = pathogens.bacterial || [];
  const viral = pathogens.viral || [];
  const fungal = pathogens.fungal || [];

  const severityColor =
    diagnosis.severity_grade?.toLowerCase().includes('severe') || diagnosis.severity_grade?.toLowerCase().includes('critical')
      ? 'badge-rose'
      : diagnosis.severity_grade?.toLowerCase().includes('normal')
      ? 'badge-emerald'
      : 'badge-amber';

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
      {/* Header with Diagnosis and Confidence */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', marginBottom: '0.25rem' }}>
            <h2 style={{ fontSize: '1.35rem', fontWeight: 800 }}>{diagnosis.diagnosis_name}</h2>
            <span className={`badge ${severityColor}`}>{diagnosis.severity_grade}</span>
          </div>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
            <MapPin size={14} color="var(--cyan-primary)" />
            {diagnosis.anatomical_region}
          </p>
        </div>

        {/* Confidence Gauge Pill */}
        <div style={{
          textAlign: 'right',
          background: 'rgba(14, 20, 36, 0.8)',
          padding: '0.5rem 1rem',
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--border-subtle)'
        }}>
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', display: 'block' }}>CONFIDENCE SCORE</span>
          <span className="mono" style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--cyan-primary)' }}>
            {confidencePct}%
          </span>
        </div>
      </div>

      {/* Grid: Etiology & Causes + Pathogen List */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.25rem', marginBottom: '1.25rem' }}>
        {/* Causes / Etiology */}
        <div style={{
          background: 'rgba(14, 20, 36, 0.5)',
          borderRadius: 'var(--radius-md)',
          padding: '1rem',
          border: '1px solid var(--border-subtle)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.65rem' }}>
            <HeartPulse size={16} color="var(--rose-primary)" />
            <h4 style={{ fontSize: '0.85rem', fontWeight: 700 }}>Clinical Etiology & Typical Causes</h4>
          </div>
          <ul style={{ listStyle: 'none', padding: 0, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            {diagnosis.typical_causes?.map((cause, i) => (
              <li key={i} style={{ marginBottom: '0.4rem', display: 'flex', alignItems: 'flex-start', gap: '0.4rem' }}>
                <span style={{ color: 'var(--cyan-primary)', fontSize: '0.9rem' }}>•</span>
                <span>{cause}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Inferred Pathogens */}
        <div style={{
          background: 'rgba(14, 20, 36, 0.5)',
          borderRadius: 'var(--radius-md)',
          padding: '1rem',
          border: '1px solid var(--border-subtle)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.65rem' }}>
            <Bug size={16} color="var(--amber-primary)" />
            <h4 style={{ fontSize: '0.85rem', fontWeight: 700 }}>Inferred Pathogen Taxonomy (Knowledge Base)</h4>
          </div>

          <div style={{ fontSize: '0.75rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <div>
              <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Bacterial: </span>
              <span style={{ color: bacterial.length ? 'var(--text-secondary)' : 'var(--text-muted)' }}>
                {bacterial.length ? bacterial.join(', ') : 'None typically associated'}
              </span>
            </div>
            <div>
              <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Viral: </span>
              <span style={{ color: viral.length ? 'var(--text-secondary)' : 'var(--text-muted)' }}>
                {viral.length ? viral.join(', ') : 'None typically associated'}
              </span>
            </div>
            <div>
              <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Fungal / Opportunistic: </span>
              <span style={{ color: fungal.length ? 'var(--text-secondary)' : 'var(--text-muted)' }}>
                {fungal.length ? fungal.join(', ') : 'None typically associated'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Recommended Follow-ups */}
      <div style={{
        background: 'rgba(6, 182, 212, 0.05)',
        borderRadius: 'var(--radius-md)',
        padding: '0.85rem 1rem',
        border: '1px solid rgba(6, 182, 212, 0.2)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.4rem' }}>
          <CheckCircle2 size={16} color="var(--emerald-primary)" />
          <h4 style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            Recommended Diagnostic Follow-ups
          </h4>
        </div>
        <ul style={{ listStyle: 'none', padding: 0, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
          {diagnosis.recommended_followups?.map((rec, i) => (
            <li key={i} style={{ marginBottom: '0.25rem' }}>
              • {rec}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
