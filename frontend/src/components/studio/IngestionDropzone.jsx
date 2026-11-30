import React, { useState, useRef, useEffect } from 'react';
import { UploadCloud, FileCheck, AlertCircle, Image as ImageIcon, X } from 'lucide-react';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';

const ALLOWED_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.tiff', '.tif', '.dcm', '.nii', '.nii.gz'];
const MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024; // 50MB

export function IngestionDropzone({
  onAnalyze,
  isAnalyzing = false,
  selectedBenchmark = 'pneumoniamnist',
  onBenchmarkChange,
}) {
  const [dragOver, setDragOver] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [patientId, setPatientId] = useState('ANON-CASE-' + Math.floor(100 + Math.random() * 900));
  const [anatomicalSite, setAnatomicalSite] = useState('Thorax');
  const [validationError, setValidationError] = useState(null);
  const fileInputRef = useRef(null);

  // Clean up preview object URL on unmount or change
  useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  const validateAndSetFile = (file) => {
    setValidationError(null);
    if (!file) return;

    const lowerName = file.name.toLowerCase();
    const isAllowed = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
    if (!isAllowed) {
      setValidationError(`Unsupported medical image format. Supported formats: DICOM (.dcm), NIfTI (.nii, .nii.gz), PNG, JPEG, TIFF.`);
      return;
    }

    if (file.size > MAX_FILE_SIZE_BYTES) {
      setValidationError(`File size (${(file.size / (1024 * 1024)).toFixed(1)}MB) exceeds the 50MB limit.`);
      return;
    }

    setSelectedFile(file);

    // Create preview if raster format
    if (file.type.startsWith('image/') || lowerName.endsWith('.png') || lowerName.endsWith('.jpg') || lowerName.endsWith('.jpeg')) {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
    } else {
      setPreviewUrl(null); // DICOM / NIfTI non-raster
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  const handleClear = () => {
    setSelectedFile(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setValidationError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setValidationError('Please select or drop a medical radiograph scan.');
      return;
    }
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('benchmark_name', selectedBenchmark);
    formData.append('patient_id', patientId || 'ANON-CASE');
    formData.append('anatomical_site', anatomicalSite || 'Thorax');
    onAnalyze(formData);
  };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title">
            <UploadCloud size={20} style={{ color: 'var(--color-cyan)' }} />
            Medical Image Ingestion
          </h3>
          <p className="card-subtitle">
            Secure Stage 3 standardization & 224×224 tensor preparation
          </p>
        </div>
        <Badge variant="cyan">Multi-Format Ingest</Badge>
      </div>

      <form onSubmit={handleSubmit}>
        {/* Dropzone Area */}
        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => !selectedFile && fileInputRef.current?.click()}
          style={{
            border: `2px dashed ${dragOver ? 'var(--color-cyan)' : 'var(--border-default)'}`,
            backgroundColor: dragOver ? 'var(--color-cyan-glow)' : 'var(--bg-surface-subtle)',
            borderRadius: 'var(--radius-lg)',
            padding: selectedFile ? '16px' : '36px 20px',
            textAlign: 'center',
            cursor: selectedFile ? 'default' : 'pointer',
            transition: 'all 0.2s ease',
            marginBottom: '16px',
            position: 'relative',
          }}
        >
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            accept=".png,.jpg,.jpeg,.tiff,.tif,.dcm,.nii,.nii.gz"
            style={{ display: 'none' }}
          />

          {selectedFile ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px', textAlign: 'left' }}>
              <div
                style={{
                  width: '72px',
                  height: '72px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: '#000000',
                  border: '1px solid var(--border-subtle)',
                  overflow: 'hidden',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}
              >
                {previewUrl ? (
                  <img src={previewUrl} alt="Scan preview" style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                ) : (
                  <FileCheck size={28} style={{ color: 'var(--color-cyan)' }} />
                )}
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '2px' }}>
                  <span style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-primary)', wordBreak: 'break-all' }}>
                    {selectedFile.name}
                  </span>
                  <Badge variant="emerald">Validated</Badge>
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  Size: {(selectedFile.size / 1024).toFixed(1)} KB • Type: {selectedFile.type || 'DICOM/NIfTI'}
                </div>
              </div>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={handleClear}
                aria-label="Remove image"
                style={{ color: 'var(--color-rose)' }}
              >
                <X size={18} />
              </button>
            </div>
          ) : (
            <div>
              <div
                style={{
                  width: '48px',
                  height: '48px',
                  borderRadius: '50%',
                  backgroundColor: 'rgba(6, 182, 212, 0.1)',
                  color: 'var(--color-cyan)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '0 auto 12px',
                }}
              >
                <UploadCloud size={24} />
              </div>
              <p style={{ fontSize: '0.9375rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
                Drag & drop medical scan here, or <span style={{ color: 'var(--color-cyan)' }}>browse</span>
              </p>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Accepts DICOM (.dcm), NIfTI (.nii, .nii.gz), PNG, JPEG, TIFF (Max 50MB)
              </p>
            </div>
          )}
        </div>

        {validationError && (
          <div
            style={{
              padding: '10px 14px',
              backgroundColor: 'rgba(244, 63, 94, 0.1)',
              border: '1px solid rgba(244, 63, 94, 0.3)',
              borderRadius: 'var(--radius-md)',
              color: 'var(--color-rose)',
              fontSize: '0.8125rem',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              marginBottom: '16px',
            }}
          >
            <AlertCircle size={16} style={{ flexShrink: 0 }} />
            <span>{validationError}</span>
          </div>
        )}

        {/* Metadata Controls */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label">De-Identified Patient ID</label>
            <input
              type="text"
              className="input-field"
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
              placeholder="e.g. ANON-CASE-204"
            />
          </div>

          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label">Target Benchmark</label>
            <select
              className="select-field"
              value={selectedBenchmark}
              onChange={(e) => onBenchmarkChange && onBenchmarkChange(e.target.value)}
            >
              <option value="pneumoniamnist">PneumoniaMNIST (Flagship Model D)</option>
              <option value="chest_xray">Chest X-Ray (Standard Thoracic)</option>
              <option value="pathmnist">PathMNIST (Histopathology)</option>
              <option value="dermamnist">DermaMNIST (Dermatology)</option>
            </select>
          </div>
        </div>

        {/* Action Button */}
        <Button
          type="submit"
          variant="primary"
          size="lg"
          style={{ width: '100%' }}
          loading={isAnalyzing}
          disabled={!selectedFile || isAnalyzing}
        >
          {isAnalyzing ? 'Executing Adaptive Ingestion & Inference...' : 'Run Input-Adaptive Analysis'}
        </Button>
      </form>
    </div>
  );
}
