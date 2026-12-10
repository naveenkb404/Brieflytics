import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { apiFetch } from '../lib/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isDemoSession, setIsDemoSession] = useState(false);

  const restoreSession = useCallback(async () => {
    setIsLoading(true);
    try {
      const profile = await apiFetch('/api/v1/auth/me');
      setUser(profile);
    } catch (err) {
      if (err.status === 401) {
        try {
          const refreshed = await apiFetch('/api/v1/auth/refresh', {
            method: 'POST',
            body: {},
          });
          setUser(refreshed?.user || null);
        } catch {
          setUser(null);
          setIsDemoSession(false);
        }
      } else {
        setUser(null);
        setIsDemoSession(false);
      }
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    restoreSession();
  }, [restoreSession]);

  const register = async (name, email, password) => {
    const res = await apiFetch('/api/v1/auth/register', {
      method: 'POST',
      body: { name, email, password },
    });
    setUser(res.user);
    setIsDemoSession(false);
    return res.user;
  };

  const login = async (email, password) => {
    const res = await apiFetch('/api/v1/auth/login', {
      method: 'POST',
      body: { email, password },
    });
    setUser(res.user);
    setIsDemoSession(false);
    return res.user;
  };

  const demoLogin = async () => {
    const res = await apiFetch('/api/v1/auth/demo-login', {
      method: 'POST',
    });
    setUser(res.user);
    setIsDemoSession(true);
    return res.user;
  };

  const logout = async () => {
    try {
      await apiFetch('/api/v1/auth/logout', { method: 'POST' });
    } catch {
      // Clear local React session state even if network request fails
    } finally {
      setUser(null);
      setIsDemoSession(false);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isLoading,
        isDemoSession,
        login,
        register,
        demoLogin,
        logout,
        restoreSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
