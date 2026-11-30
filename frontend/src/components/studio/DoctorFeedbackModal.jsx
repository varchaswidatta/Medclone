import React, { useState } from 'react';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { Star, CheckCircle2, MessageSquare, ThumbsUp, ThumbsDown } from 'lucide-react';
import { feedbackService } from '../../services/feedbackService';

export function DoctorFeedbackModal({
  isOpen,
  onClose,
  predictionId,
  caseId,
  onFeedbackSubmitted,
}) {
  const [agreesWithAi, setAgreesWithAi] = useState(true);
  const [accuracyRating, setAccuracyRating] = useState(5);
  const [localizationRating, setLocalizationRating] = useState(4);
  const [routingUtilityRating, setRoutingUtilityRating] = useState(5);
  const [comments, setComments] = useState('');
  const [correctedDiagnosis, setCorrectedDiagnosis] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [isSuccess, setIsSuccess] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!predictionId) return;

    setIsSubmitting(true);
    setError(null);

    try {
      const payload = {
        agrees_with_ai: agreesWithAi,
        diagnostic_accuracy_rating: accuracyRating,
        localization_rating: localizationRating,
        routing_utility_rating: routingUtilityRating,
        clinical_comments: comments || null,
        corrected_diagnosis: !agreesWithAi && correctedDiagnosis ? correctedDiagnosis : null,
      };

      const result = await feedbackService.submitFeedback(predictionId, payload);
      setIsSuccess(true);
      if (onFeedbackSubmitted) onFeedbackSubmitted(result);
      setTimeout(() => {
        setIsSuccess(false);
        onClose();
      }, 1200);
    } catch (err) {
      setError(err.message || 'Failed to submit clinician feedback');
    } finally {
      setIsSubmitting(false);
    }
  };

  const renderStars = (currentVal, setter) => {
    return (
      <div style={{ display: 'flex', gap: '4px' }}>
        {[1, 2, 3, 4, 5].map((star) => (
          <button
            key={star}
            type="button"
            onClick={() => setter(star)}
            style={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              color: star <= currentVal ? '#f59e0b' : 'var(--text-muted)',
              padding: '2px',
            }}
          >
            <Star size={18} fill={star <= currentVal ? '#f59e0b' : 'none'} />
          </button>
        ))}
      </div>
    );
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Clinician Diagnostic Review & Feedback"
      maxWidth="580px"
    >
      {isSuccess ? (
        <div style={{ textAlign: 'center', padding: '32px 16px' }}>
          <CheckCircle2 size={48} style={{ color: 'var(--color-emerald)', margin: '0 auto 12px' }} />
          <h4 style={{ fontSize: '1.125rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
            Feedback Recorded
          </h4>
          <p style={{ fontSize: '0.8125rem', color: 'var(--text-muted)' }}>
            Your clinical review has been immutably logged to the study record.
          </p>
        </div>
      ) : (
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {error && (
            <div style={{ padding: '8px 12px', backgroundColor: 'rgba(244, 63, 94, 0.1)', color: 'var(--color-rose)', borderRadius: 'var(--radius-md)', fontSize: '0.8125rem' }}>
              {error}
            </div>
          )}

          {/* Agreement Toggle */}
          <div>
            <label className="input-label" style={{ marginBottom: '8px', display: 'block' }}>
              Do you agree with the AI model classification?
            </label>
            <div style={{ display: 'flex', gap: '12px' }}>
              <button
                type="button"
                className={`btn ${agreesWithAi ? 'btn-emerald' : 'btn-secondary'}`}
                style={{ flex: 1 }}
                onClick={() => setAgreesWithAi(true)}
              >
                <ThumbsUp size={16} />
                <span>Agree (Concordant)</span>
              </button>
              <button
                type="button"
                className={`btn ${!agreesWithAi ? 'btn-danger' : 'btn-secondary'}`}
                style={{ flex: 1 }}
                onClick={() => setAgreesWithAi(false)}
              >
                <ThumbsDown size={16} />
                <span>Disagree (Discordant)</span>
              </button>
            </div>
          </div>

          {/* Rating Matrix */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
            <div>
              <label className="input-label">Diagnostic Accuracy</label>
              <div style={{ marginTop: '4px' }}>{renderStars(accuracyRating, setAccuracyRating)}</div>
            </div>

            <div>
              <label className="input-label">Grad-CAM Localization</label>
              <div style={{ marginTop: '4px' }}>{renderStars(localizationRating, setLocalizationRating)}</div>
            </div>
          </div>

          <div>
            <label className="input-label">Adaptive Routing Utility</label>
            <div style={{ marginTop: '4px' }}>{renderStars(routingUtilityRating, setRoutingUtilityRating)}</div>
          </div>

          {!agreesWithAi && (
            <div className="input-group" style={{ marginBottom: 0 }}>
              <label className="input-label">Corrected Clinician Diagnosis</label>
              <input
                type="text"
                className="input-field"
                value={correctedDiagnosis}
                onChange={(e) => setCorrectedDiagnosis(e.target.value)}
                placeholder="e.g. Normal, Atelectasis, Bronchitis"
              />
            </div>
          )}

          {/* Clinical Notes */}
          <div className="input-group" style={{ marginBottom: 0 }}>
            <label className="input-label">Review Notes & Qualitative Observations</label>
            <textarea
              className="textarea-field"
              rows={3}
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              placeholder="Enter optional clinical findings or attribution comments..."
            />
          </div>

          {/* Submit Action */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '8px' }}>
            <Button variant="secondary" onClick={onClose} disabled={isSubmitting}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" loading={isSubmitting}>
              Submit Clinician Review
            </Button>
          </div>
        </form>
      )}
    </Modal>
  );
}
