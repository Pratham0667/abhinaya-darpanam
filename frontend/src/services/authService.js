import api from './api';

const TOKEN_KEY = 'ad_token';
const REFRESH_TOKEN_KEY = 'ad_refresh_token';
const USER_KEY = 'ad_user';

function persistSession(data) {
  if (data.access_token) localStorage.setItem(TOKEN_KEY, data.access_token);
  if (data.refresh_token) localStorage.setItem(REFRESH_TOKEN_KEY, data.refresh_token);
  if (data.user) localStorage.setItem(USER_KEY, JSON.stringify(data.user));
}

export const authService = {
  async register(fullName, email, password) {
    const data = await api.post('/api/auth/register', {
      full_name: fullName,
      email,
      password,
    });
    persistSession(data);
    return data;
  },

  async login(email, password) {
    const data = await api.post('/api/auth/login', { email, password });
    persistSession(data);
    return data;
  },

  getUser() {
    try {
      const user = localStorage.getItem(USER_KEY);
      return user ? JSON.parse(user) : null;
    } catch {
      return null;
    }
  },

  getToken() {
    return localStorage.getItem(TOKEN_KEY);
  },

  updateCachedUser(profile) {
    const current = this.getUser() || {};
    const updated = {
      ...current,
      email: profile.email || current.email,
      user_metadata: {
        ...(current.user_metadata || {}),
        full_name: profile.full_name,
        avatar_url: profile.avatar_url,
      },
    };
    localStorage.setItem(USER_KEY, JSON.stringify(updated));
    return updated;
  },

  isAuthenticated() {
    return Boolean(localStorage.getItem(TOKEN_KEY));
  },

  logout() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },
};

export default authService;
