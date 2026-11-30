import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { caseService } from '../services/caseService';
import { reportService } from '../services/reportService';
import { feedbackService } from '../services/feedbackService';
import { CaseStatusBadge } from '../components/cases/CaseStatusBadge';
import { TelemetryGauge } from '../components/studio/TelemetryGauge';
import { QualityCard } from '../components/studio/QualityCard';
import { QuadCamViewer } from '../components/studio/QuadCamViewer';
import { Button } from '../components/common/Button';
import { Badge } from '../components/common/Badge';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorAlert } from '../components/common/ErrorAlert';
import {
  ArrowLeft,
  Calendar,
  FileText,
  User,
  Activity,
  Layers,
  MessageSquare,
  Download,
  Star,
  ShieldCheck,
  CheckCircle2,
} from 'lucide-react';

export function CaseDetailPage() {
  const { caseId } = useParams();
  const [caseData, setCaseData] = useState(null);
  const [reports, setReports] = useState([]);
  const [feedbacks, setFeedbacks] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchCaseDetails = useCallback(async () => {
    if (!caseId) return;
    setLoading(true);
    setError(null);

    try {
      const [cResp, rResp, fResp] = await Promise.allSettled([
        caseService.getCase(caseId),
        reportService.listReportsForCase(caseId),
        feedbackService.listFeedbackForCase(caseId),
      ]);

      if (cResp.status === 'fulfilled') {
        setCaseData(cResp.value);
      } else {
        throw cResp.reason;
      }

      if (rResp.status === 'fulfilled') {
        setReports(rResp.value || []);
      }
      if (fResp.status === 'fulfilled') {
        setFeedbacks(fResp.value || []);
      }
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [caseId]);

  useEffect(() => {
    fetchCaseDetails();
  }, [fetchCaseDetails]);

  if (loading) {
    return (
      <div className="page-container">
        <LoadingSpinner message="Retrieving longitudinal case history..." size="lg" />
      </div>
    );
  }

  if (error || !caseData) {
    return (
      <div className="page-container">
        <ErrorAlert error={error || 'Case study not found'} />
        <Link to="/cases" className="btn btn-secondary">
          <ArrowLeft size={16} />
          <span>Return to Registry</span>
        </Link>
      </div>
    );
  }

  const primaryPrediction = caseData.predictions && caseData.predictions.length > 0 ? caseData.predictions[0] : null;

  return (
    <div className="page-container">
      {/* Header & Breadcrumb */}
      <div style={{ marginBottom: '20px' }}>
        <Link to="/cases" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '0.8125rem', color: 'var(--color-cyan)', textDecoration: 'none', marginBottom: '8px' }}>
          <ArrowLeft size={14} />
          <span>Back to Case Registry</span>
        </Link>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          <div>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', fontFamily: 'var(--font-display)' }}>
              Case #{caseData.id.substring(0, 8)}
            </h1>
            <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
              Patient Synthetic ID: <strong style={{ color: 'var(--text-primary)' }}>{caseData.patient_synthetic_id}</strong>
            </p>
          </div>
          <CaseStatusBadge status={caseData.status} />
        </div>
      </div>

      {/* Longitudinal Tab Bar */}
      <div className="tabs-container">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          <Activity size={16} />
          <span>Case Overview</span>
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'telemetry' ? 'active' : ''}`}
          onClick={() => setActiveTab('telemetry')}
        >
          <Layers size={16} />
          <span>Routing Telemetry</span>
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'reports' ? 'active' : ''}`}
          onClick={() => setActiveTab('reports')}
        >
          <FileText size={16} />
          <span>Clinical Reports ({reports.length})</span>
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'feedback' ? 'active' : ''}`}
          onClick={() => setActiveTab('feedback')}
        >
          <MessageSquare size={16} />
          <span>Clinician Reviews ({feedbacks.length})</span>
        </button>
      </div>

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
          <div className="card">
            <h3 className="card-title" style={{ marginBottom: '16px' }}>
              Study Information
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', fontSize: '0.875rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                <span style={{ color: 'var(--text-muted)' }}>Case UUID</span>
                <span className="telemetry-num" style={{ color: 'var(--text-primary)' }}>{caseData.id}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                <span style={{ color: 'var(--text-muted)' }}>Patient ID</span>
                <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{caseData.patient_synthetic_id}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                <span style={{ color: 'var(--text-muted)' }}>Modality</span>
                <span>{caseData.modality || 'Thoracic Radiography'}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                <span style={{ color: 'var(--text-muted)' }}>Anatomical Site</span>
                <span>{caseData.body_part || 'Thorax'}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '8px' }}>
                <span style={{ color: 'var(--text-muted)' }}>Created At</span>
                <span>{new Date(caseData.created_at).toLocaleString()}</span>
              </div>
            </div>
          </div>

          <div className="card">
            <h3 className="card-title" style={{ marginBottom: '16px' }}>
              Primary AI Finding
            </h3>
            {primaryPrediction ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ padding: '16px', backgroundColor: 'var(--bg-surface)', borderRadius: 'var(--radius-md)' }}>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Classification</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--color-cyan)', marginTop: '2px' }}>
                    {primaryPrediction.predicted_class_name}
                  </div>
                  <div style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
                    Confidence: {(primaryPrediction.confidence_score * 100).toFixed(2)}%
                  </div>
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  Model: {primaryPrediction.model_version || 'MedViTV2-Adaptive'}
                </div>
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
                No prediction recorded for this study.
              </p>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Routing Telemetry */}
      {activeTab === 'telemetry' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {primaryPrediction?.routing_telemetry ? (
            <TelemetryGauge telemetry={primaryPrediction.routing_telemetry} />
          ) : (
            <div className="card" style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>
              No dynamic routing telemetry recorded for this case study.
            </div>
          )}
          {primaryPrediction?.quality_telemetry && (
            <QualityCard quality={primaryPrediction.quality_telemetry} />
          )}
        </div>
      )}

      {/* Tab 3: Reports */}
      {activeTab === 'reports' && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Generated Clinical PDF Reports</h3>
            <Badge variant="emerald">{reports.length} Versions</Badge>
          </div>
          {reports.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {reports.map((rpt) => (
                <div
                  key={rpt.id}
                  style={{
                    backgroundColor: 'var(--bg-surface)',
                    borderRadius: 'var(--radius-md)',
                    padding: '16px 20px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    border: '1px solid var(--border-subtle)',
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <FileText size={18} style={{ color: 'var(--color-cyan)' }} />
                      <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                        Report v{rpt.version} (#{rpt.id.substring(0, 8)})
                      </span>
                      <Badge variant="emerald">{rpt.status.toUpperCase()}</Badge>
                    </div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                      Created: {new Date(rpt.created_at).toLocaleString()} • Size: {(rpt.file_size_bytes / 1024).toFixed(1)} KB
                    </div>
                  </div>

                  <a
                    href={reportService.getReportArtifactUrl(rpt.id)}
                    download={`medvit_report_${rpt.id}.pdf`}
                    className="btn btn-primary btn-sm"
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <Download size={14} />
                    <span>Download PDF</span>
                  </a>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
              No PDF reports generated yet for this case study.
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Clinician Feedback */}
      {activeTab === 'feedback' && (
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Clinician Reviews & Agreement History</h3>
            <Badge variant="cyan">{feedbacks.length} Reviews</Badge>
          </div>
          {feedbacks.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {feedbacks.map((fb) => (
                <div
                  key={fb.id}
                  style={{
                    backgroundColor: 'var(--bg-surface)',
                    borderRadius: 'var(--radius-md)',
                    padding: '16px 20px',
                    border: '1px solid var(--border-subtle)',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                        {fb.doctor_username ? `Dr. ${fb.doctor_username}` : 'Reviewing Clinician'}
                      </span>
                      <Badge variant={fb.agrees_with_ai ? 'emerald' : 'rose'}>
                        {fb.agrees_with_ai ? 'Concordant' : 'Discordant'}
                      </Badge>
                    </div>
                    <div style={{ display: 'flex', gap: '2px', color: '#f59e0b' }}>
                      {[...Array(fb.diagnostic_accuracy_rating || 5)].map((_, i) => (
                        <Star key={i} size={14} fill="#f59e0b" />
                      ))}
                    </div>
                  </div>
                  {fb.clinical_comments && (
                    <p style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', lineHeight: 1.4 }}>
                      "{fb.clinical_comments}"
                    </p>
                  )}
                  {fb.corrected_diagnosis && (
                    <p style={{ fontSize: '0.75rem', color: 'var(--color-rose)', marginTop: '4px' }}>
                      Corrected Diagnosis: <strong>{fb.corrected_diagnosis}</strong>
                    </p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
              No clinician feedback entries recorded yet for this case study.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
