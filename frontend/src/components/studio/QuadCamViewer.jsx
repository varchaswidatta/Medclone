import React, { useState } from 'react';
import { Eye, Maximize2, Sliders, Palette, ZoomIn, Info, AlertCircle } from 'lucide-react';
import { Badge } from '../common/Badge';
import { Modal } from '../common/Modal';

export function QuadCamViewer({
  explanation,
  rawImageBase64 = null,
  onColormapChange,
}) {
  const [opacity, setOpacity] = useState(60);
  const [selectedColormap, setSelectedColormap] = useState('turbo');
  const [enlargedPane, setEnlargedPane] = useState(null);

  if (!explanation && !rawImageBase64) {
    return null;
  }

  const visuals = explanation?.visuals_base64 || {};

  const inputImg = visuals.input_scan_base64
    ? `data:image/png;base64,${visuals.input_scan_base64}`
    : rawImageBase64;
  const localCam = visuals.local_cam_base64
    ? `data:image/png;base64,${visuals.local_cam_base64}`
    : null;
  const globalCam = visuals.global_cam_base64
    ? `data:image/png;base64,${visuals.global_cam_base64}`
    : null;
  const fusedCam = visuals.fused_cam_base64
    ? `data:image/png;base64,${visuals.fused_cam_base64}`
    : null;

  const panes = [
    {
      id: 'input',
      title: 'Original Medical Scan',
      badge: 'Input Radiograph',
      desc: 'Standardized 224×224×3 tensor',
      src: inputImg,
    },
    {
      id: 'local',
      title: 'Local Branch (DiNA)',
      badge: 'High-Frequency',
      desc: 'Dilated neighborhood attention (rib margins, edges)',
      src: localCam,
    },
    {
      id: 'global',
      title: 'Global Branch (KAN / E-MHSA)',
      badge: 'Low-Frequency',
      desc: 'Non-linear spline attention (cavity context)',
      src: globalCam,
    },
    {
      id: 'fused',
      title: 'Adaptive Fused CAM',
      badge: 'Multi-Scale Saliency',
      desc: 'Convex α·Local + β·Global combined heatmap',
      src: fusedCam,
    },
  ];

  const handleColormapSelect = (cmap) => {
    setSelectedColormap(cmap);
    if (onColormapChange) onColormapChange(cmap);
  };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <Eye size={20} style={{ color: 'var(--color-cyan)' }} />
            Multi-Branch Quad-CAM Explainability
          </h3>
          <p className="card-subtitle">
            Isolated visual attribution across Local (DiNA), Global (KAN), and Adaptive Fused pathways
          </p>
        </div>

        {/* Controls Toolbar */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {/* Opacity Slider */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sliders size={14} style={{ color: 'var(--text-muted)' }} />
            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Opacity: {opacity}%</span>
            <input
              type="range"
              min="10"
              max="100"
              value={opacity}
              onChange={(e) => setOpacity(Number(e.target.value))}
              style={{ width: '80px', accentColor: 'var(--color-cyan)', cursor: 'pointer' }}
            />
          </div>

          {/* Colormap Selector */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Palette size={14} style={{ color: 'var(--text-muted)' }} />
            <select
              className="select-field"
              value={selectedColormap}
              onChange={(e) => handleColormapSelect(e.target.value)}
              style={{ padding: '4px 8px', fontSize: '0.75rem', width: 'auto' }}
            >
              <option value="turbo">Turbo</option>
              <option value="jet">Jet</option>
              <option value="magma">Magma</option>
              <option value="viridis">Viridis</option>
            </select>
          </div>
        </div>
      </div>

      {/* 2x2 Quad-CAM Grid */}
      <div className="quadcam-grid">
        {panes.map((pane) => (
          <div key={pane.id} className="cam-pane">
            <div className="cam-pane-header">
              <span style={{ color: 'var(--text-primary)' }}>{pane.title}</span>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Badge variant={pane.id === 'fused' ? 'emerald' : pane.id === 'local' ? 'cyan' : 'neutral'}>
                  {pane.badge}
                </Badge>
                {pane.src && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => setEnlargedPane(pane)}
                    style={{ padding: '2px 6px', color: 'var(--text-muted)' }}
                    title="Enlarge view"
                  >
                    <Maximize2 size={14} />
                  </button>
                )}
              </div>
            </div>

            <div className="cam-image-wrapper">
              {pane.src ? (
                <img
                  src={pane.src}
                  alt={pane.title}
                  className="cam-img"
                  style={{ opacity: pane.id === 'input' ? 1 : opacity / 100 }}
                />
              ) : (
                <div style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
                  <AlertCircle size={24} style={{ margin: '0 auto 8px', color: 'var(--color-amber)' }} />
                  <p style={{ fontSize: '0.75rem' }}>Attribution Map Unavailable</p>
                </div>
              )}
            </div>

            <div style={{ padding: '8px 12px', fontSize: '0.6875rem', color: 'var(--text-muted)', backgroundColor: 'var(--bg-card)' }}>
              {pane.desc}
            </div>
          </div>
        ))}
      </div>

      {/* Attribution Disclaimer */}
      <div
        style={{
          marginTop: '16px',
          padding: '10px 14px',
          backgroundColor: 'var(--bg-surface-subtle)',
          borderRadius: 'var(--radius-md)',
          fontSize: '0.75rem',
          color: 'var(--text-muted)',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
        }}
      >
        <Info size={16} style={{ color: 'var(--color-cyan)', flexShrink: 0 }} />
        <span>
          <strong>Attribution Disclaimer:</strong> Grad-CAM highlights image regions associated with the model prediction. Visual heatmaps do not establish causal diagnosis or ground-truth lesion boundaries.
        </span>
      </div>

      {/* Enlarged Inspection Modal */}
      {enlargedPane && (
        <Modal
          isOpen={!!enlargedPane}
          onClose={() => setEnlargedPane(null)}
          title={`Detailed Inspection — ${enlargedPane.title}`}
          maxWidth="720px"
        >
          <div style={{ textAlign: 'center' }}>
            <div
              style={{
                backgroundColor: '#000000',
                borderRadius: 'var(--radius-lg)',
                overflow: 'hidden',
                aspectRatio: '1/1',
                maxHeight: '60vh',
                margin: '0 auto 16px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <img
                src={enlargedPane.src}
                alt={enlargedPane.title}
                style={{ width: '100%', height: '100%', objectFit: 'contain' }}
              />
            </div>
            <p style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)' }}>
              {enlargedPane.desc}
            </p>
          </div>
        </Modal>
      )}
    </div>
  );
}
