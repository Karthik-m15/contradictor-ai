import { useState, useEffect } from 'react';
import { getHistory } from '../api.js';

const DOMAIN_ICONS = { education:'🎓', startup:'🚀', career:'💼', finance:'📈', fitness:'💪' };

function timeAgo(isoString) {
  if (!isoString) return '';
  const diff = (Date.now() - new Date(isoString).getTime()) / 1000;
  if (diff < 60)    return 'just now';
  if (diff < 3600)  return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

const scoreColor = (s) =>
  s < 35 ? 'var(--red)' : s < 65 ? 'var(--amber)' : 'var(--green)';
const sevClass = (s) =>
  s < 35 ? 'critical' : s < 65 ? 'caution' : 'ontrack';

export default function HistoryPanel({ currentSessionId, isLoggedIn }) {
  const [open,    setOpen]    = useState(false);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');

  if (!isLoggedIn) return null;

  useEffect(() => {
    if (!open) return;
    setLoading(true);
    setError('');
    getHistory(10)
      .then(setHistory)
      .catch(() => setError('Could not load history'))
      .finally(() => setLoading(false));
  }, [open, currentSessionId]);

  return (
    <div className="history-panel">
      <div
        className="history-toggle"
        onClick={() => setOpen(o => !o)}
        role="button"
        tabIndex={0}
        onKeyDown={e => e.key === 'Enter' && setOpen(o => !o)}
        id="history-toggle"
      >
        <div className="history-toggle-left">
          <div className="history-toggle-icon">📋</div>
          <div className="history-toggle-text">Past Analyses</div>
        </div>
        <div className={`history-toggle-arrow${open ? ' open' : ''}`}>▾</div>
      </div>

      {open && (
        <div className="history-list fade-up">
          {loading && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-muted)', fontSize: '0.8rem', padding: '0.75rem 0' }}>
              <span className="spinner" style={{ borderColor: 'rgba(255,255,255,0.15)', borderTopColor: 'var(--blue)' }} />
              Loading log…
            </div>
          )}

          {error && <div className="error-box">{error}</div>}

          {!loading && !error && history.length === 0 && (
            <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', padding: '0.75rem 0', fontFamily: 'var(--font-display)', letterSpacing: '0.05em' }}>
              NO PAST ANALYSES — run your first goal check above.
            </p>
          )}

          {!loading && history.map((item, idx) => {
            const color   = scoreColor(item.reality_score);
            const isCurrent = item.session_id === currentSessionId;
            return (
              <div
                key={item.session_id || idx}
                className={`history-item${isCurrent ? ' active' : ''}`}
              >
                <div className="history-score" style={{ color }}>
                  {item.reality_score}
                </div>

                <div className="history-info">
                  <div className="history-goal">
                    {item.goal_text}
                    {isCurrent && (
                      <span style={{ marginLeft: '8px', fontSize: '0.62rem', color: 'var(--blue)', fontFamily: 'var(--font-display)', fontWeight: 700, letterSpacing: '0.1em' }}>
                        CURRENT
                      </span>
                    )}
                  </div>
                  <div className="history-meta">
                    <span>{DOMAIN_ICONS[item.domain]} {item.domain?.toUpperCase()}</span>
                    <span className="history-dot" />
                    <span className={`history-sev ${sevClass(item.reality_score)}`}>
                      {item.severity?.toUpperCase()}
                    </span>
                    <span className="history-dot" />
                    <span>{timeAgo(item.created_at)}</span>
                  </div>
                </div>

                <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.68rem', color: 'var(--text-muted)', flexShrink: 0 }}>
                  /100
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
