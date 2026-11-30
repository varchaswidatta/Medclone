import React, { useState } from 'react';
import { Eye, EyeOff, Layers, ZoomIn, Info } from 'lucide-react';

export default function GradCamViewer({ visuals, diagnosis }) {
  const [activeTab, setActiveTab] = useState('fused'); // 'fused' | 'split' | 'local' | 'global'

  if (!visuals || !visuals.original_scan) {
    return (
      <div className="glass-panel" style={{ padding: '2rem', textAlign: 'center' }}>
        <p style={{ color: 'var(--text-muted)' }}>Awaiting inference to render Grad-CAM heatmaps...</p>
      </div>
    );
  }

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <Eye size={20} color="var(--cyan-primary)" />
          <div>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>Multi-Branch Grad-CAM Visualizer</h3>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Inspect isolated activations across Local (DiNA) vs Global (KAN) pathways
            </p>
          </div>
        </div>

        {/* View Mode Tabs */}
        <div style={{
          display: 'flex',
          background: 'rgba(14, 20, 36, 0.8)',
          padding: '0.2rem',
          borderRadius: 'var(--radius-full)',
          border: '1px solid var(--border-subtle)'
        }}>
          <button
            onClick={() => setActiveTab('split')}
            className={`btn btn-sm ${activeTab === 'split' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: 'var(--radius-full)', fontSize: '0.75rem', padding: '0.25rem 0.65rem' }}
          >
            4-Panel Split
          </button>
          <button
            onClick={() => setActiveTab('fused')}
            className={`btn btn-sm ${activeTab === 'fused' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: 'var(--radius-full)', fontSize: '0.75rem', padding: '0.25rem 0.65rem' }}
          >
            Adaptive Fused
          </button>
          <button
            onClick={() => setActiveTab('local')}
            className={`btn btn-sm ${activeTab === 'local' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: 'var(--radius-full)', fontSize: '0.75rem', padding: '0.25rem 0.65rem' }}
          >
            Local (F_L)
          </button>
          <button
            onClick={() => setActiveTab('global')}
            className={`btn btn-sm ${activeTab === 'global' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: 'var(--radius-full)', fontSize: '0.75rem', padding: '0.25rem 0.65rem' }}
          >
            Global (F_G)
          </button>
        </div>
      </div>

      {/* 4-Panel Grid View */}
      {activeTab === 'split' ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem' }}>
          {/* Panel 1: Original */}
          <div style={{ background: 'rgba(14, 20, 36, 0.6)', borderRadius: 'var(--radius-md)', padding: '0.5rem', border: '1px solid var(--border-subtle)' }}>
            <img
              src={visuals.original_scan}
              alt="Original Medical Scan"
              style={{ width: '100%', height: 'auto', borderRadius: 'var(--radius-sm)', display: 'block' }}
            />
            <p style={{ textAlign: 'center', fontSize: '0.75rem', fontWeight: 600, marginTop: '0.5rem', color: 'var(--text-secondary)' }}>
              1. Input Medical Scan
            </p>
          </div>

          {/* Panel 2: Adaptive Fused */}
          <div style={{ background: 'rgba(14, 20, 36, 0.6)', borderRadius: 'var(--radius-md)', padding: '0.5rem', border: '1px solid rgba(6, 182, 212, 0.4)' }}>
            <img
              src={visuals.fused_cam}
              alt="Fused Grad-CAM"
              style={{ width: '100%', height: 'auto', borderRadius: 'var(--radius-sm)', display: 'block' }}
            />
            <p style={{ textAlign: 'center', fontSize: '0.75rem', fontWeight: 600, marginTop: '0.5rem', color: 'var(--cyan-primary)' }}>
              2. Adaptive Fused (F_adaptive)
            </p>
          </div>

          {/* Panel 3: Local CAM */}
          <div style={{ background: 'rgba(14, 20, 36, 0.6)', borderRadius: 'var(--radius-md)', padding: '0.5rem', border: '1px solid var(--border-subtle)' }}>
            <img
              src={visuals.local_cam}
              alt="Local Branch CAM"
              style={{ width: '100%', height: 'auto', borderRadius: 'var(--radius-sm)', display: 'block' }}
            />
            <p style={{ textAlign: 'center', fontSize: '0.75rem', fontWeight: 600, marginTop: '0.5rem', color: '#f43f5e' }}>
              3. Local Pathway (DiNA / F_L)
            </p>
          </div>

          {/* Panel 4: Global CAM */}
          <div style={{ background: 'rgba(14, 20, 36, 0.6)', borderRadius: 'var(--radius-md)', padding: '0.5rem', border: '1px solid var(--border-subtle)' }}>
            <img
              src={visuals.global_cam}
              alt="Global Branch CAM"
              style={{ width: '100%', height: 'auto', borderRadius: 'var(--radius-sm)', display: 'block' }}
            />
            <p style={{ textAlign: 'center', fontSize: '0.75rem', fontWeight: 600, marginTop: '0.5rem', color: 'var(--indigo-primary)' }}>
              4. Global Pathway (KAN / F_G)
            </p>
          </div>
        </div>
      ) : (
        /* Focused Single View */
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          background: 'rgba(14, 20, 36, 0.4)',
          borderRadius: 'var(--radius-md)',
          padding: '1rem',
          border: '1px solid var(--border-subtle)'
        }}>
          <div style={{ maxWidth: '380px', width: '100%' }}>
            <img
              src={
                activeTab === 'fused' ? visuals.fused_cam :
                activeTab === 'local' ? visuals.local_cam :
                activeTab === 'global' ? visuals.global_cam : visuals.original_scan
              }
              alt="Focused Grad-CAM view"
              style={{ width: '100%', height: 'auto', borderRadius: 'var(--radius-md)', display: 'block', boxShadow: 'var(--shadow-card)' }}
            />
            <p style={{ textAlign: 'center', fontSize: '0.85rem', fontWeight: 600, marginTop: '0.75rem', color: 'var(--cyan-primary)' }}>
              {activeTab === 'fused' ? 'Adaptive Fused Representation (F_adaptive = α·F_L + β·F_G)' :
               activeTab === 'local' ? 'Local Feature Branch (DiNA Fine Texture & Edge Focus)' :
               'Global Feature Branch (KAN Context & Anatomical Topology)'}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
