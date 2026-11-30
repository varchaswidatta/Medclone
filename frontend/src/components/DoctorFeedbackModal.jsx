import React, { useState } from 'react';
import { X, Star, MessageSquare, CheckCircle, ThumbsUp, ThumbsDown } from 'lucide-react';

export default function DoctorFeedbackModal({ isOpen, onClose, predictionId, onSubmitFeedback, isSubmitting }) {
  if (!isOpen) return null;

  const [doctorName, setDoctorName] = useState("Dr. Elena Vance, MD");
  const [agreesWithAi, setAgreesWithAi] = useState(true);
  const [accuracyRating, setAccuracyRating] = useState(5);
  const [localizationRating, setLocalizationRating] = useState(5);
  const [routingRating, setRoutingRating] = useState(5);
  const [clinicalComments, setClinicalComments] = useState("Grad-CAM localization captured peripheral lung opacity accurately.");
  const [correctedDiagnosis, setCorrectedDiagnosis] = useState("");

  const renderStars = (rating, setRating) => {
    return (
      <div style={{ display: 'flex', gap: '0.35rem' }}>
        {[1, 2, 3, 4, 5].map((star) => (
          <button
            key={star}
            type="button"
            onClick={() => setRating(star)}
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              padding: '2px',
              color: star <= rating ? '#fbbf24' : '#475569',
              transition: 'transform 0.1s ease'
            }}
          >
            <Star size={20} fill={star <= rating ? '#fbbf24' : 'none'} />
          </button>
        ))}
      </div>
    );
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmitFeedback({
      prediction_id: predictionId || 1,
      doctor_name: doctorName,
      agrees_with_ai: agreesWithAi,
      diagnostic_accuracy_rating: accuracyRating,
      localization_rating: localizationRating,
      routing_utility_rating: routingRating,
      clinical_comments: clinicalComments,
      corrected_diagnosis: correctedDiagnosis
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
        maxWidth: '650px',
        width: '100%',
        maxHeight: '90vh',
        overflowY: 'auto',
        padding: '2rem',
        border: '1px solid rgba(6, 182, 212, 0.3)',
        background: '#0c1222'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <MessageSquare size={22} color="var(--cyan-primary)" />
            <div>
              <h2 style={{ fontSize: '1.2rem', fontWeight: 800 }}>Clinician AI Feedback Form</h2>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Help evaluate diagnostic accuracy, Grad-CAM attention, and dynamic routing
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
          {/* Reviewer Name */}
          <div>
            <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
              PHYSICIAN NAME
            </label>
            <input
              type="text"
              value={doctorName}
              onChange={(e) => setDoctorName(e.target.value)}
              required
              style={{
                width: '100%',
                padding: '0.5rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem'
              }}
            />
          </div>

          {/* Agreement Toggle */}
          <div>
            <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
              DO YOU AGREE WITH THE AI DIAGNOSIS?
            </label>
            <div style={{ display: 'flex', gap: '0.75rem' }}>
              <button
                type="button"
                onClick={() => setAgreesWithAi(true)}
                className={`btn btn-sm ${agreesWithAi ? 'btn-primary' : 'btn-secondary'}`}
                style={{ flex: 1 }}
              >
                <ThumbsUp size={14} /> Yes, Concur with AI Finding
              </button>
              <button
                type="button"
                onClick={() => setAgreesWithAi(false)}
                className={`btn btn-sm ${!agreesWithAi ? 'btn-primary' : 'btn-secondary'}`}
                style={{ flex: 1 }}
              >
                <ThumbsDown size={14} /> No, Diagnostic Override Needed
              </button>
            </div>
          </div>

          {/* 3 Rating Rows */}
          <div style={{ background: 'rgba(14, 20, 36, 0.6)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>1. Overall Diagnostic Classification Accuracy</span>
              {renderStars(accuracyRating, setAccuracyRating)}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>2. Grad-CAM Lesion Localization Quality</span>
              {renderStars(localizationRating, setLocalizationRating)}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>3. Adaptive Feature Routing (α/β) Utility</span>
              {renderStars(routingRating, setRoutingRating)}
            </div>
          </div>

          {/* Comments */}
          <div>
            <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
              QUALITATIVE CLINICAL COMMENTS
            </label>
            <textarea
              value={clinicalComments}
              onChange={(e) => setClinicalComments(e.target.value)}
              rows={3}
              style={{
                width: '100%',
                padding: '0.5rem 0.75rem',
                borderRadius: 'var(--radius-sm)',
                background: 'rgba(14, 20, 36, 0.8)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.85rem',
                resize: 'none'
              }}
            />
          </div>

          {/* Actions */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
            <button type="button" onClick={onClose} className="btn btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={isSubmitting} className="btn btn-primary">
              <CheckCircle size={16} />
              {isSubmitting ? 'Submitting...' : 'Submit Feedback'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
