import axios from 'axios';

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

/** Step 1 — Classify the goal text */
export async function analyzeGoal(goalText) {
  const { data } = await api.post('/analyze', { goal_text: goalText });
  return data; // { session_id, domain, confidence, all_scores }
}

/** Step 2 — Compute Reality Score + named deductions */
export async function scoreGoal(sessionId, goalText, domain) {
  const { data } = await api.post('/score', {
    session_id: sessionId,
    goal_text: goalText,
    domain,
  });
  return data;
  // { session_id, reality_score, severity, gaps, shap_values,
  //   raw_features, score_breakdown, recommendations }
}

/** Step 3 — Fetch explanation for a previous session */
export async function explainGoal(sessionId) {
  const { data } = await api.post('/explain', { session_id: sessionId });
  return data; // { session_id, shap_values, raw_features, score_breakdown }
}

/** Step 4 — Generate LLM feedback in brutal or kind mode */
export async function getFeedback(sessionId, goalText, domain, score, gaps, shapValues, mode = 'brutal') {
  const { data } = await api.post('/feedback', {
    session_id:  sessionId,
    goal_text:   goalText,
    domain,
    score,
    gaps,
    shap_values: shapValues,
    mode,
  });
  return data; // { session_id, mode, feedback_text }
}

/** Step 5 — Get action plan milestones */
export async function getActionPlan(sessionId, domain, gaps, score) {
  const { data } = await api.post('/plan', {
    session_id: sessionId,
    domain,
    gaps,
    score,
  });
  return data; // { session_id, domain, milestones }
}

/** Structured, deterministic Devil AI stress test based on the existing score. */
export async function getStressTest(session, scoreData) {
  const { data } = await api.post('/stress-test', {
    session_id: session.session_id,
    goal_text: session.goal_text,
    domain: session.domain,
    confidence: session.confidence,
    score: scoreData.reality_score,
    severity: scoreData.severity,
    gaps: scoreData.gaps,
    score_breakdown: scoreData.score_breakdown || [],
    recommendations: scoreData.recommendations || [],
  });
  return data;
}

/** Fetch recent analysis history */
export async function getHistory(limit = 10) {
  const { data } = await api.get(`/history?limit=${limit}`);
  return data;
}

/**
 * Chat — open: get AI mentor greeting with full analysis context (including score_breakdown).
 */
export async function openChat(
  sessionId, goalText, domain, score, severity, gaps,
  feedbackText, rawFeatures, scoreBreakdown = [], recommendations = []
) {
  const { data } = await api.post('/chat/open', {
    session_id:      sessionId,
    goal_text:       goalText,
    domain,
    score,
    severity,
    gaps,
    feedback_text:   feedbackText,
    raw_features:    rawFeatures   || {},
    score_breakdown: scoreBreakdown,
    recommendations,
  });
  return data; // { session_id, opening_message }
}

/**
 * Chat — send a user message and get AI mentor reply.
 * Includes score_breakdown for named-factor context injection.
 */
export async function sendChatMessage(
  sessionId, userMessage, history, goalText, domain, score, severity,
  gaps, feedbackText, rawFeatures, scoreBreakdown = [], recommendations = []
) {
  const { data } = await api.post('/chat/message', {
    session_id:           sessionId,
    user_message:         userMessage,
    conversation_history: history,
    goal_text:            goalText,
    domain,
    score,
    severity,
    gaps,
    feedback_text:        feedbackText,
    raw_features:         rawFeatures   || {},
    score_breakdown:      scoreBreakdown,
    recommendations,
  });
  return data; // { session_id, reply }
}

/** Chat — free-form general conversation (works before analysis) */
export async function chatFreeform(userMessage, history, analysisContext = {}) {
  const { data } = await api.post('/chat/freeform', {
    user_message:         userMessage,
    conversation_history: history,
    analysis_context:     analysisContext,
  });
  return data; // { reply }
}

/** Chat — retrieve stored conversation history for a session */
export async function getChatHistory(sessionId) {
  const { data } = await api.get(`/chat/history/${sessionId}`);
  return data; // { session_id, chat_history }
}

export default api;
