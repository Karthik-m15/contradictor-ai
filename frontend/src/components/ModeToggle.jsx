export default function ModeToggle({ mode, onChange, isLoading }) {
  return (
    <div className="mode-toggle-wrap">
      <span className="mode-label">FEEDBACK MODE</span>
      <div className="mode-toggle">
        {['brutal', 'kind'].map((m) => (
          <button
            key={m}
            className={`mode-btn${mode === m ? ' active' : ''}`}
            onClick={() => onChange(m)}
            disabled={isLoading}
            id={`mode-${m}`}
          >
            {m === 'brutal' ? '⚡ BRUTAL' : '💛 KIND'}
          </button>
        ))}
      </div>
    </div>
  );
}
