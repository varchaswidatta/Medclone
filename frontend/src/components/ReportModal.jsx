import React, { useState } from 'react';
import { X, Download, FileText, Check, ShieldCheck, Printer } from 'lucide-react';

export default function ReportModal({ isOpen, onClose, analysisData, onDownloadPdf, isDownloading }) {
  if (!isOpen || !analysisData) return null;

  const { diagnosis, metadata, routing_telemetry, degradation, visuals } = analysisData;

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      zIndex: 100,
      background: 'rgba(3, 7, 18, 0.8)',
      backdropFilter: 'blur(12px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1.5rem'
    }}>
      <div className="glass-panel" style={{
        maxWidth: '800px',
        width: '100%',
        maxHeight: '90vh',
        overflowY: 'auto',
        padding: '2rem',
        border: '1px solid rgba(6, 182, 212, 0.3)',
        background: '#0c1222'
      }}>
        {/* Modal Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <FileText size={24} color="var(--cyan-primary)" />
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Clinical Diagnostic Report Preview</h2>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Automated synthesis from MedViTV2 Adaptive Feature Routing + Knowledge Base
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="btn btn-secondary btn-sm"
            style={{ borderRadius: '50%', width: '32px', height: '32px', padding: 0 }}
          >
            <X size={16} />
          </button>
        </div>

        {/* Report Preview Body */}
        <div style={{ background: '#090d1a', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '1.5rem', marginBottom: '1.5rem' }}>
          {/* Top Banner */}
          <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '2px solid var(--cyan-primary)', paddingBottom: '0.75rem', marginBottom: '1rem' }}>
            <div>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--cyan-primary)' }}>MEDVITV2 DIAGNOSTIC SYSTEM</h3>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Input-Adaptive Local-Global Architecture</p>
            </div>
            <div style={{ textAlign: 'right', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
              <p><b>Case ID:</b> {metadata?.patient_id || 'ANON-882'}</p>
              <p><b>Domain:</b> {analysisData.species?.toUpperCase() || 'HUMAN'}</p>
            </div>
          </div>

          {/* Diagnosis Headline */}
          <div style={{ padding: '0.75rem 1rem', background: 'rgba(6, 182, 212, 0.08)', borderRadius: 'var(--radius-sm)', marginBottom: '1rem' }}>
            <span style={{ fontSize: '0.7rem', color: 'var(--cyan-primary)', fontWeight: 700 }}>PRIMARY DIAGNOSIS FINDING</span>
            <p style={{ fontSize: '1.15rem', fontWeight: 800 }}>{diagnosis?.diagnosis_name} ({Math.round(diagnosis?.confidence * 100)}% Confidence)</p>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Anatomical Region: {diagnosis?.anatomical_region}</p>
          </div>

          {/* 4 Images */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '0.5rem', marginBottom: '1rem' }}>
            <img src={visuals?.original_scan} alt="Original" style={{ width: '100%', borderRadius: '4px', border: '1px solid var(--border-subtle)' }} />
            <img src={visuals?.fused_cam} alt="Fused" style={{ width: '100%', borderRadius: '4px', border: '1px solid var(--cyan-primary)' }} />
            <img src={visuals?.local_cam} alt="Local" style={{ width: '100%', borderRadius: '4px', border: '1px solid var(--border-subtle)' }} />
            <img src={visuals?.global_cam} alt="Global" style={{ width: '100%', borderRadius: '4px', border: '1px solid var(--border-subtle)' }} />
          </div>

          {/* Telemetry Summary */}
          <div style={{ marginBottom: '1rem' }}>
            <h4 style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
              Adaptive Routing Breakdown:
            </h4>
            <div style={{ display: 'flex', gap: '0.75rem', fontSize: '0.75rem' }}>
              {routing_telemetry?.stages?.map((s) => (
                <div key={s.stage} style={{ background: 'rgba(15, 23, 42, 0.7)', padding: '0.35rem 0.65rem', borderRadius: '4px' }}>
                  <b>Stage {s.stage}:</b> α={s.alpha} / β={s.beta}
                </div>
              ))}
            </div>
          </div>

          {/* Pathogens */}
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
            <p><b>Etiology:</b> {diagnosis?.typical_causes?.join('; ')}</p>
            <p><b>Bacterial Pathogens:</b> {diagnosis?.common_pathogens?.bacterial?.join(', ') || 'None'}</p>
            <p><b>Viral Pathogens:</b> {diagnosis?.common_pathogens?.viral?.join(', ') || 'None'}</p>
          </div>
        </div>

        {/* Actions */}
        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
          <button onClick={onClose} className="btn btn-secondary">
            Close Preview
          </button>
          <button onClick={onDownloadPdf} disabled={isDownloading} className="btn btn-primary">
            <Download size={16} />
            {isDownloading ? 'Generating PDF...' : 'Download Official PDF Report'}
          </button>
        </div>
      </div>
    </div>
  );
}
