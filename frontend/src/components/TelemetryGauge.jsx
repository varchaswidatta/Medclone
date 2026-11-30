import React from 'react';
import { Sliders, Gauge, Activity, Radio, Cpu, Sparkles } from 'lucide-react';

export default function TelemetryGauge({ telemetry, degradation }) {
  const stages = telemetry?.stages || [
    { stage: 1, alpha: 0.65, beta: 0.35 },
    { stage: 2, alpha: 0.58, beta: 0.42 },
    { stage: 3, alpha: 0.48, beta: 0.52 },
    { stage: 4, alpha: 0.38, beta: 0.62 }
  ];

  const degMetrics = degradation?.metrics || {
    laplacian_variance: 4.82,
    hfer: 0.31
  };

  const dominantPathway = telemetry?.dominant_pathway || "Local (DiNA/LFP)";

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', height: '100%' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <Gauge size={20} color="var(--cyan-primary)" />
          <div>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>Adaptive Routing Telemetry</h3>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Per-stage gating: <span className="mono">α (Local LFP) vs β (Global GFP)</span>
            </p>
          </div>
        </div>

        <span className="badge badge-cyan" style={{ fontSize: '0.7rem' }}>
          {dominantPathway}
        </span>
      </div>

      {/* Degradation Conditioning Sensors */}
      <div style={{
        background: 'rgba(14, 20, 36, 0.7)',
        borderRadius: 'var(--radius-md)',
        padding: '0.85rem 1rem',
        border: '1px solid var(--border-subtle)',
        marginBottom: '1.25rem',
        display: 'grid',
        gridTemplateColumns: '1fr 1fr',
        gap: '0.75rem'
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontWeight: 600 }}>LAPLACIAN SHARPNESS</span>
            <span className="mono" style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--cyan-primary)' }}>
              {typeof degMetrics.laplacian_variance === 'number' ? degMetrics.laplacian_variance.toFixed(3) : degMetrics.laplacian_variance}
            </span>
          </div>
          <div style={{ height: '4px', background: 'rgba(148, 163, 184, 0.15)', borderRadius: '2px', marginTop: '0.35rem', overflow: 'hidden' }}>
            <div style={{
              height: '100%',
              width: `${Math.min(100, Math.max(10, (degMetrics.laplacian_variance || 3) * 15))}%`,
              background: 'linear-gradient(90deg, #06b6d4, #10b981)'
            }} />
          </div>
        </div>

        <div>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontWeight: 600 }}>2D FFT HF RATIO</span>
            <span className="mono" style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--indigo-primary)' }}>
              {typeof degMetrics.hfer === 'number' ? degMetrics.hfer.toFixed(3) : degMetrics.hfer}
            </span>
          </div>
          <div style={{ height: '4px', background: 'rgba(148, 163, 184, 0.15)', borderRadius: '2px', marginTop: '0.35rem', overflow: 'hidden' }}>
            <div style={{
              height: '100%',
              width: `${Math.min(100, Math.max(10, (degMetrics.hfer || 0.3) * 200))}%`,
              background: 'linear-gradient(90deg, #6366f1, #06b6d4)'
            }} />
          </div>
        </div>
      </div>

      {/* Per-Stage Routing Weight Dials */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
        {stages.map((st) => {
          const alphaPct = Math.round(st.alpha * 100);
          const betaPct = Math.round(st.beta * 100);

          return (
            <div
              key={st.stage}
              style={{
                background: 'rgba(14, 20, 36, 0.5)',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-md)',
                padding: '0.75rem 1rem'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                <span style={{ fontSize: '0.8rem', fontWeight: 700 }}>
                  Stage {st.stage} <span style={{ color: 'var(--text-muted)', fontSize: '0.7rem' }}>({st.stage === 1 ? 'Fine Edge' : st.stage === 4 ? 'Macro Semantic' : 'Intermediate'})</span>
                </span>
                <div className="mono" style={{ fontSize: '0.75rem', display: 'flex', gap: '0.75rem' }}>
                  <span style={{ color: 'var(--cyan-primary)' }}>α (Local): {alphaPct}%</span>
                  <span style={{ color: 'var(--indigo-primary)' }}>β (Global): {betaPct}%</span>
                </div>
              </div>

              {/* Dual Colored Proportion Bar */}
              <div style={{
                height: '8px',
                borderRadius: 'var(--radius-full)',
                background: 'rgba(148, 163, 184, 0.1)',
                display: 'flex',
                overflow: 'hidden',
                boxShadow: 'inset 0 1px 2px rgba(0,0,0,0.5)'
              }}>
                <div
                  style={{
                    width: `${alphaPct}%`,
                    background: 'linear-gradient(90deg, #06b6d4, #38bdf8)',
                    transition: 'width 0.4s ease'
                  }}
                  title={`Local Feature Perception: ${alphaPct}%`}
                />
                <div
                  style={{
                    width: `${betaPct}%`,
                    background: 'linear-gradient(90deg, #818cf8, #6366f1)',
                    transition: 'width 0.4s ease'
                  }}
                  title={`Global Feature Perception: ${betaPct}%`}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
