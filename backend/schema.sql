-- ─── AI Reality vs Expectation Engine — PostgreSQL Schema ───────────────────

-- Domain statistics: the ground truth data
CREATE TABLE IF NOT EXISTS domain_stats (
    id              SERIAL PRIMARY KEY,
    domain          VARCHAR(50)  NOT NULL,          -- education | startup | career | finance | fitness
    stat_key        VARCHAR(100) NOT NULL,          -- machine-readable key e.g. "upsc_pass_rate"
    stat_label      VARCHAR(255) NOT NULL,          -- human-readable label
    stat_value      FLOAT        NOT NULL,          -- numerical value
    stat_unit       VARCHAR(50),                    -- e.g. "percent", "months", "lpa", "kg_per_month"
    source          VARCHAR(255),                   -- original source
    source_url      TEXT,
    notes           TEXT,
    date_accessed   DATE         DEFAULT CURRENT_DATE,
    created_at      TIMESTAMP    DEFAULT NOW()
);

-- User analysis sessions
CREATE TABLE IF NOT EXISTS user_sessions (
    id              SERIAL PRIMARY KEY,
    session_id      UUID         DEFAULT gen_random_uuid(),
    goal_text       TEXT         NOT NULL,
    detected_domain VARCHAR(50),
    confidence      FLOAT,
    reality_score   INT,
    severity        VARCHAR(20),                    -- Critical | Caution | On Track
    gaps            JSONB,                          -- gap breakdown dict
    shap_values     JSONB,                          -- top 3 SHAP factors
    mode            VARCHAR(10)  DEFAULT 'brutal',  -- brutal | kind
    feedback_text   TEXT,
    action_plan     JSONB,
    created_at      TIMESTAMP    DEFAULT NOW()
);

-- Indexes for quick lookups
CREATE INDEX IF NOT EXISTS idx_domain_stats_domain ON domain_stats(domain);
CREATE INDEX IF NOT EXISTS idx_user_sessions_session_id ON user_sessions(session_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_domain ON user_sessions(detected_domain);
