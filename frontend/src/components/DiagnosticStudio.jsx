import React, { useState, useRef } from 'react';
import { Upload, FileUp, CheckCircle, Image as ImageIcon, FileText, Scan, RefreshCw, AlertCircle } from 'lucide-react';

export default function DiagnosticStudio({
  samples,
  selectedSample,
  onSelectSample,
  onFileUpload,
  onAnalyze,
  isLoading,
  currentFile,
  metadata
}) {
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      onFileUpload(e.target.files[0]);
    }
  };

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Universal Medical Ingestion Studio</h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            Accepts clinical formats: <b>DICOM (.dcm)</b>, <b>NIfTI (.nii)</b>, <b>PDF</b>, <b>TIFF</b>, and <b>PNG/JPEG</b>
          </p>
        </div>

        {/* Quick Sample Selector */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600 }}>DEMO SCANS:</span>
          <div style={{ display: 'flex', gap: '0.35rem' }}>
            {samples.map((sample) => (
              <button
                key={sample.id}
                onClick={() => onSelectSample(sample)}
                className={`btn btn-sm ${selectedSample?.id === sample.id ? 'btn-primary' : 'btn-secondary'}`}
                style={{ fontSize: '0.75rem', padding: '0.3rem 0.65rem' }}
              >
                {sample.title.split('—')[1]?.trim() || sample.title}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '1.25rem' }}>
        {/* Drag & Drop Upload Zone */}
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          style={{
            border: `2px dashed ${dragActive ? 'var(--cyan-primary)' : 'rgba(148, 163, 184, 0.2)'}`,
            borderRadius: 'var(--radius-md)',
            padding: '2rem 1.5rem',
            textAlign: 'center',
            background: dragActive ? 'rgba(6, 182, 212, 0.05)' : 'rgba(14, 20, 36, 0.5)',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            minHeight: '180px'
          }}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".dcm,.dicom,.nii,.nii.gz,.pdf,.tif,.tiff,.png,.jpg,.jpeg"
            onChange={handleFileChange}
            style={{ display: 'none' }}
          />

          <div style={{
            width: '48px',
            height: '48px',
            borderRadius: '50%',
            background: 'rgba(6, 182, 212, 0.1)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: '0.75rem'
          }}>
            <FileUp size={24} color="var(--cyan-primary)" />
          </div>

          <p style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: '0.25rem' }}>
            {currentFile ? currentFile.name : 'Drop medical scan or click to browse'}
          </p>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            Auto-detects DICOM Windowing, NIfTI 3D Volumes, and PDF Reports
          </p>
        </div>

        {/* Metadata & Trigger Panel */}
        <div style={{
          background: 'rgba(14, 20, 36, 0.6)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-md)',
          padding: '1.25rem',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between'
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
              <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-muted)' }}>INGESTION METADATA</span>
              <span className="badge badge-indigo">{metadata?.format || 'Awaiting Upload'}</span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.65rem', fontSize: '0.8rem' }}>
              <div>
                <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>MODALITY</span>
                <span className="mono" style={{ fontWeight: 600 }}>{metadata?.modality || '—'}</span>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>ANATOMICAL REGION</span>
                <span className="mono" style={{ fontWeight: 600 }}>{metadata?.body_part || '—'}</span>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>PATIENT / CASE ID</span>
                <span className="mono" style={{ fontWeight: 600 }}>{metadata?.patient_id || 'ANON-882'}</span>
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)', display: 'block', fontSize: '0.7rem' }}>TARGET DOMAIN</span>
                <span className="mono" style={{ fontWeight: 600, color: 'var(--cyan-primary)' }}>
                  {metadata?.patient_species || 'Human'}
                </span>
              </div>
            </div>
          </div>

          <button
            onClick={onAnalyze}
            disabled={isLoading}
            className="btn btn-primary"
            style={{ width: '100%', marginTop: '1rem', padding: '0.85rem' }}
          >
            {isLoading ? (
              <>
                <RefreshCw size={18} className="animate-spin-slow" />
                Executing Adaptive Feature Routing...
              </>
            ) : (
              <>
                <Scan size={18} />
                Run MedViTV2 Inference & Grad-CAM
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
