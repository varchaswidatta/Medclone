import { apiRequest } from './api';

export const studioService = {
  async uploadImageDirect(file, benchmark = 'pneumoniamnist', patientId = 'ANON-CASE') {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('benchmark_name', benchmark);
    formData.append('patient_id', patientId);
    return await apiRequest('/api/v1/uploads', {
      method: 'POST',
      body: formData,
      isFormData: true,
    });
  },

  async predict(uploadId, benchmark = 'pneumoniamnist') {
    return await apiRequest(`/api/v1/uploads/${uploadId}/predict`, {
      method: 'POST',
      body: { benchmark_name: benchmark },
    });
  },

  async getPrediction(predictionId) {
    return await apiRequest(`/api/v1/predictions/${predictionId}`);
  },

  async getTelemetry(predictionId) {
    return await apiRequest(`/api/v1/predictions/${predictionId}/telemetry`);
  },

  async generateExplanation(predictionId, options = {}) {
    return await apiRequest(`/api/v1/predictions/${predictionId}/explain`, {
      method: 'POST',
      body: {
        target_class: options.targetClass,
        colormap: options.colormap || 'turbo',
        overlay_alpha: options.overlayAlpha !== undefined ? options.overlayAlpha : 0.5,
      },
    });
  },

  async getExplanation(explanationId) {
    return await apiRequest(`/api/v1/explanations/${explanationId}`);
  },

  getArtifactStreamUrl(explanationId, artifactType) {
    return `/api/v1/explanations/${explanationId}/artifacts/${artifactType}`;
  },

  async listModels() {
    return await apiRequest('/api/v1/models');
  },

  async getBenchmarkStats() {
    return await apiRequest('/api/benchmark-stats');
  },
};
