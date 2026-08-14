import { useState } from 'react';

const DIMENSION_COLORS = {
  timeline: 'var(--amber)',
  effort:   'var(--blue)',
  mindset:  'var(--red)',
};

const DIMENSION_LABELS = {
  timeline: '⏱ Timeline',
  effort:   '⚡ Effort',
  mindset:  '🧠 Mindset',
};

// Legacy factor mapping for backward compatibility with old shap_values format
const LEGACY_FACTOR_INFO = {
  timeline: {
    icon: '⏱', title: 'Timeline Gap',
    what: 'How compressed your timeline is vs what achievers actually take',
    tip: 'Add 50–100% buffer to your initial timeline estimate.',
  },
  effort: {
    icon: '⚡', title: 'Effort Gap',
    what: 'Your daily effort commitment vs what top performers actually invest',
    tip: 'Track daily input hours, not just outcomes.',
  },
  mindset: {
    icon: '🧠', title: 'Mindset Gap',
    what: 'Level of overconfidence or unrealistic assumptions in your goal',
    tip: 'Study 3 people who already achieved this — copy their exact approach.',
  },
};

function getLegacyInfo(factor) {
  const f = factor?.toLowerCase();
  for (const [key, val] of Object.entries(LEGACY_FACTOR_INFO)) {
    if (f?.includes(key)) return val;
  }
  return { icon: '📊', title: factor, what: 'Contributes to your overall Reality Score.', tip: 'Focus on actionable improvements.' };
}

export default function ShapChart({ shapValues }) {
  const [expanded, setExpanded] = useState(null);
  if (!shapValues?.length) return null;

  // Detect whether we have new-format (with label + explanation) or legacy format
  const isNewFormat = shapValues[0]?.label != null;

  // Compute bar scale
  const maxImpact = Math.max(...shapValues.map(s => Math.abs(s.impact || 0)), 0.01);

  return (
    <div className="shap-panel">
      <div className="panel-label">
        {isNewFormat ? 'IMPACT FACTORS — SCORE BREAKDOWN' : 'IMPACT FACTORS — SHAP ANALYSIS'}
      </div>

      {shapValues.map((sv, i) => {
        const impact  = Math.abs(sv.impact || 0);
        const pct     = (impact / maxImpact) * 100;
        const helps   = sv.direction === 'helps';
        const color   = helps
          ? 'var(--green)'
          : (isNewFormat ? 'var(--red)' : 'var(--red)');
        const isOpen  = expanded === i;

        // New format: use label + explanation
        // Legacy format: use LEGACY_FACTOR_INFO lookup
        const displayLabel = sv.label || sv.factor?.toUpperCase() || 'FACTOR';
        const explanation  = sv.explanation || null;
        const legacyInfo   = isNewFormat ? null : getLegacyInfo(sv.factor);

        return (
          <div key={i}>
            <div
              className={`shap-row${isOpen ? ' active' : ''}`}
              onClick={() => setExpanded(isOpen ? null : i)}
              title="Click to expand details"
            >
              <div className="shap-factor" title={displayLabel}>
                {displayLabel}
              </div>
              <div className="shap-bar-track">
                <div
                  className="shap-bar-fill"
                  style={{ width: `${pct}%`, background: color }}
                />
              </div>
              <div className="shap-impact" style={{ color }}>
                {helps ? '+' : '−'}{impact.toFixed(1)}
                {isNewFormat ? ' pts' : ''}
              </div>
              <div className="shap-dir" style={{ color, fontSize: '0.7rem' }}>
                {helps ? '▲' : '▼'}
              </div>
              <div className="shap-chevron" style={{ transform: isOpen ? 'rotate(90deg)' : 'none' }}>▶</div>
            </div>

            {isOpen && (
              <div className="shap-info-panel">
                <div className="shap-info-header">
                  <span style={{ fontSize: '1.1rem' }}>
                    {isNewFormat ? '📉' : (legacyInfo?.icon || '📊')}
                  </span>
                  <div className="shap-info-title">
                    {isNewFormat ? displayLabel : legacyInfo?.title}
                  </div>
                  <button
                    className="shap-info-close"
                    onClick={e => { e.stopPropagation(); setExpanded(null); }}
                  >✕</button>
                </div>

                <div className="shap-info-body">
                  {/* Deduction size */}
                  <div className="shap-score-context" style={{ margin: '0.75rem 1rem 0' }}>
                    <div className="shap-score-context-row">
                      <span className="shap-score-context-label">SCORE IMPACT</span>
                      <span className="shap-score-context-value" style={{ color }}>
                        {helps ? '+' : '−'}{impact.toFixed(1)} pts
                      </span>
                    </div>
                  </div>

                  {/* Explanation */}
                  {explanation && (
                    <div className="shap-info-block">
                      <div className="shap-info-block-label">WHY THIS MATTERS</div>
                      <div className="shap-info-block-text">{explanation}</div>
                    </div>
                  )}

                  {/* Legacy: what + tip */}
                  {!isNewFormat && legacyInfo && (
                    <>
                      <div className="shap-info-block">
                        <div className="shap-info-block-label">WHAT THIS MEASURES</div>
                        <div className="shap-info-block-text">{legacyInfo.what}</div>
                      </div>
                      <div className="shap-info-block shap-info-tip">
                        <div className="shap-info-block-label">ACTION TIP</div>
                        <div className="shap-info-block-text">{legacyInfo.tip}</div>
                      </div>
                    </>
                  )}
                </div>
              </div>
            )}
          </div>
        );
      })}

      {isNewFormat && (
        <div style={{
          fontSize: '0.7rem',
          color: 'var(--text-muted)',
          padding: '0.75rem 1rem 0.5rem',
          borderTop: '1px solid var(--border)',
          marginTop: '0.5rem',
        }}>
          ↑ Each factor shows how many points it deducted from your score. Click any row to see why.
        </div>
      )}
    </div>
  );
}
