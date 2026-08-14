/**
 * AIMentor.jsx — Phase 6 + 7
 *
 * Phase 6: Multi-turn conversation, context awareness, session memory,
 *          streaming responses, personalized evidence-based guidance
 * Phase 7: Modern chat UI — ChatGPT/Perplexity/Linear inspired,
 *          typing indicator, streaming cursor, domain SVG background,
 *          responsive, accessible, premium dark aesthetic
 */
import '../mentor_chat.css';
import { useState, useRef, useEffect, useCallback, memo } from 'react';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/** Consume an SSE response body; calls onChunk with accumulated text. */
async function consumeSSE(res, onChunk) {
  const reader  = res.body.getReader();
  const decoder = new TextDecoder();
  let accumulated = '';

  outer: while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const raw = decoder.decode(value, { stream: true });
    for (const line of raw.split('\n')) {
      if (!line.startsWith('data:')) continue;
      const payload = line.slice(5).trim();
      if (payload === '[DONE]') break outer;
      try {
        const obj = JSON.parse(payload);
        if (obj.chunk) {
          accumulated += obj.chunk;
          onChunk(accumulated);
        }
      } catch (_) {}
    }
  }
  return accumulated;
}

/** Build analysis_context payload for freeform endpoints. */
function buildAnalysisContext(analysisContext) {
  if (!analysisContext) return {};
  return {
    session_id:      analysisContext.sessionId || '',
    goal_text:       analysisContext.goalText || '',
    domain:          analysisContext.domain || '',
    score:           analysisContext.score ?? null,
    severity:        analysisContext.severity || '',
    gaps:            analysisContext.gaps || {},
    score_breakdown: analysisContext.score_breakdown || [],
    recommendations: analysisContext.recommendations || [],
  };
}

/* ─────────────────────────────────────────────────────────────────────────────
   TTS Helper
───────────────────────────────────────────────────────────────────────────── */
const TTS = {
  _utt: null,
  _timer: null,

  speak(text, onEnd) {
    if (!window.speechSynthesis) {
      onEnd?.();
      return;
    }

    this.stop();

    const clean = text
      .replace(/\*\*(.*?)\*\*/g, '$1')
      .replace(/[_~`#>•]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();

    if (!clean) {
      onEnd?.();
      return;
    }

    const utterance = new SpeechSynthesisUtterance(clean);

    const voices = window.speechSynthesis.getVoices();

    const preferredVoice =
      voices.find(v => /Microsoft.*(Jenny|Aria|Guy|Ryan)/i.test(v.name)) ||
      voices.find(v => /Google.*English/i.test(v.name)) ||
      voices.find(v => /^en(-|_)/i.test(v.lang));

    if (preferredVoice) {
      utterance.voice = preferredVoice;
    }

    utterance.lang = 'en-IN';
    utterance.rate = 0.95;
    utterance.pitch = 1;
    utterance.volume = 1;

    utterance.onend = () => {
      this._utt = null;
      onEnd?.();
    };

    utterance.onerror = () => {
      this._utt = null;
      onEnd?.();
    };

    this._utt = utterance;

    this._timer = setTimeout(() => {
      window.speechSynthesis.speak(utterance);
    }, 30);
  },

  stop() {
    clearTimeout(this._timer);
    this._timer = null;

    try {
      window.speechSynthesis?.cancel();
    } catch (_) {}

    this._utt = null;
  },
};

/* ─────────────────────────────────────────────────────────────────────────────
   Lightweight Markdown renderer
───────────────────────────────────────────────────────────────────────────── */
function MdText({ text = '', streaming = false }) {
  const lines = text.split('\n');
  return (
    <>
      {lines.map((line, i) => {
        const parts = line.split(/\*\*(.*?)\*\*/g);
        const rendered = parts.map((p, j) =>
          j % 2 === 1 ? <strong key={j}>{p}</strong> : p
        );
        return (
          <span key={i}>
            {rendered}
            {i < lines.length - 1 && <br />}
          </span>
        );
      })}
      {streaming && <span className="mc-cursor" aria-hidden="true" />}
    </>
  );
}

/* ─────────────────────────────────────────────────────────────────────────────
   Icons
───────────────────────────────────────────────────────────────────────────── */
function BrainIcon({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 1.98-3A2.5 2.5 0 0 1 9.5 2Z"/>
      <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-1.98-3A2.5 2.5 0 0 0 14.5 2Z"/>
    </svg>
  );
}

function SendIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <line x1="22" y1="2" x2="11" y2="13" />
      <polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  );
}

function ExpandIcon({ expanded }) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      {expanded
        ? <><path d="M8 3v3a2 2 0 0 1-2 2H3"/><path d="M21 8h-3a2 2 0 0 1-2-2V3"/><path d="M3 16h3a2 2 0 0 1 2 2v3"/><path d="M16 21v-3a2 2 0 0 1 2-2h3"/></>
        : <><path d="M15 3h6v6"/><path d="M9 21H3v-6"/><path d="M21 3l-7 7"/><path d="M3 21l7-7"/></>
      }
    </svg>
  );
}

function VolumeIcon({ on }) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
      {on
        ? <><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></>
        : <><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></>
      }
    </svg>
  );
}

/* ─────────────────────────────────────────────────────────────────────────────
   Domain SVG background (low opacity, minimal, premium)
───────────────────────────────────────────────────────────────────────────── */
function DomainBg({ domain }) {
  const d = (domain || '').toLowerCase();
  const showAll = !d;

  const eduTransform   = showAll ? 'translate(24, 48)'   : 'translate(130, 60)';
  const careerTransform = showAll ? 'translate(248, 42)'  : 'translate(120, 55)';
  const financeTransform = showAll ? 'translate(20, 200)' : 'translate(50, 50)';
  const fitnessTransform = showAll ? 'translate(230, 190)' : 'translate(80, 60)';
  const startupTransform = showAll ? 'translate(120, 320)' : 'translate(130, 30)';
  const iconOpacity = showAll ? '0.028' : '0.05';

  return (
    <svg
      className="mc-bg-svg"
      viewBox="0 0 360 560"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <defs>
        <radialGradient id="mc-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="currentColor" stopOpacity="0.04" />
          <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
        </radialGradient>
      </defs>

      <ellipse cx="180" cy="280" rx="200" ry="200" fill="url(#mc-glow)" />

      {(d === 'education' || showAll) && (
        <g transform={eduTransform} opacity={iconOpacity} fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
          <polygon points="50,4 96,24 50,44 4,24" fill="currentColor" opacity="0.5" />
          <path d="M18 34 Q18 60 50 62 Q82 60 82 34" strokeWidth="2" />
          <line x1="82" y1="24" x2="82" y2="50" />
          <circle cx="82" cy="52" r="3" fill="currentColor" stroke="none" />
        </g>
      )}

      {(d === 'career' || showAll) && (
        <g transform={careerTransform} opacity={iconOpacity} fill="none" stroke="currentColor" strokeWidth="2">
          <rect x="2" y="18" width="116" height="76" rx="8" />
          <path d="M40 18 V10 Q40 2 60 2 Q80 2 80 10 V18" />
          <line x1="2" y1="56" x2="118" y2="56" />
          <line x1="60" y1="44" x2="60" y2="68" strokeWidth="1.5" />
        </g>
      )}

      {(d === 'finance' || showAll) && (
        <g transform={financeTransform} opacity={iconOpacity} fill="none" stroke="currentColor" strokeWidth="2">
          <polyline points="0,80 40,55 80,65 120,30 160,42 200,10 240,22 260,8" strokeLinecap="round" strokeLinejoin="round" />
          <line x1="0" y1="90" x2="270" y2="90" strokeWidth="1.5" />
          <line x1="0" y1="1" x2="0" y2="90" strokeWidth="1.5" />
        </g>
      )}

      {(d === 'fitness' || showAll) && (
        <g transform={fitnessTransform} opacity={iconOpacity} fill="currentColor">
          <rect x="0" y="20" width="18" height="48" rx="5" />
          <rect x="18" y="30" width="20" height="28" rx="4" />
          <rect x="38" y="10" width="124" height="68" rx="6" />
          <rect x="162" y="30" width="20" height="28" rx="4" />
          <rect x="182" y="20" width="18" height="48" rx="5" />
        </g>
      )}

      {(d === 'startup' || showAll) && (
        <g transform={startupTransform} opacity={iconOpacity} fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M50,110 Q50,50 75,8 Q100,50 100,110" strokeLinejoin="round" />
          <circle cx="75" cy="62" r="12" />
          <path d="M50,95 Q24,110 28,130 Q50,118 50,100" />
          <path d="M100,95 Q126,110 122,130 Q100,118 100,100" />
          <line x1="75" y1="110" x2="75" y2="135" strokeDasharray="5 4" strokeOpacity="0.5" />
        </g>
      )}

      <circle cx="180" cy="280" r="130" fill="none" stroke="currentColor" strokeWidth="1" opacity="0.025" />
      <circle cx="180" cy="280" r="90" fill="none" stroke="currentColor" strokeWidth="0.8" opacity="0.018" />
      <circle cx="180" cy="280" r="50" fill="none" stroke="currentColor" strokeWidth="0.6" opacity="0.012" />

      {[0,1,2,3,4].flatMap(row =>
        [0,1,2,3].map(col => (
          <circle
            key={`${row}-${col}`}
            cx={260 + col * 18}
            cy={420 + row * 18}
            r="1.2"
            fill="currentColor"
            opacity="0.06"
          />
        ))
      )}
    </svg>
  );
}

/* ─────────────────────────────────────────────────────────────────────────────
   Score badge
───────────────────────────────────────────────────────────────────────────── */
function ScoreBadge({ score, severity }) {
  const color = score < 35 ? '#ef4444' : score < 65 ? '#f59e0b' : '#22c55e';
  return (
    <span className="mc-score-badge" style={{ '--c': color }}>
      <span className="mc-score-dot" />
      {score}/100 · {score < 35 ? 'Critical' : score < 65 ? 'Caution' : 'On Track'}
    </span>
  );
}

/* ─────────────────────────────────────────────────────────────────────────────
   Typing dots
───────────────────────────────────────────────────────────────────────────── */
const TypingDots = memo(() => (
  <div className="mc-row mc-row-ai">
    <div className="mc-avatar"><BrainIcon /></div>
    <div className="mc-bubble mc-bubble-ai mc-typing">
      <span /><span /><span />
    </div>
  </div>
));

/* ─────────────────────────────────────────────────────────────────────────────
   Message bubble
───────────────────────────────────────────────────────────────────────────── */
const Msg = memo(({ msg, streaming = false, speakBtn = null }) => {
  const isUser = msg.role === 'user';
  return (
    <div className={`mc-row ${isUser ? 'mc-row-user' : 'mc-row-ai'}`}>
      {!isUser && <div className="mc-avatar"><BrainIcon /></div>}
      <div className="mc-msg-col">
        <div className={`mc-bubble ${isUser ? 'mc-bubble-user' : 'mc-bubble-ai'}`}>
          <MdText text={msg.content} streaming={streaming} />
        </div>
        {!isUser && speakBtn}
      </div>
      {isUser && <div className="mc-user-avatar" />}
    </div>
  );
});

/* ─────────────────────────────────────────────────────────────────────────────
   Quick prompt chips
───────────────────────────────────────────────────────────────────────────── */
function QuickChips({ hasAnalysis, onSend }) {
  const chips = hasAnalysis
    ? [
        'Why is my score this low?',
        'How can I improve my score?',
        "What's a realistic timeline?",
        'What should I do first?',
      ]
    : [
        'How does this platform work?',
        'Is UPSC in 1 year realistic?',
        'What are startup success rates in India?',
        'How long does it take to lose 10 kg safely?',
      ];
  return (
    <div className="mc-chips">
      {chips.map(c => (
        <button key={c} className="mc-chip" onClick={() => onSend(c)}>
          {c}
        </button>
      ))}
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────────────────────
   Main AIMentor component
───────────────────────────────────────────────────────────────────────────── */
export default function AIMentor({ analysisContext, userName }) {
  const [open,        setOpen]        = useState(false);
  const [expanded,    setExpanded]    = useState(false);
  const [messages,    setMessages]    = useState([]);       // { role, content }
  const [streamText,  setStreamText]  = useState('');
  const [streaming,   setStreaming]   = useState(false);
  const [loading,     setLoading]     = useState(false);
  const [input,       setInput]       = useState('');
  const [inited,      setInited]      = useState(false);   // greeting loaded
  const [voiceOn,     setVoiceOn]     = useState(false);
  const [speakIdx,    setSpeakIdx]    = useState(null);
  const [pulse,       setPulse]       = useState(true);

  const endRef    = useRef(null);
  const inputRef  = useRef(null);
  const abortRef  = useRef(null);  // AbortController for streaming

  const hasAnalysis = !!analysisContext?.domain;
  const sessionId   = analysisContext?.sessionId;
  const domain      = analysisContext?.domain || '';

  /* ── Scroll to bottom ─────────────────────────────────────────────────── */
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamText, loading]);

  /* ── Focus input when opened ──────────────────────────────────────────── */
  useEffect(() => {
    if (open) setTimeout(() => inputRef.current?.focus(), 100);
  }, [open]);

  /* ── Stop pulse after 10s ─────────────────────────────────────────────── */
  useEffect(() => {
    const t = setTimeout(() => setPulse(false), 10000);
    return () => clearTimeout(t);
  }, []);

  /* ── Stop TTS when panel closes ───────────────────────────────────────── */
  useEffect(() => {
    if (!open) { TTS.stop(); setSpeakIdx(null); }
  }, [open]);

  /* ── Reset state when session changes ────────────────────────────────── */
  useEffect(() => {
    setInited(false);
    setMessages([]);
    setStreamText('');
    setStreaming(false);
  }, [sessionId]);

  /* ── TTS helpers ──────────────────────────────────────────────────────── */
  const startSpeak = useCallback((text, idx) => {
    setSpeakIdx(idx);
    TTS.speak(text, () => setSpeakIdx(null));
  }, []);
  const stopSpeak = () => { TTS.stop(); setSpeakIdx(null); };
  const toggleSpeak = (text, idx) => {
    if (speakIdx === idx) stopSpeak();
    else startSpeak(text, idx);
  };

  /* ── Open panel + load greeting / history ──────────────────────────────── */
  const handleOpen = useCallback(async () => {
    setOpen(true);
    if (inited) return;
    setInited(true);
    setLoading(true);

    if (hasAnalysis && sessionId) {
      // 1. Try to restore conversation history from DB
      try {
        const r = await fetch(`${API}/chat/history/${sessionId}`);
        if (r.ok) {
          const data = await r.json();
          if (data.chat_history?.length > 0) {
            setMessages(data.chat_history.map(m => ({
              role: m.role === 'assistant' ? 'model' : m.role,
              content: m.content,
            })));
            setLoading(false);
            return;
          }
        }
      } catch (_) {}

      // 2. Fetch personalized greeting using analysis context
      try {
        const r = await fetch(`${API}/chat/open`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            session_id:      sessionId,
            goal_text:       analysisContext.goalText || '',
            domain:          analysisContext.domain,
            score:           analysisContext.score || 0,
            severity:        analysisContext.severity || '',
            gaps:            analysisContext.gaps || {},
            feedback_text:   '',
            raw_features:    {},
            score_breakdown: analysisContext.score_breakdown || [],
            recommendations: analysisContext.recommendations || [],
          }),
        });
        const data = await r.json();
        const greeting = data.opening_message || data.greeting || '';
        if (greeting) {
          const msg = { role: 'model', content: greeting };
          setMessages([msg]);
          if (voiceOn) startSpeak(greeting, 0);
        }
      } catch (_) {
        const score = analysisContext.score;
        const sev   = analysisContext.severity;
        const fb = `Hey! I've reviewed your goal and your Reality Score is **${score}/100** — ${sev}. What would you like to understand first?`;
        setMessages([{ role: 'model', content: fb }]);
      }
   } else {
  // 3. Generic greeting before analysis
  const instant = userName
    ? `Hey, ${userName}!  I'm Contradictor AI. Share your goal and I'll help you test it against reality.`
    : `Hey!  I'm Contradictor AI. Tell me what you're working towards, and let's test it against reality.`;

  setMessages([{ role: 'model', content: instant }]);

  if (voiceOn) {
    startSpeak(instant, 0);
  }
}
    setLoading(false);
  }, [inited, hasAnalysis, sessionId, analysisContext, userName, voiceOn, startSpeak]);

  /* ── Send a message ───────────────────────────────────────────────────── */
  const handleSend = useCallback(async (override) => {
    const text = (override ?? input).trim();
    if (!text || loading || streaming) return;

    setInput('');
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
    }
    TTS.stop(); setSpeakIdx(null);

    const history = [...messages];
    setMessages(prev => [...prev, { role: 'user', content: text }]);
    setLoading(true);

    try {
      setLoading(false);
      setStreaming(true);
      setStreamText('');

      abortRef.current = new AbortController();

      const endpoint = hasAnalysis ? `${API}/chat/stream` : `${API}/chat/freeform/stream`;
      const body = hasAnalysis
        ? {
            session_id:           sessionId || 'freeform',
            user_message:         text,
            conversation_history: history.map(m => ({ role: m.role, content: m.content })),
            goal_text:            analysisContext.goalText || '',
            domain:               analysisContext.domain,
            score:                analysisContext.score || 0,
            severity:             analysisContext.severity || '',
            gaps:                 analysisContext.gaps || {},
            feedback_text:        '',
            raw_features:         {},
            score_breakdown:      analysisContext.score_breakdown || [],
            recommendations:      analysisContext.recommendations || [],
          }
        : {
            user_message:         text,
            conversation_history: history.map(m => ({ role: m.role, content: m.content })),
            analysis_context:     buildAnalysisContext(analysisContext),
          };

      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: abortRef.current.signal,
        body: JSON.stringify(body),
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      const reply = await consumeSSE(res, accumulated => setStreamText(accumulated));
      const finalReply = reply || 'Sorry, I encountered an error.';

      setMessages(prev => [...prev, { role: 'model', content: finalReply }]);
      setStreamText('');
      setStreaming(false);
      if (voiceOn) startSpeak(finalReply, history.length + 1);

    } catch (err) {
      if (err.name === 'AbortError') return;
      const errMsg = "Sorry, I couldn't connect. Please check the server and try again.";
      setMessages(prev => [...prev, { role: 'model', content: errMsg }]);
      setStreamText('');
      setStreaming(false);
      setLoading(false);
    }
  }, [input, loading, streaming, messages, hasAnalysis, sessionId, analysisContext, voiceOn, startSpeak]);

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  };

  const handleInput = (e) => {
    setInput(e.target.value);
    const el = e.target;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 130) + 'px';
  };

  const showChips  = messages.length <= 1 && !loading && !streaming;
  const isBusy     = loading || streaming;

  /* ── Render ───────────────────────────────────────────────────────────── */
  return (
    <>
      {/* ── FAB ─────────────────────────────────────────────────────────── */}
      {!open && (
        <button
        type="button"
          className={`mc-fab${pulse ? ' mc-fab-pulse' : ''}`}
          onClick={handleOpen}
          id="aim-fab"
          aria-label="Open AI Mentor"
          title="Chat with AI Reality Mentor"
        >
          <span className="mc-fab-icon"><BrainIcon size={18} /></span>
          <span className="mc-fab-label">Ask AI</span>
          {hasAnalysis && (
            <span
              className="mc-fab-badge"
              style={{
                background: analysisContext.score < 35
                  ? '#ef4444'
                  : analysisContext.score < 65
                    ? '#f59e0b'
                    : '#22c55e',
              }}
            >
              {analysisContext.score}
            </span>
          )}
        </button>
      )}

      {/* ── Chat panel ──────────────────────────────────────────────────── */}
      {open && (
        <div
          className={`mc-panel${expanded ? ' mc-panel-wide' : ''}`}
          id="aim-panel"
          role="dialog"
          aria-label="AI Reality Mentor"
        >

          {/* Header */}
          <div className="mc-header">
            <div className="mc-header-left">
              <div className="mc-header-icon"><BrainIcon size={16} /></div>
              <div>
                <div className="mc-header-title">Contradictor Ai</div>
                <div className="mc-header-sub">
                  {hasAnalysis
                    ? <ScoreBadge score={analysisContext.score} severity={analysisContext.severity} />
                    : <span>Your reality conversation mentor</span>
                  }
                </div>
              </div>
            </div>
            <div className="mc-header-actions">
              <button
                className={`mc-icon-btn${voiceOn ? ' mc-icon-btn-active' : ''}`}
                onClick={() => { setVoiceOn(v => !v); if (voiceOn) stopSpeak(); }}
                title={voiceOn ? 'Mute voice' : 'Enable voice'}
                id="aim-voice"
              >
                <VolumeIcon on={voiceOn} />
              </button>
              <button
                className="mc-icon-btn"
                onClick={() => setExpanded(e => !e)}
                title={expanded ? 'Compact' : 'Expand'}
                id="aim-expand"
              >
                <ExpandIcon expanded={expanded} />
              </button>
              <button
                className="mc-icon-btn mc-icon-btn-close"
                onClick={() => { setOpen(false); TTS.stop(); abortRef.current?.abort(); }}
                title="Close"
                id="aim-close"
              >
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none"
                  stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>
          </div>

          {/* Context strip (only when analysis exists) */}
          {hasAnalysis && (
            <div className="mc-context-bar">
              <span className="mc-context-tag">{domain.toUpperCase()}</span>
              <span className="mc-context-goal" title={analysisContext.goalText}>
                {(analysisContext.goalText || '').slice(0, 72)}
                {(analysisContext.goalText || '').length > 72 ? '…' : ''}
              </span>
            </div>
          )}

          {/* Messages */}
          <div className="mc-messages" id="aim-messages">
            <DomainBg domain={domain} />

            {messages.map((m, i) => (
              <Msg
                key={i}
                msg={m}
                speakBtn={
                  voiceOn && m.role === 'model' ? (
                    <button
                      className={`mc-speak-btn${speakIdx === i ? ' active' : ''}`}
                      onClick={() => toggleSpeak(m.content, i)}
                    >
                      {speakIdx === i ? (
                        <span className="mc-wave">
                          <span /><span /><span /><span />
                        </span>
                      ) : (
                        <svg width="10" height="10" viewBox="0 0 24 24" fill="currentColor">
                          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                          <path d="M15.54 8.46a5 5 0 0 1 0 7.07" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" />
                        </svg>
                      )}
                      <span>{speakIdx === i ? 'Stop' : 'Read'}</span>
                    </button>
                  ) : null
                }
              />
            ))}

            {/* Streaming reply */}
            {streaming && (
              streamText
                ? <Msg msg={{ role: 'model', content: streamText }} streaming={true} />
                : <TypingDots />
            )}

            {/* Typing indicator (initial load only) */}
            {loading && !streaming && <TypingDots />}

            <div ref={endRef} style={{ height: 4 }} />
          </div>

          {/* Quick chips (shown only on first message) */}
          {showChips && (
            <QuickChips hasAnalysis={hasAnalysis} onSend={q => handleSend(q)} />
          )}

          {/* Input */}
          <div className="mc-input-row">
            <textarea
              ref={inputRef}
              className="mc-input"
              id="aim-input"
              value={input}
              onChange={handleInput}
              onKeyDown={handleKey}
              rows={1}
              disabled={isBusy}
              placeholder={
                hasAnalysis
                  ? 'Ask about your score, gaps, or next steps…'
                  : 'Ask anything about your goal…'
              }
            />
            <button
              className="mc-send-btn"
              id="aim-send"
              onClick={() => handleSend()}
              disabled={!input.trim() || isBusy}
              title="Send (Enter)"
            >
              {isBusy
                ? <span className="mc-spinner" />
                : <SendIcon />
              }
            </button>
          </div>

          {/* Footer */}
          <div className="mc-footer">
            Grounded in real data · Shift+Enter for new line
          </div>

        </div>
      )}
    </>
  );
}
