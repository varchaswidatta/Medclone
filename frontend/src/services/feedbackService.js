import { apiRequest } from './api';

export const feedbackService = {
  async submitFeedback(predictionId, feedbackData) {
    return await apiRequest(`/api/v1/predictions/${predictionId}/feedback`, {
      method: 'POST',
      body: feedbackData,
    });
  },

  async listFeedbackForPrediction(predictionId) {
    return await apiRequest(`/api/v1/predictions/${predictionId}/feedback`);
  },

  async listFeedbackForCase(caseId) {
    return await apiRequest(`/api/v1/cases/${caseId}/feedback`);
  },
};
