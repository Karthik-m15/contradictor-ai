import { useState, useCallback } from 'react';
import './index.css';
import './styles/premium.css';

import { useAuth } from './context/AuthContext.jsx';
import AuthPage from './components/AuthPage.jsx';
import PremiumBackground from './components/PremiumBackground.jsx';
import DashboardHome from './components/DashboardHome.jsx';
import AIMentor from './components/AIMentor.jsx';
import RealityScoreGauge from './components/RealityScoreGauge.jsx';
import GapTable from './components/GapTable.jsx';
import ShapChart from './components/ShapChart.jsx';
import ModeToggle from './components/ModeToggle.jsx';
import ActionPlan from './components/ActionPlan.jsx';
import HistoryPanel from './components/HistoryPanel.jsx';
import RealityVsExpectation from './components/RealityVsExpectation.jsx';
import DecisionStressTest from './components/DecisionStressTest.jsx';
import { analyzeGoal, scoreGoal, getFeedback, getActionPlan, getStressTest } from './api.js';

const STEPS = [
  'Classifying domain…',
  'Computing Reality Score…',
  'Generating feedback…',
  'Building action plan…',
];

function SparkLogo() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3l1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3z" />
    </svg>
  );
}

function Recommendations({ items }) {
  if (!items?.length) return null;
  return (
    <div className="results-card recommendations-panel">
      <div className="panel-label">Recommended Actions</div>
      <ol className="recommendations-list">
        {items.map((r, i) => (
          <li key={i} className="recommendations-item">
            <span className="recommendations-num">{i + 1}</span>
            <span>{r}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

export default function App() {
  const { user, logout, isLoggedIn, isGuest, canEnter } = useAuth();

  const [isLoading, setIsLoading] = useState(false);
  const [stepMsg, setStepMsg] = useState('');
  const [error, setError] = useState('');
  const [mode, setMode] = useState('brutal');
  const [modeLoading, setModeLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  const [session, setSession] = useState(null);
  const [scoreData, setScoreData] = useState(null);
  const [rawFeatures, setRawFeatures] = useState(null);
  const [scoreBreakdown, setScoreBreakdown] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [feedback, setFeedback] = useState('');
  const [milestones, setMilestones] = useState([]);
  const [stressTest, setStressTest] = useState(null);

  const handleAnalyze = useCallback(async (goalText) => {
    setIsLoading(true);
    setError('');
    setSession(null);
    setScoreData(null);
    setRawFeatures(null);
    setScoreBreakdown([]);
    setRecommendations([]);
    setFeedback('');
    setMilestones([]);
    setStressTest(null);
    setMode('brutal');

    try {
      setStepMsg(STEPS[0]);
      const analysis = await analyzeGoal(goalText);
      setSession({ ...analysis, goal_text: goalText });

      setStepMsg(STEPS[1]);
      const scored = await scoreGoal(analysis.session_id, goalText, analysis.domain);
      setScoreData(scored);
      setRawFeatures(scored.raw_features || null);
      setScoreBreakdown(scored.score_breakdown || []);
      setRecommendations(scored.recommendations || []);

      setStepMsg('Stress-testing assumptions...');
      const stress = await getStressTest({ ...analysis, goal_text: goalText }, scored);
      setStressTest(stress);

      setStepMsg(STEPS[2]);
      const fb = await getFeedback(
        analysis.session_id, goalText, analysis.domain,
        scored.reality_score, scored.gaps, scored.shap_values, 'brutal'
      );
      setFeedback(fb.feedback_text);

      setStepMsg(STEPS[3]);
      const plan = await getActionPlan(analysis.session_id, analysis.domain, scored.gaps, scored.reality_score);
      setMilestones(plan.milestones);
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || err.message || 'Something went wrong. Make sure the backend is running.');
    } finally {
      setIsLoading(false);
      setStepMsg('');
    }
  }, []);

  const handleModeChange = useCallback(async (newMode) => {
    if (!session || !scoreData || newMode === mode) return;
    setMode(newMode);
    setModeLoading(true);
    setCopied(false);
    try {
      const fb = await getFeedback(
        session.session_id, session.goal_text, session.domain,
        scoreData.reality_score, scoreData.gaps, scoreData.shap_values, newMode
      );
      setFeedback(fb.feedback_text);
    } catch (err) {
      console.error(err);
    } finally {
      setModeLoading(false);
    }
  }, [session, scoreData, mode]);

  const handleCopy = useCallback(() => {
    if (!feedback) return;
    navigator.clipboard.writeText(feedback).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }, [feedback]);

  const hasResults = scoreData !== null;

  if (!canEnter) {
    return (
      <>
        <PremiumBackground />
        <AuthPage />
      </>
    );
  }

  return (
    <>
      <PremiumBackground />

      <div className="app-shell">
        {/* Top bar */}
        <header className="top-bar">
          <div className="top-bar-brand">
            <div className="top-bar-logo"><SparkLogo /></div>
            <div className="top-bar-name">CONTRADICTOR</div>
          </div>
          <div className="top-bar-actions">
            {isLoggedIn ? (
              <>
                <div className="user-pill">
                  <div className="user-pill-avatar">{user.name.charAt(0).toUpperCase()}</div>
                  <span className="user-pill-name">{user.name}</span>
                </div>
                <button className="btn-ghost" onClick={logout} type="button">Log out</button>
              </>
            ) : isGuest ? (
              <button className="btn-ghost" onClick={logout} type="button">Log in</button>
            ) : null}
          </div>
        </header>

        {isGuest && (
          <div className="guest-banner-premium">
            <span>Guest mode</span>
            <button className="btn-ghost" onClick={logout} type="button">Log in</button>
          </div>
        )}
        {!hasResults && (
  <DashboardHome
    onAnalyze={handleAnalyze}
    isAnalyzing={isLoading}
    error={error}
  />
)}


        

        {/* Unified chat — primary interface */}
        

        {/* Results */}
        {hasResults && (
          <section className="results-section fade-up" aria-label="Analysis results">
            <div className="results-section-header">
              <div><span className="results-section-kicker">Decision brief</span><h2 className="results-section-title">Your plan, under pressure.</h2></div>
              <span className="results-section-method">System assessment · not a probability forecast</span>
            </div>

            <div
  className="results-float"
  style={{
    width: "100%",
  }}
>
  <div
    className="results-row"
    style={{
      display: "flex",
      alignItems: "flex-start",
      gap: "18px",
      width: "100%",
    }}
  >
    {/* SCORE */}
    <div
      className="results-card"
      style={{
        flex: "0 0 320px",
        height: "fit-content",
        alignSelf: "flex-start",
      }}
    >
      <RealityScoreGauge
        score={scoreData.reality_score}
        severity={scoreData.severity}
      />
    </div>

    {/* GAP TABLE */}
    <div
      className="results-card"
      style={{
        flex: "1 1 auto",
        height: "fit-content",
        minHeight: 0,
        alignSelf: "flex-start",
      }}
    >
      <GapTable gaps={scoreData.gaps} />
    </div>
  </div>
              <div className="results-card">
                <RealityVsExpectation
                  domain={session?.domain}
                  rawFeatures={rawFeatures}
                  score={scoreData.reality_score}
                />
              </div>

              <div className="results-card">
                <ShapChart shapValues={scoreData.shap_values} />
              </div>

              <div className="results-card">
                <DecisionStressTest analysis={stressTest} />
              </div>

              <Recommendations items={recommendations} />

              <div className="results-card feedback-panel">
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', marginBottom: '1.25rem' }}>
                  <ModeToggle mode={mode} onChange={handleModeChange} isLoading={modeLoading} />
                  {feedback && (
                    <button className={`copy-btn${copied ? ' copied' : ''}`} onClick={handleCopy} type="button">
                      {copied ? 'Copied' : 'Copy'}
                    </button>
                  )}
                </div>
                <div className="divider" />
                {modeLoading ? (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', color: 'var(--text-muted)', fontSize: '0.82rem', marginTop: '1rem' }}>
                    <span className="spinner" style={{ borderColor: 'rgba(255,255,255,0.1)', borderTopColor: 'var(--accent)' }} />
                    Switching mode…
                  </div>
                  ) : (
  <div className="feedback-box">
    {feedback.split('\n').map((line, i) => {
      const isSectionHeader =
        /^(🎯|📊|🚨|🛣️|🌟|💛|🗺️|💪|📈|💼|🚀|📚|⚡|🔴|🟡|🟢)/.test(line);

      if (isSectionHeader) {
        return (
          <div key={i} className="feedback-section-header">
            {line}
          </div>
        );
      }

      if (line.startsWith('•')) {
        return (
          <div key={i} className="feedback-bullet">
            {line}
          </div>
        );
      }

      const numberedMatch = line.match(/^(\d+)\s*\.?\s*(.*)$/);

      if (numberedMatch) {
        return (
          <div key={i} className="feedback-numbered">
            <span className="feedback-number">
              {numberedMatch[1].padStart(2, '0')}
            </span>

            <span className="feedback-number-text">
              {numberedMatch[2]}
            </span>
          </div>
        );
      }

      if (line.trim() === '') {
        return <div key={i} className="feedback-spacer" />;
      }

      return <div key={i}>{line}</div>;
    })}
  </div>
)}
                  
                  
              </div>

              <div className="results-card">
                <ActionPlan milestones={milestones} />
              </div>

              {isLoggedIn && (
                <div className="results-card">
                  <HistoryPanel
                    currentSessionId={session?.session_id}
                    isLoggedIn={isLoggedIn}
                  />
                </div>
              )}
            </div>
          </section>
        )}
      </div>
      <AIMentor
  userName={isLoggedIn ? user?.name : ''}
/>
    </>
  );
}
