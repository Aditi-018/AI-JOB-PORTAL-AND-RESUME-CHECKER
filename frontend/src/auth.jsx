import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, setToken } from "./api.js";

const STORAGE_KEY = "kaamyab_token";
const AuthContext = createContext(null);

// localStorage can throw (private mode, blocked storage); the app should still work.
const storage = {
  get: () => {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch {
      return null;
    }
  },
  set: (value) => {
    try {
      if (value) localStorage.setItem(STORAGE_KEY, value);
      else localStorage.removeItem(STORAGE_KEY);
    } catch {
      /* stay logged in for this tab only */
    }
  },
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const saved = storage.get();
    if (!saved) {
      setLoading(false);
      return;
    }
    setToken(saved);
    api
      .me()
      .then(setUser)
      .catch(() => {
        setToken(null);
        storage.set(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const accept = useCallback((result) => {
    setToken(result.access_token);
    storage.set(result.access_token);
    setUser(result.user);
    return result.user;
  }, []);

  const value = useMemo(
    () => ({
      user,
      loading,
      login: (email, password) => api.login({ email, password }).then(accept),
      register: (details) => api.register(details).then(accept),
      logout: () => {
        setToken(null);
        storage.set(null);
        setUser(null);
      },
    }),
    [user, loading, accept],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
