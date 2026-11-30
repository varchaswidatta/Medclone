import React from 'react';
import { Sparkles, Sliders, AlertTriangle, ShieldCheck, Flame } from 'lucide-react';

export default function BlurSimulator({
  degradationType,
  setDegradationType,
  severity,
  setSeverity,
  onApplyDegradation,
  isLoading
}) {
  const blurTypes = [
    { id: 'clean', label: 'Clean (None)' },
    { id: 'gaussian', label: 'Gaussian Blur' },
    { id: 'motion', label: 'Motion Blur' },
    { id: 'defocus', label: 'Defocus Blur' }
  ];

  const severityLabels = {
    0: '0 — Pristine Original',
    1: '1 — Mild Blur (σ=0.8)',
    2: '2 — Moderate-Low (σ=1.5)',
    3: '3 — Moderate (σ=2.5)',
    4: '4 — Severe (σ=4.0)',
    5: '5 — Extreme Degradation (σ=6.0)'
  };

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <Sliders size={20} color="var(--cyan-primary)" />
          <div>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>Live Degradation & Robustness Simulator</h3>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Test how router weights α and β dynamically adapt under corruption
            </p>
          </div>
        </div>

        <span className="badge badge-amber" style={{ fontSize: '0.65rem' }}>
          EXPERIMENT 4 SIMULATION
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.2fr', gap: '1.5rem', alignItems: 'center' }}>
        {/* Degradation Type Pills */}
        <div>
          <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.5rem' }}>
            SELECT CORRUPTION TAXONOMY (MedMNIST-C Standard)
          </label>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
            {blurTypes.map((t) => (
              <button
                key={t.id}
                onClick={() => {
                  setDegradationType(t.id);
                  if (t.id === 'clean') setSeverity(0);
                  else if (severity === 0) setSeverity(2);
                }}
                className={`btn btn-sm ${degradationType === t.id ? 'btn-primary' : 'btn-secondary'}`}
                style={{ fontSize: '0.75rem', padding: '0.45rem 0.5rem', borderRadius: 'var(--radius-sm)' }}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        {/* Severity Slider */}
        <div style={{
          background: 'rgba(14, 20, 36, 0.6)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-md)',
          padding: '1rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
              SEVERITY LEVEL:
            </span>
            <span className="mono" style={{ fontSize: '0.8rem', fontWeight: 700, color: severity > 2 ? 'var(--amber-primary)' : 'var(--cyan-primary)' }}>
              {severityLabels[severity]}
            </span>
          </div>

          <input
            type="range"
            min="0"
            max="5"
            step="1"
            value={severity}
            onChange={(e) => {
              const val = parseInt(e.target.value);
              setSeverity(val);
              if (val > 0 && degradationType === 'clean') {
                setDegradationType('gaussian');
              }
            }}
            disabled={isLoading}
            style={{ margin: '0.5rem 0' }}
          />

          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.65rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
            <span>Level 0 (Clean)</span>
            <span>Level 2 (Mild)</span>
            <span>Level 3 (Mod)</span>
            <span>Level 5 (Severe)</span>
          </div>
        </div>
      </div>
    </div>
  );
}
