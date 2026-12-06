import api from './api';

// Browser-storage keys used to keep the authenticated session between page reloads.
const TOKEN_KEY = 'ad_token';
const USER_KEY = 'ad_user';

export const authService = {
  async register(name, email, password) {
    // Send account fields to the backend and persist only credentials returned successfully.
    const data = await api.post('/api/auth/register', { name, email, password });

    if (data.token) {
      localStorage.setItem(TOKEN_KEY, data.token);
    }
    if (data.user) {
      localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    }

    return data;
  },

  getUser() {
    // Malformed or unavailable browser storage should return no user, not crash the app.
    try {
      const user = localStorage.getItem(USER_KEY);
      return user ? JSON.parse(user) : null;
    } catch {
      return null;
    }
  },

  logout() {
    // Remove both the bearer token and cached user details to end the local session.
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },
};

export default authService;
