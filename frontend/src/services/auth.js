import api from './api';

const extractData = (response) => {
  if (response?.data?.ok) {
    return response.data.data;
  }
  throw new Error(response?.data?.error?.message || 'Unexpected response');
};

export const authService = {
  login: async (credentials) => {
    const response = await api.post('/auth/login', credentials);
    const user = extractData(response);
    if (user) {
      localStorage.setItem('userRole', user.role || 'Patient');
      localStorage.setItem('userId', String(user.id));
    }
    return user;
  },

  register: async (userData) => {
    const response = await api.post('/auth/register', userData);
    return extractData(response);
  },

  logout: async () => {
    try {
      await api.post('/auth/logout');
    } finally {
      localStorage.removeItem('authToken');
      localStorage.removeItem('userRole');
      localStorage.removeItem('userId');
    }
  },

  verifyTwoFactor: async (code) => {
    const response = await api.post('/auth/verify-2fa', { code });
    return extractData(response);
  },

  requestPasswordReset: async (email) => {
    return api.post('/auth/reset-password', { email });
  },

  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return extractData(response);
  }
};
