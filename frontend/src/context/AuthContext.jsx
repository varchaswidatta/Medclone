import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authService } from '../services/authService';
import { getAuthToken, registerUnauthorizedHandler } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchProfile = useCallback(async () => {
    const token = getAuthToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      setLoading(true);
      const profile = await authService.getProfile();
      setUser(profile);
      setError(null);
    } catch (err) {
      setUser(null);
      authService.logout();
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProfile();
    registerUnauthorizedHandler(() => {
      setUser(null);
    });
  }, [fetchProfile]);

  const login = async (username, password) => {
    setError(null);
    try {
      const data = await authService.login(username, password);
      // Construct baseline user from login token response
      const initialUser = {
        id: data.user_id,
        username: data.username,
        role: data.role,
      };
      setUser(initialUser);
      // Hydrate full profile in background
      try {
        const fullProfile = await authService.getProfile();
        setUser(fullProfile);
      } catch {
        // Keep initialUser if me endpoint fails
      }
      return data;
    } catch (err) {
      setError(err.message || 'Authentication failed');
      throw err;
    }
  };

  const logout = () => {
    authService.logout();
    setUser(null);
  };

  const value = {
    user,
    role: user?.role || null,
    isDoctor: user?.role === 'DOCTOR' || user?.role === 'ADMIN',
    isAdmin: user?.role === 'ADMIN',
    isAuthenticated: !!user,
    loading,
    error,
    login,
    logout,
    refreshProfile: fetchProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
