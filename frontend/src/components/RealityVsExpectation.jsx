const DOMAIN_DIMENSIONS = {
  education: [
    { key: 'prep_months', label: 'PREP TIME' },
    { key: 'hours_per_day', label: 'STUDY HRS/DAY' },
    { key: 'attempt_number', label: 'ATTEMPTS NEEDED' },
    { key: 'success_rate', label: 'SUCCESS RATE' },
  ],

  startup: [
    { key: 'months_to_pmf', label: 'MONTHS TO PMF' },
    { key: 'failure_rate', label: 'STARTUP FAIL RATE' },
    { key: 'funding_months', label: 'AVG TO RAISE' },
    { key: 'runway_needed', label: 'RUNWAY NEEDED' },
  ],

  career: [
    { key: 'prep_months', label: 'PREP TIME' },
    { key: 'applications', label: 'AVG APPLICATIONS' },
    { key: 'yoe_needed', label: 'YRS EXP NEEDED' },
    { key: 'salary_growth', label: 'SALARY GROWTH' },
  ],

  finance: [
    { key: 'realistic_cagr', label: 'REALISTIC CAGR' },
    { key: 'years_needed', label: 'YEARS TO GOAL' },
    { key: 'fo_fail_rate', label: 'F&O LOSS RATE' },
    { key: 'sip_required', label: 'SIP REQUIRED' },
  ],

  fitness: [
    { key: 'safe_loss_rate', label: 'SAFE LOSS RATE' },
    { key: 'weeks_needed', label: 'WEEKS TO GOAL' },
    { key: 'training_days', label: 'TRAINING DAYS' },
    { key: 'visible_change', label: 'VISIBLE CHANGE' },
  ],
};

const STATIC_BENCHMARKS = {
  education: {
    'PREP TIME': '24 months',
    'STUDY HRS/DAY': '8–10 hrs',
    'ATTEMPTS NEEDED': '2.4 avg',
    'SUCCESS RATE': '0.1–0.3%',
  },

  startup: {
    'MONTHS TO PMF': '18 months',
    'STARTUP FAIL RATE': '90%',
    'AVG TO RAISE': '6 months',
    'RUNWAY NEEDED': '18 months',
  },

  career: {
    'PREP TIME': '4–6 months',
    'AVG APPLICATIONS': '100–150',
    'YRS EXP NEEDED': '3+ years',
    'SALARY GROWTH': '5–7 years',
  },

  finance: {
    'REALISTIC CAGR': '12–15%',
    'YEARS TO GOAL': '8–15 years',
    'F&O LOSS RATE': '85%',
    'SIP REQUIRED': 'Calculated',
  },

  fitness: {
    'SAFE LOSS RATE': '0.5 kg/wk',
    'WEEKS TO GOAL': '16–24 wks',
    'TRAINING DAYS': '4–5/wk',
    'VISIBLE CHANGE': '8–12 wks',
  },
};

const USER_LABELS = {
  education: {
    'PREP TIME': 'Your timeline',
    'STUDY HRS/DAY': 'Your study hrs',
    'ATTEMPTS NEEDED': 'First attempt',
    'SUCCESS RATE': 'Your expectation',
  },

  startup: {
    'MONTHS TO PMF': 'Your timeline',
    'STARTUP FAIL RATE': 'Your optimism',
    'AVG TO RAISE': 'Your expectation',
    'RUNWAY NEEDED': 'Your plan',
  },

  career: {
    'PREP TIME': 'Your timeline',
    'AVG APPLICATIONS': 'Your target',
    'YRS EXP NEEDED': 'Your experience',
    'SALARY GROWTH': 'Your expectation',
  },

  finance: {
    'REALISTIC CAGR': 'Expected returns',
    'YEARS TO GOAL': 'Your timeline',
    'F&O LOSS RATE': 'Your confidence',
    'SIP REQUIRED': 'Your SIP',
  },

  fitness: {
    'SAFE LOSS RATE': 'Your target rate',
    'WEEKS TO GOAL': 'Your timeline',
    'TRAINING DAYS': 'Your plan',
    'VISIBLE CHANGE': 'Your expectation',
  },
};

const getStatus = (score) => {
  if (score < 35) {
    return {
      label: 'HIGH REALITY GAP',
      icon: '!',
      className: 'rve-critical',
      description: 'Your plan is significantly different from real-world benchmarks.',
    };
  }

  if (score < 65) {
    return {
      label: 'REALITY GAP DETECTED',
      icon: '!',
      className: 'rve-warning',
      description: 'Your goal has meaningful gaps that should be adjusted.',
    };
  }

  return {
    label: 'WELL CALIBRATED',
    icon: '✓',
    className: 'rve-success',
    description: 'Your expectation is broadly aligned with available benchmarks.',
  };
};

export default function RealityVsExpectation({
  domain,
  rawFeatures,
  score,
}) {
  if (!domain) return null;

  const dims = DOMAIN_DIMENSIONS[domain] || DOMAIN_DIMENSIONS.education;
  const benchmarks = STATIC_BENCHMARKS[domain] || {};
  const labels = USER_LABELS[domain] || {};
  const status = getStatus(score);

  /*
   * Keep the existing backend/raw feature behaviour.
   * We first try the expected raw feature key and then fall back
   * to the human-readable user label.
   */
  const getUserValue = (label) => {
    const labelText = labels[label];

    if (!labelText) return '—';

    const possibleKey = labelText
      .toLowerCase()
      .replace(/ /g, '_');

    return (
      rawFeatures?.[possibleKey] ??
      labelText
    );
  };

  return (
    <section className="rve-panel">

      {/* HEADER */}
      <div className="rve-header">
        <div>
          <div className="rve-kicker">
            REALITY CHECK
          </div>

          <h3 className="rve-title">
            Reality vs expectation
          </h3>

          <p className="rve-subtitle">
            See where your plan differs from real-world benchmarks.
          </p>
        </div>

        <div className={`rve-status ${status.className}`}>
          <span className="rve-status-dot">
            {status.icon}
          </span>

          {status.label}
        </div>
      </div>

      {/* COLUMN HEADERS */}
      <div className="rve-comparison">

        <div className="rve-column">

          <div className="rve-column-header expectation">
            <span className="rve-column-icon">⚡</span>

            <div>
              <span className="rve-column-title">
                YOUR PLAN
              </span>

              <span className="rve-column-description">
                What you expect
              </span>
            </div>
          </div>

          {dims.map(({ label }) => (
            <div
              key={`user-${label}`}
              className="rve-metric"
            >
              <div className="rve-metric-top">
                <span className="rve-metric-label">
                  {label}
                </span>
              </div>

              <div className="rve-metric-value expectation-value">
                {getUserValue(label)}
              </div>

              <div className="rve-metric-line">
                <span />
              </div>
            </div>
          ))}

        </div>

        {/* CENTER DIVIDER */}
        <div className="rve-divider">
          <span>VS</span>
        </div>

        <div className="rve-column">

          <div className="rve-column-header benchmark">
            <span className="rve-column-icon">◈</span>

            <div>
              <span className="rve-column-title">
                REALITY DATA
              </span>

              <span className="rve-column-description">
                What benchmarks show
              </span>
            </div>
          </div>

          {dims.map(({ label }) => (
            <div
              key={`data-${label}`}
              className="rve-metric"
            >
              <div className="rve-metric-top">
                <span className="rve-metric-label">
                  {label}
                </span>
              </div>

              <div className="rve-metric-value benchmark-value">
                {benchmarks[label] ?? '—'}
              </div>

              <div className="rve-metric-line benchmark-line">
                <span />
              </div>
            </div>
          ))}

        </div>

      </div>

      {/* INSIGHT */}
      <div className={`rve-insight ${status.className}`}>

        <div className="rve-insight-icon">
          {status.icon}
        </div>

        <div className="rve-insight-content">

          <div className="rve-insight-title">
            {status.label}
          </div>

          <div className="rve-insight-description">
            {status.description}
          </div>

        </div>

        <div className="rve-score">
          <span>{score}</span>
          <small>/100</small>
        </div>

      </div>

    </section>
  );
}