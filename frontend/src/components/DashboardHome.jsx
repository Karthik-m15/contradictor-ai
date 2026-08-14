import { useState, useRef } from 'react';

const SpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition;

const hasSpeech = !!SpeechRecognition;

export default function DashboardHome({
  onAnalyze,
  isAnalyzing,
  error,
}) {
  const [goal, setGoal] = useState('');
  const [recording, setRecording] = useState(false);
  const [interim, setInterim] = useState('');

  const recognitionRef = useRef(null);

  const examples = [
    'Get a 15 LPA job in 3 months',
    'Build a profitable startup in 6 months',
    'Lose 10 kg in 3 months',
  ];

  const submit = (e) => {
    e.preventDefault();

    if (!goal.trim() || isAnalyzing) return;

    onAnalyze(goal.trim());
  };

  const toggleMic = () => {
    if (!hasSpeech || isAnalyzing) return;

    // Stop recording
    if (recording) {
      recognitionRef.current?.stop();
      setRecording(false);
      setInterim('');
      return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = 'en-IN';
    recognition.continuous = false;
    recognition.interimResults = true;

    recognition.onstart = () => {
      setRecording(true);
    };

    recognition.onend = () => {
      setRecording(false);
      setInterim('');
    };

    recognition.onerror = () => {
      setRecording(false);
      setInterim('');
    };

    recognition.onresult = (event) => {
      let finalText = '';
      let temporaryText = '';

      for (
        let i = event.resultIndex;
        i < event.results.length;
        i++
      ) {
        const transcript =
          event.results[i][0].transcript;

        if (event.results[i].isFinal) {
          finalText += transcript;
        } else {
          temporaryText += transcript;
        }
      }

      if (finalText) {
        setGoal((prev) =>
          prev
            ? `${prev} ${finalText.trim()}`
            : finalText.trim()
        );
      }

      setInterim(temporaryText);
    };

    recognitionRef.current = recognition;
    recognition.start();
  };

  const displayGoal =
    recording && interim
      ? `${goal} ${interim}`
      : goal;

  return (
    <main className="dashboard-layout">

      {/* LEFT — EXISTING GOAL EXPERIENCE */}
      <section className="dashboard-home">

        <div className="dashboard-kicker">
          REALITY INTELLIGENCE
        </div>

        <h1>
          Test your plan
          <span> against reality.</span>
        </h1>

        <p className="dashboard-subtitle">
          Tell us what you want to achieve.
        </p>

        <form
          className="goal-input"
          onSubmit={submit}
        >

          {/* MICROPHONE */}
          {hasSpeech && (
            <button
              type="button"
              className={`goal-mic ${
                recording ? 'recording' : ''
              }`}
              onClick={toggleMic}
              disabled={isAnalyzing}
              aria-label={
                recording
                  ? 'Stop voice input'
                  : 'Start voice input'
              }
            >
              {recording ? (
                <span className="mic-stop" />
              ) : (
                <svg
                  width="20"
                  height="20"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                >
                  <path d="M12 2a3 3 0 0 1 3 3v7a3 3 0 0 1-6 0V5a3 3 0 0 1 3-3z" />
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                  <line x1="12" y1="19" x2="12" y2="22" />
                </svg>
              )}
            </button>
          )}

          <input
            type="text"
            value={displayGoal}
            onChange={(e) => {
              if (!recording) {
                setGoal(e.target.value);
              }
            }}
            placeholder="I want to..."
            disabled={isAnalyzing}
          />

          <button
            type="submit"
            disabled={!goal.trim() || isAnalyzing}
          >
            {isAnalyzing
              ? 'ANALYZING...'
              : 'ANALYZE'}

            {!isAnalyzing && (
              <span>→</span>
            )}
          </button>

        </form>

        {/* VOICE STATUS */}
        {recording && (
          <div className="voice-status">
            <span className="voice-dot" />
            Listening...
          </div>
        )}

        <div className="goal-examples">
          {examples.map((example) => (
            <button
              key={example}
              type="button"
              onClick={() => setGoal(example)}
              disabled={isAnalyzing}
            >
              {example}
            </button>
          ))}
        </div>

        {error && (
          <div className="dashboard-error">
            {error}
          </div>
        )}

      </section>

    </main>
  );
}