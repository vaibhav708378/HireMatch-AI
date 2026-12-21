import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  api,
  clearStoredSession,
  getStoredToken,
  getStoredUser,
  setStoredSession,
} from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser());
  const [token, setToken] = useState(() => getStoredToken());
  const [loading, setLoading] = useState(Boolean(getStoredToken()));

  const logoutLocal = useCallback(() => {
    clearStoredSession();
    setToken('');
    setUser(null);
  }, []);

  useEffect(() => {
    let active = true;
    async function hydrate() {
      if (!getStoredToken()) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.get('/auth/me');
        if (active && res?.user) {
          setUser(res.user);
          setStoredSession(getStoredToken(), res.user);
        }
      } catch {
        if (active) logoutLocal();
      } finally {
        if (active) setLoading(false);
      }
    }
    hydrate();
    return () => {
      active = false;
    };
  }, [logoutLocal]);

  useEffect(() => {
    const onUnauthorized = () => logoutLocal();
    window.addEventListener('hirematch:unauthorized', onUnauthorized);
    return () => window.removeEventListener('hirematch:unauthorized', onUnauthorized);
  }, [logoutLocal]);

  const login = async (email, password) => {
    const res = await api.post('/auth/login', { email, password });
    setStoredSession(res.access_token, res.user);
    setToken(res.access_token);
    setUser(res.user);
    return res;
  };

  const register = async (fullName, email, password, role = 'candidate') => {
    const res = await api.post('/auth/register', {
      full_name: fullName,
      email,
      password,
      role,
    });
    setStoredSession(res.access_token, res.user);
    setToken(res.access_token);
    setUser(res.user);
    return res;
  };

  const logout = async () => {
    try {
      if (token) await api.post('/auth/logout');
    } catch {
      // Clear local session regardless of network errors
    } finally {
      logoutLocal();
    }
  };

  const refreshUser = async () => {
    const res = await api.get('/auth/me');
    if (res?.user) {
      setUser(res.user);
      setStoredSession(getStoredToken(), res.user);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
