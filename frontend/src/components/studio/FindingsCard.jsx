import React from 'react';
import { Activity, CheckCircle2, AlertTriangle, ShieldCheck } from 'lucide-react';
import { Badge } from '../common/Badge';

export function FindingsCard({ prediction, isPlaceholder = false }) {
  if (isPlaceholder || !prediction) {
    return (
      <div className="card" style={{ height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', textAlign: 'center', padding: '40px 24px' }}>
        <div
          style={{
            width: '48px',
            height: '48px',
            borderRadius: '50%',
            backgroundColor: 'rgba(148, 163, 184, 0.1)',
            color: 'var(--text-muted)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: '12px',
          }}
        >
          <Activity size={24} />
        </div>
        <h4 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
          Awaiting Scan Ingestion
        </h4>
        <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)', maxWidth: '320px', lineHeight: 1.4 }}>
          Upload a medical image and execute adaptive inference to inspect AI prediction probabilities.
        </p>
      </div>
    );
  }

  const {
    predicted_class_name = 'Normal',
    confidence_score = 0,
    probabilities = {},
    model_version = 'MedViTV2-Adaptive-PneumoniaMNIST',
  } = prediction;

  const isPneumonia = predicted_class_name.toLowerCase().includes('pneumonia');
  const confidencePercent = (confidence_score * 100).toFixed(2);

  const normalProb = ((probabilities['Normal'] ?? probabilities['normal'] ?? (1 - confidence_score)) * 100).toFixed(1);
  const pneumoniaProb = ((probabilities['Pneumonia'] ?? probabilities['pneumonia'] ?? confidence_score) * 100).toFixed(1);

  return (
    <div className="card" style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <Activity size={20} style={{ color: isPneumonia ? 'var(--color-rose)' : 'var(--color-emerald)' }} />
            AI Diagnostic Assessment
          </h3>
          <p className="card-subtitle">
            Model forward inference on frozen 7.17M parameter checkpoint
          </p>
        </div>
        <Badge variant={isPneumonia ? 'rose' : 'emerald'} icon={isPneumonia ? AlertTriangle : CheckCircle2}>
          {isPneumonia ? 'Pathology Detected' : 'Normal / Negative'}
        </Badge>
      </div>

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '20px' }}>
        {/* Primary Prediction Display */}
        <div
          style={{
            backgroundColor: isPneumonia ? 'rgba(244, 63, 94, 0.08)' : 'rgba(16, 185, 129, 0.08)',
            border: `1px solid ${isPneumonia ? 'rgba(244, 63, 94, 0.3)' : 'rgba(16, 185, 129, 0.3)'}`,
            borderRadius: 'var(--radius-lg)',
            padding: '20px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <div>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Predicted Class
            </div>
            <div
              style={{
                fontSize: '1.75rem',
                fontWeight: 700,
                color: isPneumonia ? 'var(--color-rose)' : 'var(--color-emerald)',
                fontFamily: 'var(--font-display)',
                letterSpacing: '-0.02em',
              }}
            >
              {predicted_class_name}
            </div>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Confidence Score
            </div>
            <div className="telemetry-num" style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              {confidencePercent}%
            </div>
          </div>
        </div>

        {/* Probability Breakdown */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.8125rem' }}>
            <span style={{ color: 'var(--text-secondary)', fontWeight: 500 }}>Class Distribution</span>
            <span style={{ color: 'var(--text-muted)' }}>Calibrated Softmax</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {/* Normal Bar */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginBottom: '3px' }}>
                <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Normal</span>
                <span className="telemetry-num" style={{ color: 'var(--color-emerald)' }}>{normalProb}%</span>
              </div>
              <div className="progress-bar-container">
                <div
                  className="progress-bar-fill"
                  style={{ width: `${normalProb}%`, backgroundColor: 'var(--color-emerald)' }}
                />
              </div>
            </div>

            {/* Pneumonia Bar */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginBottom: '3px' }}>
                <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>Pneumonia</span>
                <span className="telemetry-num" style={{ color: 'var(--color-rose)' }}>{pneumoniaProb}%</span>
              </div>
              <div className="progress-bar-container">
                <div
                  className="progress-bar-fill"
                  style={{ width: `${pneumoniaProb}%`, backgroundColor: 'var(--color-rose)' }}
                />
              </div>
            </div>
          </div>
        </div>

        {/* Metadata Footer */}
        <div
          style={{
            marginTop: 'auto',
            paddingTop: '12px',
            borderTop: '1px solid var(--border-subtle)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            fontSize: '0.75rem',
            color: 'var(--text-muted)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            <ShieldCheck size={14} style={{ color: 'var(--color-cyan)' }} />
            <span>Model: {model_version}</span>
          </div>
          <span>Task: Binary Triage</span>
        </div>
      </div>
    </div>
  );
}
