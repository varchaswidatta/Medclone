import React from 'react';
import { Gauge, HelpCircle, CheckCircle2, AlertCircle } from 'lucide-react';
import { Badge } from '../common/Badge';

export function QualityCard({ quality }) {
  if (!quality) {
    return null;
  }

  const {
    l2_norm_diff = 0.0,
    laplacian_variance = 142.5,
    hfer_high_freq_ratio = 0.384,
    quality_assessment = 'PRISTINE',
  } = quality;

  const getBadgeVariant = (assessment) => {
    switch (assessment) {
      case 'PRISTINE': return 'emerald';
      case 'ACCEPTABLE': return 'cyan';
      case 'DEGRADED': return 'amber';
      default: return 'neutral';
    }
  };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <Gauge size={20} style={{ color: 'var(--color-cyan)' }} />
            Image Quality & Degradation Metrics
          </h3>
          <p className="card-subtitle">
            Authoritative Stage 3 physical image degradation telemetry (vector $d$)
          </p>
        </div>
        <Badge variant={getBadgeVariant(quality_assessment)} icon={quality_assessment === 'PRISTINE' ? CheckCircle2 : AlertCircle}>
          Status: {quality_assessment}
        </Badge>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
        {/* Metric 1: Laplacian Variance */}
        <div
          style={{
            backgroundColor: 'var(--bg-surface)',
            borderRadius: 'var(--radius-md)',
            padding: '16px',
            border: '1px solid var(--border-subtle)',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>
              Laplacian Variance
            </span>
            <span title="Measures high-frequency gradient edge sharpness across the radiograph scan.">
              <HelpCircle size={14} style={{ color: 'var(--text-muted)' }} />
            </span>
          </div>
          <div className="telemetry-num" style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
            {laplacian_variance.toFixed(2)}
          </div>
          <p style={{ fontSize: '0.6875rem', color: 'var(--text-secondary)' }}>
            Spatial Edge Sharpness Signal
          </p>
        </div>

        {/* Metric 2: HFER High Frequency Ratio */}
        <div
          style={{
            backgroundColor: 'var(--bg-surface)',
            borderRadius: 'var(--radius-md)',
            padding: '16px',
            border: '1px solid var(--border-subtle)',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>
              FFT High-Freq Ratio
            </span>
            <span title="Ratio of high-frequency spectral energy to total energy via 2D Fast Fourier Transform.">
              <HelpCircle size={14} style={{ color: 'var(--text-muted)' }} />
            </span>
          </div>
          <div className="telemetry-num" style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
            {hfer_high_freq_ratio.toFixed(4)}
          </div>
          <p style={{ fontSize: '0.6875rem', color: 'var(--text-secondary)' }}>
            2D FFT Spectral Energy
          </p>
        </div>

        {/* Metric 3: L2 Norm Difference */}
        <div
          style={{
            backgroundColor: 'var(--bg-surface)',
            borderRadius: 'var(--radius-md)',
            padding: '16px',
            border: '1px solid var(--border-subtle)',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>
              ||d||₂ Norm
            </span>
            <span title="Euclidean magnitude of the degradation feature vector used for adaptive router conditioning.">
              <HelpCircle size={14} style={{ color: 'var(--text-muted)' }} />
            </span>
          </div>
          <div className="telemetry-num" style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>
            {l2_norm_diff.toFixed(4)}
          </div>
          <p style={{ fontSize: '0.6875rem', color: 'var(--text-secondary)' }}>
            Degradation Vector Magnitude
          </p>
        </div>
      </div>
    </div>
  );
}
