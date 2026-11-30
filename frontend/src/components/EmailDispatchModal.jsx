import React, { useState } from 'react';
import { X, Send, Mail, CheckCircle2, ShieldCheck } from 'lucide-react';

export default function EmailDispatchModal({ isOpen, onClose, onSendEmail, analysisData, isSending }) {
  if (!isOpen || !analysisData) return null;

  const [recipientEmail, setRecipientEmail] = useState("attending.physician@hospital.org");
  const [doctorName, setDoctorName] = useState("Dr. Elena Vance, MD");
  const [customRemarks, setCustomRemarks] = useState(
    "Attached is the official clinical diagnostic report with multi-branch Grad-CAM localization and degradation telemetry."
  );

  const handleSubmit = (e) => {
    e.preventDefault();
    onSendEmail({
      recipient_email: recipientEmail,
      prediction_result: analysisData,
      doctor_name: doctorName,
      doctor_notes: customRemarks,
      report_status: analysisData.identifiers?.report_status || "approved"
    });
  };

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      zIndex: 110,
      background: 'rgba(3, 7, 18, 0.85)',
      backdropFilter: 'blur(12px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1.5rem'
    }}>
      <div className="glass-panel" style={{
        maxWidth: '600px',
        width: '100%',
        padding: '2rem',
        border: '1px solid rgba(6, 182, 212, 0.3)',
        background: '#0c1222'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <Mail size={22} color="var(--cyan-primary)" />
            <div>
              <h2 style={{ fontSize: '1.2rem', fontWeight: 800 }}>Dispatch Diagnostic PDF via Email</h2>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Direct electronic delivery to patient or referring medical specialist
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

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
              RECIPIENT EMAIL ADDRESS
            </label>
            <input
              type="email"
              value={recipientEmail}
              onChange={(e) => setRecipientEmail(e.target.value)}
              required
              placeholder="e.g. physician@clinic.com"
              style={{
                width: '100%',
                padding: '0.55rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem'
              }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
              SENDER PHYSICIAN NAME
            </label>
            <input
              type="text"
              value={doctorName}
              onChange={(e) => setDoctorName(e.target.value)}
              required
              style={{
                width: '100%',
                padding: '0.55rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem'
              }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
              PHYSICIAN COVER NOTE
            </label>
            <textarea
              value={customRemarks}
              onChange={(e) => setCustomRemarks(e.target.value)}
              rows={3}
              style={{
                width: '100%',
                padding: '0.55rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem',
                resize: 'none'
              }}
            />
          </div>

          <div style={{ background: 'rgba(6, 182, 212, 0.05)', border: '1px solid rgba(6, 182, 212, 0.2)', borderRadius: 'var(--radius-sm)', padding: '0.75rem', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
            <b>Attached File:</b> MedViTV2_Report_{analysisData.metadata?.patient_id || 'Case'}.pdf (High-Res 300DPI with Grad-CAM overlays)
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
            <button type="button" onClick={onClose} className="btn btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={isSending} className="btn btn-primary">
              <Send size={16} />
              {isSending ? 'Sending Email...' : 'Send Official PDF Report'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
