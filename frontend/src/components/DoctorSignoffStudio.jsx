import React, { useState } from 'react';
import { UserCheck, CheckCircle2, FileSignature, Edit3, ShieldAlert, History, MessageSquare, Send } from 'lucide-react';

export default function DoctorSignoffStudio({
  analysisData,
  onSaveVersion,
  onOpenAuditTrail,
  onOpenFeedback,
  onOpenEmail,
  isSaving
}) {
  if (!analysisData) return null;

  const { diagnosis, identifiers, metadata } = analysisData;
  const predictionId = identifiers?.prediction_id || 1;
  const currentVersion = identifiers?.report_version || "1.0";
  const currentStatus = identifiers?.report_status || "draft";

  const [doctorName, setDoctorName] = useState("Dr. Elena Vance, MD");
  const [doctorLicense, setDoctorLicense] = useState("RAD-88492-MED");
  const [revisedDiagnosis, setRevisedDiagnosis] = useState(diagnosis?.diagnosis_name || "");
  const [revisedSeverity, setRevisedSeverity] = useState(diagnosis?.severity_grade || "Moderate");
  const [doctorNotes, setDoctorNotes] = useState(
    "Correlated with clinical symptoms and radiological presentation. Findings consistent with focal consolidation."
  );

  const isApproved = currentStatus === "approved";

  return (
    <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem', border: '1px solid rgba(16, 185, 129, 0.3)' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
          <FileSignature size={22} color="var(--emerald-primary)" />
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <h3 style={{ fontSize: '1.15rem', fontWeight: 700 }}>Clinician Review & Versioning Studio</h3>
              <span className={`badge ${isApproved ? 'badge-emerald' : 'badge-amber'}`}>
                {isApproved ? 'v2.0 APPROVED & SIGNED' : `v${currentVersion} ${currentStatus.toUpperCase()}`}
              </span>
            </div>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Doctor-in-the-loop diagnostic review, diagnosis amendments, and authentication
            </p>
          </div>
        </div>

        {/* Quick Toolbar */}
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button
            onClick={onOpenAuditTrail}
            className="btn btn-secondary btn-sm"
            style={{ fontSize: '0.75rem' }}
          >
            <History size={14} />
            Audit Trail
          </button>
          <button
            onClick={onOpenFeedback}
            className="btn btn-secondary btn-sm"
            style={{ fontSize: '0.75rem' }}
          >
            <MessageSquare size={14} />
            Feedback
          </button>
          <button
            onClick={onOpenEmail}
            className="btn btn-primary btn-sm"
            style={{ fontSize: '0.75rem' }}
          >
            <Send size={14} />
            Email Report
          </button>
        </div>
      </div>

      {/* Editor Form */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
        {/* Left Column: Doctor Identification & Revised Diagnosis */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '0.5rem' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
                REVIEWING CLINICIAN NAME
              </label>
              <input
                type="text"
                value={doctorName}
                onChange={(e) => setDoctorName(e.target.value)}
                style={{
                  width: '100%',
                  padding: '0.45rem 0.75rem',
                  borderRadius: 'var(--radius-sm)',
                  background: 'rgba(14, 20, 36, 0.8)',
                  border: '1px solid var(--border-subtle)',
                  color: 'var(--text-primary)',
                  fontSize: '0.85rem'
                }}
              />
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
                MEDICAL LICENSE ID
              </label>
              <input
                type="text"
                value={doctorLicense}
                onChange={(e) => setDoctorLicense(e.target.value)}
                style={{
                  width: '100%',
                  padding: '0.45rem 0.75rem',
                  borderRadius: 'var(--radius-sm)',
                  background: 'rgba(14, 20, 36, 0.8)',
                  border: '1px solid var(--border-subtle)',
                  color: 'var(--text-primary)',
                  fontSize: '0.85rem'
                }}
              />
            </div>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
              CLINICAL DIAGNOSIS (AI Baseline or Doctor Override)
            </label>
            <input
              type="text"
              value={revisedDiagnosis}
              onChange={(e) => setRevisedDiagnosis(e.target.value)}
              style={{
                width: '100%',
                padding: '0.45rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem',
                fontWeight: 600
              }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
              SEVERITY STRATIFICATION
            </label>
            <select
              value={revisedSeverity}
              onChange={(e) => setRevisedSeverity(e.target.value)}
              style={{
                width: '100%',
                padding: '0.45rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem'
              }}
            >
              <option value="Normal">Normal / Baseline</option>
              <option value="Mild">Mild Severity</option>
              <option value="Moderate">Moderate Severity</option>
              <option value="Severe">Severe / High Risk</option>
              <option value="Critical">Critical Neurosurgical / Acute</option>
            </select>
          </div>
        </div>

        {/* Right Column: Physician Clinical Notes & Treatment Recommendations */}
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <label style={{ display: 'block', fontSize: '0.7rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
            PHYSICIAN CLINICAL REMARKS & TREATMENT ORDERS
          </label>
          <textarea
            value={doctorNotes}
            onChange={(e) => setDoctorNotes(e.target.value)}
            rows={6}
            style={{
              width: '100%',
              flex: 1,
              padding: '0.65rem 0.75rem',
              borderRadius: 'var(--radius-sm)',
              background: 'rgba(14, 20, 36, 0.8)',
              border: '1px solid var(--border-subtle)',
              color: 'var(--text-primary)',
              fontSize: '0.85rem',
              lineHeight: 1.4,
              resize: 'none'
            }}
          />
        </div>
      </div>

      {/* Action Buttons */}
      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', borderTop: '1px solid var(--border-subtle)', paddingTop: '0.85rem' }}>
        <button
          onClick={() => onSaveVersion({
            prediction_id: predictionId,
            doctor_name: doctorName,
            doctor_license: doctorLicense,
            doctor_notes: doctorNotes,
            final_diagnosis: revisedDiagnosis,
            final_severity: revisedSeverity,
            status: "reviewed"
          })}
          disabled={isSaving}
          className="btn btn-secondary"
          style={{ fontSize: '0.85rem' }}
        >
          <Edit3 size={15} />
          Save Doctor Revision (v1.1)
        </button>

        <button
          onClick={() => onSaveVersion({
            prediction_id: predictionId,
            doctor_name: doctorName,
            doctor_license: doctorLicense,
            doctor_notes: doctorNotes,
            final_diagnosis: revisedDiagnosis,
            final_severity: revisedSeverity,
            status: "approved"
          })}
          disabled={isSaving}
          className="btn btn-primary"
          style={{ fontSize: '0.85rem', background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)' }}
        >
          <CheckCircle2 size={15} />
          Approve & Authenticate Signoff (v2.0)
        </button>
      </div>
    </div>
  );
}
