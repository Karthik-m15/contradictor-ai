import { useState } from 'react';
import { useAuth } from '../context/AuthContext.jsx';

export default function AuthPage() {
  const { login, register } = useAuth();

  const [tab, setTab] = useState('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPass] = useState('');
  const [showPass, setShowP] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const reset = (t) => {
    setTab(t);
    setName('');
    setEmail('');
    setPass('');
    setError('');
    setShowP(false);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!email.trim() || !password.trim()) {
      setError('Please fill in all fields.');
      return;
    }

    if (tab === 'register') {
      if (!name.trim()) {
        setError('Name is required.');
        return;
      }

      if (password.length < 6) {
        setError('Password must be at least 6 characters.');
        return;
      }
    }

    setLoading(true);

    try {
      if (tab === 'login') {
        await login(email, password);
      } else {
        await register(name, email, password);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-page">

      {/* BACKGROUND */}
      <div className="auth-noise" />
      <div className="auth-grid" />
      <div className="auth-orb auth-orb-one" />
      <div className="auth-orb auth-orb-two" />

      {/* TOP BRAND */}
      <header className="auth-topbar">
        <div className="auth-logo">
          <span className="auth-logo-mark">◈</span>
          <span>CONTRADICTOR</span>
        </div>

        <div className="auth-system">
          <span className="system-dot" />
          SYSTEM ONLINE
        </div>
      </header>

      <section className="auth-layout">

        {/* LEFT EXPERIENCE */}
        <div className="auth-hero">

          <div className="auth-kicker">
            <span />
            REALITY INTELLIGENCE SYSTEM
          </div>

          <h1>
            DON'T TRUST
            <br />
            <span>THE PLAN.</span>
          </h1>

          <h2>
            TEST IT.
          </h2>

          <p>
            An AI system designed to challenge your assumptions,
            expose weak points and measure the gap between
            expectation and reality.
          </p>

          <div className="auth-stats">

            <div>
              <strong>01</strong>
              <span>EXPECTATION</span>
            </div>

            <div className="stat-line" />

            <div>
              <strong>02</strong>
              <span>CONTRADICTION</span>
            </div>

            <div className="stat-line" />

            <div>
              <strong>03</strong>
              <span>REALITY</span>
            </div>

          </div>

          <div className="auth-terminal">
            <div className="terminal-top">
              <span>LIVE ANALYSIS</span>
              <span>AI_CORE / 01</span>
            </div>

            <div className="terminal-body">
              <span className="terminal-prompt">&gt;</span>
              <span>Scanning assumptions...</span>
              <i />
            </div>

            <div className="terminal-bars">
              <span />
              <span />
              <span />
              <span />
              <span />
              <span />
              <span />
              <span />
            </div>
          </div>

        </div>

        {/* AUTH PANEL */}
<div className="auth-panel">

  <div className="auth-panel-glow" />

  <div className="auth-panel-corners">
    <span />
    <span />
    <span />
    <span />
  </div>

  <div className="auth-panel-inner">

    <div className="auth-terminal-label">
      <span>◈</span>
      ACCESS TERMINAL
      <span>◈</span>
    </div>

    <h3>
      {tab === 'login'
        ? 'ENTER THE SYSTEM'
        : 'CREATE IDENTITY'}
    </h3>

    <div className="auth-terminal-line" />

    <div className="auth-tabs">
      <button
        type="button"
        className={tab === 'login' ? 'active' : ''}
        onClick={() => reset('login')}
      >
        SIGN IN
      </button>

      <button
        type="button"
        className={tab === 'register' ? 'active' : ''}
        onClick={() => reset('register')}
      >
        CREATE
      </button>
    </div>

    <form onSubmit={handleSubmit} className="auth-form">

      {tab === 'register' && (
        <div className="auth-field">
          <label>IDENTITY</label>
          <input
            type="text"
            placeholder="Your name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            autoComplete="name"
            disabled={loading}
          />
        </div>
      )}

      <div className="auth-field">
        <label>EMAIL ADDRESS</label>
        <div className="auth-input-frame">
          <span className="auth-input-icon">✉</span>

          <input
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            disabled={loading}
          />
        </div>
      </div>

      <div className="auth-field">
        <label>ACCESS KEY</label>

        <div className="auth-input-frame">
          <span className="auth-input-icon">⌑</span>

          <input
            type={showPass ? 'text' : 'password'}
            placeholder={
              tab === 'register'
                ? 'Minimum 6 characters'
                : 'Enter password'
            }
            value={password}
            onChange={(e) => setPass(e.target.value)}
            autoComplete={
              tab === 'login'
                ? 'current-password'
                : 'new-password'
            }
            disabled={loading}
          />

          <button
            type="button"
            className="auth-show"
            onClick={() => setShowP(v => !v)}
          >
            {showPass ? 'HIDE' : 'SHOW'}
          </button>
        </div>
      </div>

      {error && (
        <div className="auth-error">
          <span>!</span>
          {error}
        </div>
      )}

      <button
        className="auth-submit"
        type="submit"
        disabled={loading}
      >
        {loading ? (
          <>
            <span className="auth-spinner" />
            PROCESSING
          </>
        ) : (
          <>
            {tab === 'login'
              ? 'ENTER SYSTEM'
              : 'CREATE IDENTITY'}
            <span>→</span>
          </>
        )}
      </button>

    </form>

    <p className="auth-footer">
      {tab === 'login'
        ? "Don't have an account?"
        : 'Already have an account?'}

      <button
        type="button"
        onClick={() =>
          reset(tab === 'login' ? 'register' : 'login')
        }
      >
        {tab === 'login' ? 'Create one' : 'Sign in'}
      </button>
    </p>

  </div>
</div>
</section>

    </main>
  );
}