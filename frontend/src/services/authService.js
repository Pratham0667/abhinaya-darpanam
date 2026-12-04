import api from './api';

/**
 * Authentication Service
 * Handles login, register, logout and token management.
 *
 * NOTE: The backend auth endpoints (/auth/login and /auth/register)
 * currently return HTTP 501 (Not Implemented). This service is fully
 * wired and ready – once the backend implements JWT auth, it will
 * work without any frontend changes.
 */

const TOKEN_KEY = 'ad_token';
const USER_KEY = 'ad_user';

export const authService = {
  /**
   * Login with email and password.
   * Expected backend response: { token: string, user: { id, name, email } }
   */
  async login(email, password) {
    const data = await api.post('/auth/login', { email, password });
    if (data.token) {
      localStorage.setItem(TOKEN_KEY, data.token);
    }
    if (data.user) {
      // Store only non-sensitive user info (never the password)
      localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    }
    return data;
  },

  /**
   * Register a new user.
   * Expected backend response: { token: string, user: { id, name, email } }
   */
  async register(name, email, password) {
    const data = await api.post('/auth/register', { name, email, password });
    if (data.token) {
      localStorage.setItem(TOKEN_KEY, data.token);
    }
    if (data.user) {
      localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    }
    return data;
  },

  /**
   * Logout: clears token and user info from storage.
   */
  logout() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },

  /**
   * Returns the stored JWT token, or null.
   */
  getToken() {
    return localStorage.getItem(TOKEN_KEY);
  },

  /**
   * Returns the stored user object, or null.
   */
  getUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  /**
   * Returns true if a token is currently stored.
   */
  isAuthenticated() {
    return Boolean(localStorage.getItem(TOKEN_KEY));
  },
};

export default authService;
