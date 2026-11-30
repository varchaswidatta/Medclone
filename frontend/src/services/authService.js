import { apiRequest, setAuthToken } from './api';

export const authService = {
  async login(username, password) {
    const data = await apiRequest('/api/v1/auth/login', {
      method: 'POST',
      body: { username, password },
    });
    if (data?.access_token) {
      setAuthToken(data.access_token);
    }
    return data;
  },

  async getProfile() {
    return await apiRequest('/api/v1/auth/me');
  },

  async register(userData) {
    return await apiRequest('/api/v1/auth/register', {
      method: 'POST',
      body: userData,
    });
  },

  logout() {
    setAuthToken(null);
  },
};
