import { createContext, useContext, useState, useCallback } from 'react';

const AuthContext = createContext(null);

const STORAGE_KEY = 'aivse_user';

function loadUser() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

// Simulated user store (in-memory + localStorage, no real backend auth)
// In production this would call a real /auth/login and /auth/register endpoint
const USER_DB_KEY = 'aivse_user_db';

function getUserDB() {
  try {
    return JSON.parse(localStorage.getItem(USER_DB_KEY) || '{}');
  } catch {
    return {};
  }
}

function saveUserDB(db) {
  localStorage.setItem(USER_DB_KEY, JSON.stringify(db));
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(loadUser);
  // isGuest = true when user clicked "Continue as Guest" (session-only, no persistence)
  const [isGuest, setIsGuest] = useState(false);

  const login = useCallback((email, password) => {
    const db = getUserDB();
    const stored = db[email.toLowerCase()];
    if (!stored) {
      throw new Error('No account found with this email. Please register first.');
    }
    if (stored.password !== password) {
      throw new Error('Incorrect password. Please try again.');
    }
    const userData = { email: stored.email, name: stored.name, joinedAt: stored.joinedAt };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(userData));
    setIsGuest(false);
    setUser(userData);
    return userData;
  }, []);

  const register = useCallback((name, email, password) => {
    const db = getUserDB();
    if (db[email.toLowerCase()]) {
      throw new Error('An account with this email already exists. Please log in.');
    }
    const userData = {
      name: name.trim(),
      email: email.toLowerCase().trim(),
      password,
      joinedAt: new Date().toISOString(),
    };
    db[email.toLowerCase()] = userData;
    saveUserDB(db);
    const session = { email: userData.email, name: userData.name, joinedAt: userData.joinedAt };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    setIsGuest(false);
    setUser(session);
    return session;
  }, []);

  // Guest: access the app without an account — nothing is persisted
  const continueAsGuest = useCallback(() => {
    setIsGuest(true);
    setUser(null);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY);
    setIsGuest(false);
    setUser(null);
  }, []);

  const isLoggedIn = !!user && !isGuest;
  // canEnter = logged-in user OR guest — either way they see the app
  const canEnter = isLoggedIn || isGuest;

  return (
    <AuthContext.Provider value={{ user, login, register, logout, continueAsGuest, isLoggedIn, isGuest, canEnter }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
