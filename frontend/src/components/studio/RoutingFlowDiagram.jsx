import React, { useState } from 'react';
import { Layers, ArrowRight, Zap, Eye, CheckCircle } from 'lucide-react';
import { Badge } from '../common/Badge';

export function RoutingFlowDiagram({ alpha = 0.503, beta = 0.497 }) {
  const [activeStep, setActiveStep] = useState(null);

  const steps = [
    {
      id: 'input',
      title: '1. Standardized Scan',
      sub: '[1, 3, 224, 224]',
      desc: 'Stage 3 pipeline standardizes raw radiograph to ImageNet mean & variance.',
      color: '#06b6d4',
    },
    {
      id: 'quality',
      title: '2. Degradation Representation',
      sub: 'Vector d (L2, Laplacian, FFT)',
      desc: 'Quantifies input image sharpness and frequency spectrum for router conditioning.',
      color: '#f59e0b',
    },
    {
      id: 'branches',
      title: '3. Dual-Branch Processing',
      sub: 'Local DiNA || Global KAN',
      desc: 'Local branch captures fine margins (ribs, edges); Global branch captures multi-scale context.',
      color: '#38bdf8',
    },
    {
      id: 'router',
      title: '4. Adaptive Router',
      sub: `α=${alpha.toFixed(3)} | β=${beta.toFixed(3)}`,
      desc: 'Learned MLP produces normalized gating weights where α + β = 1.0.',
      color: '#10b981',
    },
    {
      id: 'fusion',
      title: '5. Fused Representation',
      sub: 'α · F_local + β · F_global',
      desc: 'Dynamic convex combination of multi-scale representations fed into classification head.',
      color: '#a855f7',
    },
  ];

  return (
    <div className="card" style={{ marginTop: '20px' }}>
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <Layers size={20} style={{ color: 'var(--color-cyan)' }} />
            Adaptive Feature Routing Architecture Flow
          </h3>
          <p className="card-subtitle">
            Interactive visualization of the end-to-end MedViTV2 routing mechanism
          </p>
        </div>
        <Badge variant="cyan">Interactive Flow</Badge>
      </div>

      {/* Flow Pipeline Steps */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: '12px',
          alignItems: 'stretch',
        }}
      >
        {steps.map((step, idx) => {
          const isSelected = activeStep === step.id;
          return (
            <div
              key={step.id}
              onClick={() => setActiveStep(isSelected ? null : step.id)}
              style={{
                backgroundColor: isSelected ? 'rgba(6, 182, 212, 0.12)' : 'var(--bg-surface)',
                border: `1px solid ${isSelected ? 'var(--color-cyan)' : 'var(--border-subtle)'}`,
                borderRadius: 'var(--radius-lg)',
                padding: '16px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                <div style={{ fontSize: '0.75rem', fontWeight: 600, color: step.color, marginBottom: '4px' }}>
                  {step.title}
                </div>
                <div className="telemetry-num" style={{ fontSize: '0.8125rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '8px' }}>
                  {step.sub}
                </div>
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', lineHeight: 1.4 }}>
                {step.desc}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
