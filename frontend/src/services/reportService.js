import { apiRequest } from './api';

export const reportService = {
  async generateReport(reportData) {
    return await apiRequest('/api/v1/reports/generate', {
      method: 'POST',
      body: reportData,
    });
  },

  async getReport(reportId) {
    return await apiRequest(`/api/v1/reports/${reportId}`);
  },

  getReportArtifactUrl(reportId) {
    return `/api/v1/reports/${reportId}/artifact`;
  },

  async listReportsForCase(caseId) {
    return await apiRequest(`/api/v1/reports/case/${caseId}`);
  },
};
