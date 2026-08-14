import { useState, useRef, useEffect, useCallback } from 'react';

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const hasSpeech = !!SpeechRecognition;

const EXAMPLES = [
  "I want to crack UPSC in 6 months studying 4 hours a day",
  "I plan to build a fintech startup and raise Series A in 1 year",
  "I will get a job at Google as SDE with 30 LPA in 3 months",
  "I want to lose 20 kg in 30 days without exercise",
  "I aim to make ₹1 crore through F&O trading in 6 months",
];

export default function GoalInput({ onSubmit, isLoading, domain }) {
  const [text, setText]       = useState('');
  const [recording, setRec]   = useState(false);
  const [interim,   setInt]   = useState('');
  const [example,   setEx]    = useState(0);
  const recRef = useRef(null);
  const taRef  = useRef(null);

  // Cycle placeholder example
  useEffect(() => {
    const t = setInterval(() => setEx(e => (e + 1) % EXAMPLES.length), 3500);
    return () => clearInterval(t);
  }, []);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (text.trim() && !isLoading) onSubmit(text.trim());
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit(); }
  };

  // ── Voice Input ────────────────────────────────────────────────────────────
  const startRecording = useCallback(() => {
    if (!hasSpeech || recording) return;

    const rec = new SpeechRecognition();
    rec.lang             = 'en-IN';
    rec.continuous       = false;
    rec.interimResults   = true;
    rec.maxAlternatives  = 1;

    rec.onstart  = () => setRec(true);
    rec.onend    = () => { setRec(false); setInt(''); };
    rec.onerror  = () => { setRec(false); setInt(''); };

    rec.onresult = (e) => {
      let fin = '', tmp = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) fin += e.results[i][0].transcript;
        else tmp += e.results[i][0].transcript;
      }
      if (fin) setText(prev => (prev ? prev + ' ' : '') + fin.trim());
      setInt(tmp);
    };

    recRef.current = rec;
    rec.start();
  }, [recording]);

  const stopRecording = useCallback(() => {
    recRef.current?.stop();
    setRec(false);
    setInt('');
  }, []);

  const toggleMic = () => recording ? stopRecording() : startRecording();

  const DOMAIN_ICONS = { education:'🎓', startup:'🚀', career:'💼', finance:'📈', fitness:'💪' };

  return (
    <form onSubmit={handleSubmit} style={{ marginBottom: '1px' }}>
      <div className="goal-input-panel">
        <div className="goal-input-label">
          <span style={{ color: 'var(--blue)', fontSize: '0.6rem' }}>▶</span>
          MISSION OBJECTIVE
        </div>

        <textarea
          ref={taRef}
          className="goal-textarea"
          value={recording && interim ? text + ' ' + interim : text}
          onChange={e => { if (!recording) setText(e.target.value); }}
          onKeyDown={handleKeyDown}
          placeholder={EXAMPLES[example]}
          rows={3}
          disabled={isLoading}
          id="goal-textarea"
        />

        <div className="input-footer">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
            {domain && (
              <div className="domain-chip">
                {DOMAIN_ICONS[domain] || '⚡'} {domain.toUpperCase()}
              </div>
            )}
            {recording && (
              <div className="voice-status">
                <div className="voice-wave">
                  {[...Array(5)].map((_, i) => <div key={i} className="voice-bar" />)}
                </div>
                LISTENING…
              </div>
            )}
          </div>

          <div className="input-actions">
            {hasSpeech && (
              <button
                type="button"
                className={`btn-mic${recording ? ' recording' : ''}`}
                onClick={toggleMic}
                title={recording ? 'Stop recording' : 'Speak your goal (en-IN)'}
                disabled={isLoading}
                id="btn-mic"
              >
                {recording
                  ? <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="1"/></svg>
                  : <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M12 2a3 3 0 0 1 3 3v7a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>
                }
              </button>
            )}

            <button
              type="submit"
              className="btn-analyze"
              disabled={!text.trim() || isLoading}
              id="btn-analyze"
            >
              {isLoading
                ? <><span className="spinner" /> ANALYSING</>
                : <>ANALYSE<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></>
              }
            </button>
          </div>
        </div>
      </div>

      {isLoading && <div className="loading-bar" />}
    </form>
  );
}
