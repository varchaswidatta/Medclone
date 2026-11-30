import React, { useState } from 'react';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { FileText, Download, CheckCircle2, ShieldCheck, Eye, RefreshCw } from 'lucide-react';
import { reportService } from '../../services/reportService';
import { Badge } from '../common/Badge';

export function ReportModal({
  isOpen,
  onClose,
  predictionId,
  caseId,
  existingReports = [],
  onReportGenerated,
}) {
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentReport, setCurrentReport] = useState(existingReports[0] || null);
  const [doctorNotes, setDoctorNotes] = useState('AI decision support analysis verified.');
  const [reportStatus, setReportStatus] = useState('approved');
  const [error, setError] = useState(null);

  const handleGenerate = async () => {
    if (!predictionId) return;

    setIsGenerating(true);
    setError(null);

    try {
      const payload = {
        prediction_id: predictionId,
        case_id: caseId || undefined,
        doctor_notes: doctorNotes,
        status: reportStatus,
        version: '1.0',
      };

      const report = await reportService.generateReport(payload);
      setCurrentReport(report);
      if (onReportGenerated) onReportGenerated(report);
    } catch (err) {
      setError(err.message || 'Failed to generate clinical PDF report');
    } finally {
      setIsGenerating(false);
    }
  };

  const artifactUrl = currentReport ? reportService.getReportArtifactUrl(currentReport.id) : null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Automated Two-Page Clinical PDF Report"
      maxWidth="840px"
    >
      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {error && (
          <div style={{ padding: '10px 14px', backgroundColor: 'rgba(244, 63, 94, 0.1)', color: 'var(--color-rose)', borderRadius: 'var(--radius-md)', fontSize: '0.8125rem' }}>
            {error}
          </div>
        )}

        {currentReport ? (
          <div>
            {/* Report Metadata Banner */}
            <div
              style={{
                backgroundColor: 'var(--bg-surface)',
                borderRadius: 'var(--radius-lg)',
                border: '1px solid var(--border-subtle)',
                padding: '16px 20px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                marginBottom: '16px',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <FileText size={18} style={{ color: 'var(--color-cyan)' }} />
                  <span style={{ fontSize: '0.9375rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                    Report #{currentReport.id.substring(0, 8)} (v{currentReport.version})
                  </span>
                  <Badge variant="emerald">{currentReport.status.toUpperCase()}</Badge>
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  Size: {(currentReport.file_size_bytes / 1024).toFixed(1)} KB • Checksum: {currentReport.sha256_checksum?.substring(0, 16)}...
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px' }}>
                <a
                  href={artifactUrl}
                  download={`medvit_report_${currentReport.id}.pdf`}
                  className="btn btn-emerald btn-sm"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <Download size={14} />
                  <span>Download PDF</span>
                </a>
                <Button variant="secondary" size="sm" icon={RefreshCw} onClick={handleGenerate} loading={isGenerating}>
                  Regenerate
                </Button>
              </div>
            </div>

            {/* Embedded PDF Viewer */}
            <div
              style={{
                borderRadius: 'var(--radius-lg)',
                overflow: 'hidden',
                border: '1px solid var(--border-default)',
                height: '520px',
                backgroundColor: '#1e293b',
              }}
            >
              <iframe
                src={`${artifactUrl}#toolbar=0`}
                title="Clinical PDF Report Preview"
                style={{ width: '100%', height: '100%', border: 'none' }}
              />
            </div>
          </div>
        ) : (
          <div style={{ padding: '24px 0' }}>
            <div style={{ marginBottom: '16px' }}>
              <h4 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
                Compile Clinical Report
              </h4>
              <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
                Generates a standardized 2-page PDF including input scan, AI prediction, 4-stage routing telemetry, Quad-CAM heatmaps, and doctor review sign-off.
              </p>
            </div>

            <div className="input-group">
              <label className="input-label">Doctor Sign-Off Notes</label>
              <textarea
                className="textarea-field"
                rows={3}
                value={doctorNotes}
                onChange={(e) => setDoctorNotes(e.target.value)}
                placeholder="Enter clinical review notes to embed into the PDF..."
              />
            </div>

            <div className="input-group">
              <label className="input-label">Approval Status</label>
              <select
                className="select-field"
                value={reportStatus}
                onChange={(e) => setReportStatus(e.target.value)}
              >
                <option value="approved">Approved (Digital Sign-Off)</option>
                <option value="reviewed">Reviewed (Pending Review)</option>
                <option value="draft">Draft (Preliminary AI Triage)</option>
              </select>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '16px' }}>
              <Button variant="secondary" onClick={onClose}>
                Cancel
              </Button>
              <Button variant="primary" icon={FileText} onClick={handleGenerate} loading={isGenerating}>
                {isGenerating ? 'Compiling 2-Page PDF...' : 'Generate Clinical PDF'}
              </Button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
