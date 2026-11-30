import React from 'react';
import { Layers, Zap, Eye, Database, Cpu, Sparkles } from 'lucide-react';

export default function HeroSection({ onExploreSamples }) {
  return (
    <section style={{
      padding: '2.5rem 0 1.5rem 0',
      position: 'relative'
    }}>
      <div style={{
        display: 'grid',
        gridTemplateColumns: '1.2fr 0.8fr',
        gap: '2.5rem',
        alignItems: 'center'
      }}>
        {/* Left Headline */}
        <div>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
            <span className="badge badge-cyan">
              <Sparkles size={13} /> THESIS ARCHITECTURE (STEP 5)
            </span>
            <span className="badge badge-indigo">
              DEGRADATION-AWARE GATING
            </span>
          </div>

          <h1 style={{
            fontSize: '2.4rem',
            lineHeight: 1.15,
            fontWeight: 800,
            marginBottom: '1rem',
            background: 'linear-gradient(135deg, #ffffff 0%, #cbd5e1 50%, #94a3b8 100%)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent'
          }}>
            Input-Adaptive Local–Global Feature Routing for MedViTV2
          </h1>

          <p style={{
            fontSize: '1.05rem',
            color: 'var(--text-secondary)',
            marginBottom: '1.5rem',
            lineHeight: 1.6
          }}>
            Dynamically arbitrating between fine-grained localized textures (<b>DiNA / LFP</b>) and broad contextual anatomy (<b>KAN / GFP</b>) via differentiable degradation quality conditioning.
          </p>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.85rem' }}>
            <button
              onClick={onExploreSamples}
              className="btn btn-primary"
            >
              <Zap size={16} />
              Launch Clinical Ingestion Studio
            </button>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '1rem',
              color: 'var(--text-muted)',
              fontSize: '0.85rem',
              marginLeft: '0.5rem'
            }}>
              <span>• DICOM / NIfTI / PDF / TIFF</span>
              <span>• Multi-Branch Grad-CAM</span>
            </div>
          </div>
        </div>

        {/* Right: Interactive Architecture Pillar Card */}
        <div className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(6, 182, 212, 0.25)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Layers size={18} color="var(--cyan-primary)" />
              <h3 style={{ fontSize: '0.95rem', fontWeight: 700 }}>System Architecture Overview</h3>
            </div>
            <span className="badge badge-emerald" style={{ fontSize: '0.65rem' }}>DUAL-LAYER MODEL</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {/* Layer A */}
            <div style={{
              padding: '0.85rem',
              background: 'rgba(6, 182, 212, 0.06)',
              borderRadius: 'var(--radius-md)',
              border: '1px solid rgba(6, 182, 212, 0.2)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
                <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--cyan-primary)' }}>
                  LAYER A — CORE ML NOVELTY (Thesis Contribution)
                </span>
                <span className="mono" style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>F_adaptive = α·F_L + β·F_G</span>
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                MedViTV2 Hierarchical Backbone + Quality Encoder (Laplacian/FFT) + Adaptive Router MLP + KAN Head.
              </p>
            </div>

            {/* Layer B */}
            <div style={{
              padding: '0.85rem',
              background: 'rgba(99, 102, 241, 0.06)',
              borderRadius: 'var(--radius-md)',
              border: '1px solid rgba(99, 102, 241, 0.2)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
                <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--indigo-primary)' }}>
                  LAYER B — DEPLOYMENT & CLINICAL KNOWLEDGE
                </span>
                <span className="mono" style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Universal Ingestion</span>
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                Multi-format parser (DICOM/NIfTI/PDF/TIFF) + Pathology Knowledge Base (Causes/Pathogens/Anatomy) + PDF Report Generator.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
