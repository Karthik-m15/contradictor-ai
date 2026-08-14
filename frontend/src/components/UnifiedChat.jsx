/**
 * UnifiedChat — single intelligent chat experience.
 * Merges goal input, analysis trigger, and AI mentor into one interface.
 */
import { useState, useRef, useEffect, useCallback, memo } from 'react';
import ChatArtBackground from './ChatArtBackground.jsx';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const hasSpeech = !!SpeechRecognition;

const QUICK_CHIPS = {
  idle: [
    'I can get a 15 LPA job in 3 months',
    'I can master an entire degree subject in one week',
    'I can build a profitable startup in 30 days',
    'I can become financially independent in one year with no savings',
  ],
  analyzed: [
    'Why is my score this low?',
    'How can I improve my score?',
    "What's a realistic timeline?",
    'What should I do first?',
  ],
};

async function consumeSSE(res, onChunk) {
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let accumulated = '';
  outer: while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    for (const line of decoder.decode(value, { stream: true }).split('\n')) {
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

function buildAnalysisContext(ctx) {
  if (!ctx) return {};
  return {
    session_id: ctx.sessionId || '',
    goal_text: ctx.goalText || '',
    domain: ctx.domain || '',
    score: ctx.score ?? null,
    severity: ctx.severity || '',
    gaps: ctx.gaps || {},
    score_breakdown: ctx.score_breakdown || [],
    recommendations: ctx.recommendations || [],
  };
}

function formatTime(date = new Date()) {
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function MdText({ text = '', streaming = false }) {
  const lines = (text || '').split('\n');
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
      {streaming && <span className="uc-cursor" aria-hidden="true" />}
    </>
  );
}

function SparkIcon({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3l1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3z" />
      <path d="M19 15l.75 2.25L22 18l-2.25.75L19 21l-.75-2.25L16 18l2.25-.75L19 15z" opacity="0.6" />
    </svg>
  );
}

const TypingIndicator = memo(() => (
  <div className="uc-msg uc-msg--ai">
    <div className="uc-avatar"><SparkIcon size={14} /></div>
    <div className="uc-bubble uc-bubble--ai uc-typing">
      <span /><span /><span />
    </div>
  </div>
));

const ChatMessage = memo(({ msg, streaming = false }) => {
  if (msg.type === 'system') {
    return (
      <div className="uc-system">
        <span className="uc-system-dot" />
        {msg.content}
      </div>
    );
  }

  const isUser = msg.role === 'user';
  return (
    <div className={`uc-msg ${isUser ? 'uc-msg--user' : 'uc-msg--ai'}`}>
      {!isUser && (
        <div className="uc-avatar"><SparkIcon size={14} /></div>
      )}
      <div className="uc-msg-body">
        <div className={`uc-bubble ${isUser ? 'uc-bubble--user' : 'uc-bubble--ai'}`}>
          <MdText text={msg.content} streaming={streaming} />
        </div>
        {msg.time && <time className="uc-time">{msg.time}</time>}
      </div>
    </div>
  );
});

export default function UnifiedChat({
  userName = '',
  onAnalyze,
  isAnalyzing = false,
  stepMsg = '',
  analyzeError = '',
  analysisContext = null,
}) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [streamText, setStreamText] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [greetingLoaded, setGreetingLoaded] = useState(false);
  const [recording, setRecording] = useState(false);
  const [interim, setInterim] = useState('');

  const endRef = useRef(null);
  const inputRef = useRef(null);
  const abortRef = useRef(null);
  const recRef = useRef(null);
  const lastSessionRef = useRef(null);

  const hasAnalysis = !!analysisContext?.domain;
  const sessionId = analysisContext?.sessionId;
  const domain = analysisContext?.domain || '';
  const isBusy = isAnalyzing || streaming || chatLoading;

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamText, stepMsg, isAnalyzing]);

  /* Initial greeting */
  useEffect(() => {
    if (greetingLoaded) return;
    setGreetingLoaded(true);

    const instant = userName
      ? `Hey ${userName} — ask anything or analyze a goal.`
      : `Ask anything, or analyze a goal.`;

    setMessages([{ role: 'model', content: instant, time: formatTime(), type: 'chat' }]);

    fetch(`${API}/chat/greet`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_name: userName || '' }),
    })
      .then(r => r.json())
      .then(data => {
        if (data.greeting) {
          setMessages([{ role: 'model', content: data.greeting, time: formatTime(), type: 'chat' }]);
        }
      })
      .catch(() => {});
  }, [greetingLoaded, userName]);

  /* Post-analysis mentor greeting */
  useEffect(() => {
    if (!hasAnalysis || !sessionId || sessionId === lastSessionRef.current) return;
    lastSessionRef.current = sessionId;

    const loadMentorGreeting = async () => {
      try {
        const histRes = await fetch(`${API}/chat/history/${sessionId}`);
        if (histRes.ok) {
          const data = await histRes.json();
          if (data.chat_history?.length > 0) {
            setMessages(prev => [
              ...prev.filter(m => m.type !== 'analysis'),
              ...data.chat_history.map(m => ({
                role: m.role === 'assistant' ? 'model' : m.role,
                content: m.content,
                time: formatTime(),
                type: 'chat',
              })),
            ]);
            return;
          }
        }
      } catch (_) {}

      try {
        const r = await fetch(`${API}/chat/open`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            session_id: sessionId,
            goal_text: analysisContext.goalText || '',
            domain: analysisContext.domain,
            score: analysisContext.score || 0,
            severity: analysisContext.severity || '',
            gaps: analysisContext.gaps || {},
            feedback_text: '',
            raw_features: {},
            score_breakdown: analysisContext.score_breakdown || [],
            recommendations: analysisContext.recommendations || [],
          }),
        });
        const data = await r.json();
        const opening = data.opening_message || '';
        if (opening) {
          setMessages(prev => [
            ...prev,
            {
              role: 'model',
              content: opening,
              time: formatTime(),
              type: 'chat',
            },
          ]);
        }
      } catch (_) {
        setMessages(prev => [
          ...prev,
          {
            role: 'model',
            content: `Your Reality Score is **${analysisContext.score}/100** (${analysisContext.severity}). Ask me anything about your results.`,
            time: formatTime(),
            type: 'chat',
          },
        ]);
      }
    };

    loadMentorGreeting();
  }, [hasAnalysis, sessionId, analysisContext]);

  /* Analysis progress system message */
  useEffect(() => {
    if (!isAnalyzing || !stepMsg) return;
    setMessages(prev => {
      const withoutProgress = prev.filter(m => m.type !== 'progress');
      return [
        ...withoutProgress,
        { type: 'system', content: stepMsg, role: 'system' },
      ];
    });
  }, [isAnalyzing, stepMsg]);

  useEffect(() => {
    if (analyzeError) {
      setMessages(prev => [
        ...prev.filter(m => m.type !== 'progress'),
        { type: 'system', content: analyzeError, role: 'system' },
      ]);
    }
  }, [analyzeError]);

  const sendChat = useCallback(async (text, history) => {
    setStreaming(true);
    setStreamText('');
    abortRef.current = new AbortController();

    const endpoint = hasAnalysis ? `${API}/chat/stream` : `${API}/chat/freeform/stream`;
    const body = hasAnalysis
      ? {
          session_id: sessionId || 'freeform',
          user_message: text,
          conversation_history: history.map(m => ({ role: m.role, content: m.content })),
          goal_text: analysisContext.goalText || '',
          domain: analysisContext.domain,
          score: analysisContext.score || 0,
          severity: analysisContext.severity || '',
          gaps: analysisContext.gaps || {},
          feedback_text: '',
          raw_features: {},
          score_breakdown: analysisContext.score_breakdown || [],
          recommendations: analysisContext.recommendations || [],
        }
      : {
          user_message: text,
          conversation_history: history.map(m => ({ role: m.role, content: m.content })),
          analysis_context: buildAnalysisContext(analysisContext),
        };

    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal: abortRef.current.signal,
      body: JSON.stringify(body),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const reply = await consumeSSE(res, acc => setStreamText(acc));
    return reply || 'Sorry, I encountered an error.';
  }, [hasAnalysis, sessionId, analysisContext]);

  const handleSend = useCallback(async (override, mode = 'chat') => {
    const text = (override ?? input).trim();
    if (!text || isBusy) return;

    setInput('');
    if (inputRef.current) inputRef.current.style.height = 'auto';

    const userMsg = {
      role: 'user',
      content: text,
      time: formatTime(),
      type: mode === 'analyze' ? 'analysis' : 'chat',
    };

    const chatHistory = messages.filter(m => m.type === 'chat' || m.type === 'analysis');
    setMessages(prev => [
      ...prev.filter(m => m.type !== 'progress' && m.type !== 'system'),
      userMsg,
    ]);

    if (mode === 'analyze') {
      onAnalyze?.(text);
      return;
    }

    setChatLoading(true);
    try {
      setChatLoading(false);
      const reply = await sendChat(text, chatHistory);
      setMessages(prev => [
        ...prev,
        { role: 'model', content: reply, time: formatTime(), type: 'chat' },
      ]);
      setStreamText('');
      setStreaming(false);
    } catch (err) {
      if (err.name === 'AbortError') return;
      setMessages(prev => [
        ...prev,
        {
          role: 'model',
          content: "Sorry, I couldn't connect. Please check the server and try again.",
          time: formatTime(),
          type: 'chat',
        },
      ]);
      setStreamText('');
      setStreaming(false);
      setChatLoading(false);
    }
  }, [input, isBusy, messages, onAnalyze, sendChat]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (e.ctrlKey || e.metaKey) handleSend(null, 'analyze');
      else handleSend(null, 'chat');
    }
  };

  const handleInput = (e) => {
    setInput(e.target.value);
    const el = e.target;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 160) + 'px';
  };

  const toggleMic = useCallback(() => {
    if (!hasSpeech) return;
    if (recording) {
      recRef.current?.stop();
      setRecording(false);
      setInterim('');
      return;
    }

    const rec = new SpeechRecognition();
    rec.lang = 'en-IN';
    rec.continuous = false;
    rec.interimResults = true;

    rec.onstart = () => setRecording(true);
    rec.onend = () => { setRecording(false); setInterim(''); };
    rec.onerror = () => { setRecording(false); setInterim(''); };
    rec.onresult = (e) => {
      let fin = '', tmp = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) fin += e.results[i][0].transcript;
        else tmp += e.results[i][0].transcript;
      }
      if (fin) setInput(prev => (prev ? prev + ' ' : '') + fin.trim());
      setInterim(tmp);
    };

    recRef.current = rec;
    rec.start();
  }, [recording]);

  const displayInput = recording && interim ? input + ' ' + interim : input;
  const showChips = messages.filter(m => m.type === 'chat').length <= 1 && !isBusy;
  const chips = hasAnalysis ? QUICK_CHIPS.analyzed : QUICK_CHIPS.idle;

  return (
  <section className="ucx-page">

    {/* BACKGROUND */}
    <div className="ucx-glow ucx-glow-left" />
    <div className="ucx-glow ucx-glow-right" />
    <div className="ucx-grid" />

    {/* TOP STATUS */}
    <div className="ucx-status">
      <span className="ucx-status-dot" />
      REALITY ENGINE ONLINE
    </div>

    {/* INITIAL EXPERIENCE */}
    {!hasAnalysis ? (
      <div className="ucx-home">

        {/* AI ORBIT */}
        <div className="ucx-orbit">
          <div className="ucx-core">
            <SparkIcon size={25} />
          </div>

          <span className="ucx-node ucx-node-1" />
          <span className="ucx-node ucx-node-2" />
          <span className="ucx-node ucx-node-3" />
          <span className="ucx-node ucx-node-4" />
        </div>

        {/* TITLE */}
        <div className="ucx-kicker">
          DECISION INTELLIGENCE
        </div>

        <h1 className="ucx-title">
          Test the
          <span> assumption.</span>
        </h1>

        <p className="ucx-subtitle">
          Tell us what you believe is possible.
        </p>

        {/* INPUT */}
        <div className="ucx-input-box">

          {hasSpeech && (
            <button
              type="button"
              className={`ucx-mic${recording ? ' recording' : ''}`}
              onClick={toggleMic}
              disabled={isBusy}
              aria-label="Voice input"
            >
              <svg
                width="19"
                height="19"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
              >
                <path d="M12 2a3 3 0 0 1 3 3v7a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="22" />
              </svg>
            </button>
          )}

          <textarea
            ref={inputRef}
            value={displayInput}
            onChange={e => {
              if (!recording) setInput(e.target.value);
            }}
            onKeyDown={handleKeyDown}
            onInput={handleInput}
            rows={1}
            disabled={isBusy}
            placeholder="I can..."
            className="ucx-input"
            aria-label="Goal"
          />

          <button
            type="button"
            className="ucx-analyze"
            onClick={() => handleSend(null, 'analyze')}
            disabled={!input.trim() || isBusy}
          >
            {isAnalyzing ? (
              <span className="ucx-spinner" />
            ) : (
              <>
                TEST
                <span>→</span>
              </>
            )}
          </button>

        </div>

        {/* EXAMPLES */}
        {showChips && (
          <div className="ucx-examples">
            {chips.slice(0, 3).map(chip => (
              <button
                key={chip}
                type="button"
                className="ucx-example"
                onClick={() => setInput(chip)}
              >
                {chip}
              </button>
            ))}
          </div>
        )}

        {/* PROCESSING */}
        {isAnalyzing && (
          <div className="ucx-processing">
            <span />
            {stepMsg || 'Testing your assumption...'}
          </div>
        )}

        {analyzeError && (
          <div className="ucx-error">
            {analyzeError}
          </div>
        )}

      </div>
    ) : (

      /* ==================================================
         EXISTING CHAT — KEEP FUNCTIONALITY
         ================================================== */

      <div className="ucx-analysis">

        <div className="ucx-analysis-header">
          <div>
            <span>REALITY ANALYSIS</span>
            <h2>Your plan is being challenged.</h2>
          </div>

          <div className="ucx-analysis-score">
            {analysisContext.score}
          </div>
        </div>

        <div className="ucx-chat">

          {messages.map((m, i) => (
            <ChatMessage
              key={`${m.type}-${i}`}
              msg={m}
            />
          ))}

          {streaming && (
            streamText ? (
              <ChatMessage
                msg={{
                  role: 'model',
                  content: streamText,
                  type: 'chat',
                }}
                streaming
              />
            ) : (
              <TypingIndicator />
            )
          )}

          {chatLoading && !streaming && (
            <TypingIndicator />
          )}

          <div
            ref={endRef}
            className="uc-scroll-anchor"
          />

        </div>

      </div>
    )}

    {/* SMALL MENTOR */}
    <div
      className="ucx-mentor"
      title="Reality Mentor"
      aria-label="Reality Mentor"
    >
      <SparkIcon size={18} />
    </div>

  </section>
);
}