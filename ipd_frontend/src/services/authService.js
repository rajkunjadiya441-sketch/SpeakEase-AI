import { apiClient } from './apiClient';

export const authService = {
  async login(email, password) {
    const data = await apiClient.post(
      '/auth/login',
      { email, password },
      { skipAuth: true }
    );
    apiClient.setSession(data.access_token, data.user);
    return data;
  },

  async register({ name, email, password, role = 'therapist', preferences = {} }) {
    const data = await apiClient.post(
      '/auth/register',
      { name, email, password, role, preferences },
      { skipAuth: true }
    );
    apiClient.setSession(data.access_token, data.user);
    return data;
  },

  async startDemoSession(role = 'therapist', patientId = null) {
    const data = await apiClient.post(
      '/auth/demo-session',
      { role, patient_id: patientId },
      { skipAuth: true }
    );
    apiClient.setSession(data.access_token, data.user);
    return data;
  },

  async getMe() {
    const user = await apiClient.get('/auth/me');
    apiClient.setSession(apiClient.getToken(), user);
    return user;
  },

  async updatePreferences({ name, preferences }) {
    const user = await apiClient.patch('/auth/me/preferences', {
      name,
      preferences,
    });
    apiClient.setSession(apiClient.getToken(), user);
    return user;
  },

  logout() {
    apiClient.clearSession();
  },
};
