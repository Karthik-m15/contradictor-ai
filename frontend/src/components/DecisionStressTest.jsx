function Section({ label, children, className = '' }) {
  return <section className={`stress-section ${className}`}><div className="panel-label">{label}</div>{children}</section>;
}

export default function DecisionStressTest({ analysis }) {
  if (!analysis) return null;
  const { expectation, ml_understanding: ml, reality_gap: gap, assumptions, biases, devil_ai: devil, scenarios, reality_path: path } = analysis;
  return <div className="stress-test" aria-label="Decision stress test">
    <div className="stress-intro"><div><span className="stress-kicker">Reality Intelligence Engine</span><h2>Decision stress test</h2><p>{analysis.methodology}</p></div><div className={`gap-badge gap-badge--${gap.label.toLowerCase().replace(' ', '-')}`}>{gap.label} reality gap</div></div>
    <div className="stress-grid stress-grid--summary">
      <Section label="Your expectation"><p className="stress-quote">“{expectation.statement}”</p><div className="meta-row"><span>{expectation.domain}</span><span>Timeline: {expectation.timeline}</span></div></Section>
      <Section label="ML understanding"><div className="ml-domain">{ml.domain}</div><p>BERT domain confidence: <strong>{Math.round(ml.confidence * 100)}%</strong></p><small>{ml.model_note}</small></Section>
      <Section label="Reality gap"><div className="gap-score">{gap.score}<span>/100</span></div><p>{gap.explanation}</p><div className="tag-row">{gap.contributors.map(item => <span key={item} className="stress-tag">{item}</span>)}</div></Section>
    </div>
    <div className="stress-grid">
      <Section label="Assumptions under test"><div className="assumption-list">{assumptions.map(item => <div className="assumption" key={item.assumption}><div><strong>{item.assumption}</strong><p>{item.explanation}</p></div><span className={`risk risk--${item.risk_level.toLowerCase()}`}>{item.risk_level}</span></div>)}</div></Section>
      <Section label="Potential reasoning biases">{biases.length ? <div className="bias-list">{biases.map(item => <div className="bias" key={item.name}><strong>{item.name}</strong><p>{item.why}</p><small>{item.effect}</small></div>)}</div> : <p className="empty-state">No specific cognitive bias is flagged from this statement alone. Add more reasoning or constraints to test it further.</p>}</Section>
    </div>
    <Section label="Devil AI — try to break my plan" className="devil-section"><div className="devil-head"><div><h3>{devil.verdict}</h3><p>Weakest assumption: <strong>{devil.weakest_assumption}</strong></p></div><div className="survival"><strong>{devil.survival_score.survived}/{devil.survival_score.out_of}</strong><span>challenges survived</span></div></div><div className="challenge-list">{devil.challenges.map((item, index) => <article className="challenge" key={item.title}><span>{String(index + 1).padStart(2, '0')}</span><div><small>{item.type}</small><h4>{item.title}</h4><p>{item.challenge}</p><em>What could save it: {item.what_would_save_it}</em></div></article>)}</div></Section>
    <Section label="Scenario simulation"><div className="scenario-grid">{scenarios.map(item => <article className={`scenario scenario--${item.tone}`} key={item.name}><h3>{item.name}</h3><p>{item.outcome}</p><small><strong>Needs to be true:</strong> {item.assumption}</small><small><strong>Main risk:</strong> {item.risk}</small></article>)}</div></Section>
    <Section label="Reality path" className="path-section"><p className="path-target"><strong>Revised target:</strong> {path.revised_target}</p><div className="path-columns"><div><strong>What needs to change</strong><ul>{path.what_needs_to_change.map(item => <li key={item}>{item}</li>)}</ul></div><div><strong>Action steps</strong><ol>{path.action_steps.map(item => <li key={item}>{item}</li>)}</ol></div></div></Section>
  </div>;
}
