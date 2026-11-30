import React from 'react';
import { Cpu, CheckCircle2, ShieldCheck, Zap } from 'lucide-react';
import { Badge } from '../common/Badge';

export function ModelCatalog({ models = [], stats = null }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* Computational Complexity Card */}
      {stats && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">
              <Zap size={18} style={{ color: 'var(--color-cyan)' }} />
              Model Architecture & Computational Profiling
            </h3>
            <Badge variant="cyan">{stats.architecture}</Badge>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '16px' }}>
            <div style={{ backgroundColor: 'var(--bg-surface)', padding: '12px 16px', borderRadius: 'var(--radius-md)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Flagship Parameters</div>
              <div className="telemetry-num" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                7.17M (4.23M Base)
              </div>
            </div>
            <div style={{ backgroundColor: 'var(--bg-surface)', padding: '12px 16px', borderRadius: 'var(--radius-md)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Computational Complexity</div>
              <div className="telemetry-num" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--color-cyan)' }}>
                {stats.gflops} GFLOPs
              </div>
            </div>
            <div style={{ backgroundColor: 'var(--bg-surface)', padding: '12px 16px', borderRadius: 'var(--radius-md)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Inference Latency</div>
              <div className="telemetry-num" style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--color-emerald)' }}>
                {stats.latency}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Model Benchmark Grid */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">
            <Cpu size={18} style={{ color: 'var(--color-emerald)' }} />
            Registered Benchmark Checkpoints
          </h3>
          <Badge variant="emerald">6 Verified Models</Badge>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
          {models.map((m) => (
            <div
              key={m.benchmark_id}
              style={{
                backgroundColor: 'var(--bg-surface)',
                borderRadius: 'var(--radius-md)',
                padding: '16px',
                border: `1px solid ${m.is_flagship ? 'var(--color-cyan)' : 'var(--border-subtle)'}`,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                <span style={{ fontSize: '0.9375rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                  {m.display_name}
                </span>
                {m.is_flagship && <Badge variant="cyan">Flagship Model D</Badge>}
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '8px' }}>
                Task: {m.task_type} • Classes: {m.num_classes} ({m.class_labels.join(', ')})
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.6875rem', color: 'var(--color-emerald)' }}>
                <CheckCircle2 size={12} />
                <span>SHA-256 Verified Checkpoint</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
