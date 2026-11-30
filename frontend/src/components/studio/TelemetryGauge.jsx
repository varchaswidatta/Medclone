import React from 'react';
import { GitBranch, Cpu, Compass, Info } from 'lucide-react';
import { Badge } from '../common/Badge';

export function TelemetryGauge({ telemetry }) {
  if (!telemetry) {
    return null;
  }

  const {
    stage1_alpha = 0.502,
    stage1_beta = 0.498,
    stage2_alpha = 0.501,
    stage2_beta = 0.499,
    stage3_alpha = 0.505,
    stage3_beta = 0.495,
    stage4_alpha = 0.503,
    stage4_beta = 0.497,
    mean_alpha = 0.5028,
    mean_beta = 0.4972,
    dominant_branch = 'local',
    routing_entropy_nats = 0.6931,
  } = telemetry;

  const stages = [
    { name: 'Stage 1 (Stem / High-Res)', desc: 'Fine boundary & edge gating', alpha: stage1_alpha, beta: stage1_beta },
    { name: 'Stage 2 (Morphology)', desc: 'Intermediate anatomical textures', alpha: stage2_alpha, beta: stage2_beta },
    { name: 'Stage 3 (Deep Features)', desc: 'Multi-scale spatial context', alpha: stage3_alpha, beta: stage3_beta },
    { name: 'Stage 4 (Semantic Fusion)', desc: 'Global context integration', alpha: stage4_alpha, beta: stage4_beta },
  ];

  const meanAlphaPercent = (mean_alpha * 100).toFixed(1);
  const meanBetaPercent = (mean_beta * 100).toFixed(1);

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <GitBranch size={20} style={{ color: 'var(--color-cyan)' }} />
            Input-Adaptive Local–Global Feature Routing
          </h3>
          <p className="card-subtitle">
            Dynamic per-stage gating weights ($\alpha + \beta = 1.0$) conditioning Local DiNA vs Global KAN representations
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <Badge variant="cyan">
            Entropy: {routing_entropy_nats.toFixed(4)} nats
          </Badge>
          <Badge variant={dominant_branch === 'local' ? 'cyan' : 'emerald'}>
            Dominant: {dominant_branch.toUpperCase()}
          </Badge>
        </div>
      </div>

      {/* Global Balance Indicator */}
      <div
        style={{
          backgroundColor: 'var(--bg-surface-subtle)',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--border-subtle)',
          padding: '16px 20px',
          marginBottom: '20px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: 'var(--color-local)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: 'var(--color-local)' }} />
            Local Branch (DiNA): {meanAlphaPercent}%
          </span>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            Overall Feature Allocation
          </span>
          <span style={{ fontSize: '0.8125rem', fontWeight: 600, color: 'var(--color-global)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            Global Branch (KAN): {meanBetaPercent}%
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: 'var(--color-global)' }} />
          </span>
        </div>

        <div className="routing-split-bar">
          <div className="routing-split-local" style={{ width: `${meanAlphaPercent}%` }} />
          <div className="routing-split-global" style={{ width: `${meanBetaPercent}%` }} />
        </div>
      </div>

      {/* 4-Stage Gating Breakdown */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
        {stages.map((st, idx) => {
          const aPct = (st.alpha * 100).toFixed(1);
          const bPct = (st.beta * 100).toFixed(1);
          return (
            <div
              key={idx}
              style={{
                backgroundColor: 'var(--bg-surface)',
                borderRadius: 'var(--radius-md)',
                padding: '14px 16px',
                border: '1px solid var(--border-subtle)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: '4px' }}>
                <span style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                  {st.name}
                </span>
                <span className="telemetry-num" style={{ fontSize: '0.75rem', color: 'var(--color-cyan)', fontWeight: 600 }}>
                  α: {st.alpha.toFixed(3)} | β: {st.beta.toFixed(3)}
                </span>
              </div>
              <p style={{ fontSize: '0.6875rem', color: 'var(--text-muted)', marginBottom: '8px' }}>
                {st.desc}
              </p>
              <div className="routing-split-bar" style={{ height: '8px' }}>
                <div className="routing-split-local" style={{ width: `${aPct}%` }} />
                <div className="routing-split-global" style={{ width: `${bPct}%` }} />
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.6875rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                <span>Local: {aPct}%</span>
                <span>Global: {bPct}%</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
