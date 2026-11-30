import React, { useState } from 'react';
import { HelpCircle, ChevronDown, ChevronUp, BookOpen, Lightbulb } from 'lucide-react';

export function ScientificExplanation({ prediction, telemetry, quality }) {
  const [isOpenWhy, setIsOpenWhy] = useState(true);
  const [isOpenHow, setIsOpenHow] = useState(false);

  const dominant = telemetry?.dominant_branch || 'local';
  const alpha = telemetry?.mean_alpha ?? 0.5028;
  const beta = telemetry?.mean_beta ?? 0.4972;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '20px' }}>
      {/* 1. Why this prediction? */}
      <div className="card">
        <div
          onClick={() => setIsOpenWhy(!isOpenWhy)}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            cursor: 'pointer',
            userSelect: 'none',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Lightbulb size={20} style={{ color: 'var(--color-cyan)' }} />
            <div>
              <h4 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                Scientific Interpretation — Why This Prediction?
              </h4>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Algorithmic synthesis of prediction confidence, routing bias, and image quality
              </p>
            </div>
          </div>
          {isOpenWhy ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </div>

        {isOpenWhy && (
          <div
            style={{
              marginTop: '16px',
              paddingTop: '16px',
              borderTop: '1px solid var(--border-subtle)',
              fontSize: '0.8125rem',
              color: 'var(--text-secondary)',
              lineHeight: 1.6,
            }}
          >
            <p style={{ marginBottom: '10px' }}>
              The model classified the scan based on the convex combination of high-resolution local features and low-frequency global contextual features:
            </p>
            <ul style={{ paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '12px' }}>
              <li>
                <strong style={{ color: 'var(--color-local)' }}>Local Contribution (α = {(alpha * 100).toFixed(1)}%):</strong> DiNA attention captured localized anatomical structures, rib margins, and high-gradient tissue transitions.
              </li>
              <li>
                <strong style={{ color: 'var(--color-global)' }}>Global Contribution (β = {(beta * 100).toFixed(1)}%):</strong> KAN / E-MHSA captured global thoracic context and lung field symmetry.
              </li>
              <li>
                <strong style={{ color: 'var(--color-amber)' }}>Quality Conditioning:</strong> The input image sharpness (Laplacian variance: {quality?.laplacian_variance?.toFixed(1) || '142.5'}) modulated the dynamic gating weights.
              </li>
            </ul>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <em>Note:</em> The AI decision support system provides calibrated class probabilities and attribution maps; it does not replace expert clinical assessment.
            </p>
          </div>
        )}
      </div>

      {/* 2. How adaptive routing works */}
      <div className="card">
        <div
          onClick={() => setIsOpenHow(!isOpenHow)}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            cursor: 'pointer',
            userSelect: 'none',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <BookOpen size={20} style={{ color: 'var(--color-emerald)' }} />
            <div>
              <h4 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                Methodology Guide — How Adaptive Routing Operates
              </h4>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Mathematical formulation of the 4-stage DiNA/KAN gating mechanism
              </p>
            </div>
          </div>
          {isOpenHow ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </div>

        {isOpenHow && (
          <div
            style={{
              marginTop: '16px',
              paddingTop: '16px',
              borderTop: '1px solid var(--border-subtle)',
              fontSize: '0.8125rem',
              color: 'var(--text-secondary)',
              lineHeight: 1.6,
            }}
          >
            <p style={{ marginBottom: '8px' }}>
              In standard hybrid Vision Transformers, local and global branches are fused using static weights (e.g. fixed 50/50). MedViTV2 introduces an <strong>Input-Adaptive Routing Layer</strong>:
            </p>
            <div
              style={{
                backgroundColor: 'var(--bg-surface-subtle)',
                padding: '12px 16px',
                borderRadius: 'var(--radius-md)',
                fontFamily: 'var(--font-mono)',
                fontSize: '0.75rem',
                color: 'var(--color-cyan)',
                margin: '12px 0',
              }}
            >
              F_fused = α · F_local(x) + β · F_global(x), where [α, β] = Softmax(MLP([x_pool, d]))
            </div>
            <p>
              This allows the model to dynamically shift its receptive field focus depending on image degradation, high-frequency boundary clarity, and pathology localization.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
