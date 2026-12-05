import { createContext, useContext, useState, useCallback } from 'react';
import authService from '../services/authService';

// Shared authentication state for components that need the current user or session status.
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  // Restore session state from browser storage when the application starts.
  const [user, setUser] = useState(() => authService.getUser());
  const [isAuthenticated, setIsAuthenticated] = useState(
    () => authService.isAuthenticated()
  );

  const login = useCallback(async (email, password) => {
    // Authenticate through the service, then update shared React state after success.
    const data = await authService.login(email, password);
    setUser(data.user || null);
    setIsAuthenticated(true);
    return data;
  }, []);

  const logout = useCallback(() => {
    // Remove persisted credentials and reset all consumers of authentication state.
    authService.logout();
    setUser(null);
    setIsAuthenticated(false);
  }, []);

  return (
    <AuthContext.Provider value={{ user, isAuthenticated, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider');
  return ctx;
}

export default AuthContext;
