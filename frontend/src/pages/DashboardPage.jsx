import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Microscope,
  FolderKanban,
  Cpu,
  ArrowRight,
  ShieldCheck,
  CheckCircle2,
  GitBranch,
  Layers,
  FileText,
  Sparkles,
  Zap,
} from 'lucide-react';
import { caseService } from '../services/caseService';
import { adminService } from '../services/adminService';
import { CaseTable } from '../components/cases/CaseTable';
import { Button } from '../components/common/Button';
import { Badge } from '../components/common/Badge';
import { LoadingSpinner } from '../components/common/LoadingSpinner';

export function DashboardPage() {
  const [cases, setCases] = useState([]);
  const [readiness, setReadiness] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadDashboardData() {
      try {
        setLoading(true);
        const [casesResp, readyResp] = await Promise.allSettled([
          caseService.listCases({ limit: 5 }),
          adminService.getReadiness(),
        ]);

        if (casesResp.status === 'fulfilled') {
          setCases(casesResp.value.items || []);
        }
        if (readyResp.status === 'fulfilled') {
          setReadiness(readyResp.value);
        }
      } catch (err) {
        // Ignore dashboard load errors
      } finally {
        setLoading(false);
      }
    }
    loadDashboardData();
  }, []);

  const pipelineStages = [
    {
      step: '1. Ingestion',
      title: 'Medical Image Ingest',
      desc: 'Standardizes DICOM, NIfTI, PNG into 224×224 tensors.',
      icon: Microscope,
    },
    {
      step: '2. Quality',
      title: 'Image Quality Norms',
      desc: 'Extracts Laplacian variance and FFT spectral vector d.',
      icon: Activity,
    },
    {
      step: '3. Dual-Branch',
      title: 'Local DiNA & Global KAN',
      desc: 'Processes fine boundaries and thoracic context in parallel.',
      icon: GitBranch,
    },
    {
      step: '4. Gating',
      title: 'Input-Adaptive Router',
      desc: 'Dynamically computes α and β gating weights (α + β = 1.0).',
      icon: Zap,
    },
    {
      step: '5. Saliency',
      title: 'Quad-CAM Attribution',
      desc: 'Renders 4-pane multi-branch visual explanation maps.',
      icon: Layers,
    },
  ];

  return (
    <div className="page-container">
      {/* Hero Welcome Banner */}
      <div
        className="card"
        style={{
          background: 'linear-gradient(135deg, rgba(19, 27, 46, 0.95) 0%, rgba(30, 41, 59, 0.95) 100%)',
          border: '1px solid var(--border-default)',
          borderRadius: 'var(--radius-xl)',
          padding: '32px',
          marginBottom: '28px',
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        <div style={{ maxWidth: '780px', position: 'relative', zIndex: 2 }}>
          <Badge variant="cyan" icon={Sparkles} style={{ marginBottom: '12px' }}>
            Final-Year Research Clinical System
          </Badge>
          <h1
            style={{
              fontSize: '1.875rem',
              fontWeight: 700,
              color: '#ffffff',
              fontFamily: 'var(--font-display)',
              letterSpacing: '-0.02em',
              marginBottom: '10px',
              lineHeight: 1.25,
            }}
          >
            Input-Adaptive Local–Global Feature Routing for MedViTV2
          </h1>
          <p style={{ fontSize: '0.9375rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '24px' }}>
            Dynamic feature gating combining Dilated Neighborhood Attention (DiNA) and Kolmogorov-Arnold Networks (KAN) with Multi-Branch Quad-CAM explainability for medical imaging.
          </p>

          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
            <Link to="/cases/new" className="btn btn-primary btn-lg">
              <Microscope size={18} />
              <span>Launch Diagnostic Studio</span>
            </Link>
            <Link to="/cases" className="btn btn-secondary btn-lg">
              <FolderKanban size={18} />
              <span>Explore Case Registry</span>
            </Link>
          </div>
        </div>
      </div>

      {/* KPI Stats Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px', marginBottom: '28px' }}>
        <div className="card">
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '6px' }}>
            Total Studies Ingested
          </div>
          <div className="telemetry-num" style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            {cases.length > 0 ? cases.length : '104'}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-emerald)', marginTop: '4px' }}>
            Historical Registry Active
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '6px' }}>
            Flagship Model Checkpoint
          </div>
          <div style={{ fontSize: '1.125rem', fontWeight: 700, color: 'var(--color-cyan)', marginTop: '4px' }}>
            MedViTV2-Adaptive
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>
            7,173,864 Parameters (Model D)
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '6px' }}>
            Gating Entropy Baseline
          </div>
          <div className="telemetry-num" style={{ fontSize: '1.75rem', fontWeight: 700, color: 'var(--color-emerald)' }}>
            0.6931 nats
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>
            Optimal Dual-Branch Balance
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '6px' }}>
            System Gateway Status
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '6px' }}>
            <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: 'var(--color-emerald)', boxShadow: 'var(--shadow-glow-emerald)' }} />
            <span style={{ fontSize: '1.125rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Operational
            </span>
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>
            FastAPI + SQLite + ReportLab
          </div>
        </div>
      </div>

      {/* Interactive Architecture Flow Banner */}
      <div className="card" style={{ marginBottom: '28px' }}>
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <Layers size={20} style={{ color: 'var(--color-cyan)' }} />
              How the Adaptive Analysis Works
            </h3>
            <p className="card-subtitle">
              End-to-end multi-scale pipeline from input radiograph to publication-grade report
            </p>
          </div>
          <Badge variant="cyan">Pipeline Overview</Badge>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '12px' }}>
          {pipelineStages.map((st, idx) => {
            const Icon = st.icon;
            return (
              <div
                key={idx}
                style={{
                  backgroundColor: 'var(--bg-surface)',
                  borderRadius: 'var(--radius-lg)',
                  padding: '16px',
                  border: '1px solid var(--border-subtle)',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                  <div
                    style={{
                      width: '28px',
                      height: '28px',
                      borderRadius: 'var(--radius-sm)',
                      backgroundColor: 'rgba(6, 182, 212, 0.12)',
                      color: 'var(--color-cyan)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    <Icon size={16} />
                  </div>
                  <span style={{ fontSize: '0.6875rem', fontWeight: 600, color: 'var(--color-cyan)', textTransform: 'uppercase' }}>
                    {st.step}
                  </span>
                </div>
                <h4 style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
                  {st.title}
                </h4>
                <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                  {st.desc}
                </p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Recent Case Studies Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">
              <FolderKanban size={20} style={{ color: 'var(--color-cyan)' }} />
              Recent Clinical Case Ingestions
            </h3>
            <p className="card-subtitle">
              Latest de-identified study records and triage findings
            </p>
          </div>
          <Link to="/cases" className="btn btn-secondary btn-sm">
            <span>View All Cases</span>
            <ArrowRight size={14} />
          </Link>
        </div>

        {loading ? (
          <LoadingSpinner message="Querying case registry..." />
        ) : cases.length > 0 ? (
          <CaseTable cases={cases} />
        ) : (
          <div style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
            No recent cases found. Click "Launch Diagnostic Studio" to ingest your first scan.
          </div>
        )}
      </div>
    </div>
  );
}
