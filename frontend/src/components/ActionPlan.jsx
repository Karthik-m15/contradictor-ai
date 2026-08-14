export default function ActionPlan({ milestones }) {
  if (!milestones?.length) return null;

  const priorityClass = (p) => {
    const v = p?.toLowerCase();
    if (v === 'urgent')      return 'priority-urgent';
    if (v === 'important')   return 'priority-important';
    return 'priority-recommended';
  };

  return (
    <div className="action-panel">
      <div className="panel-label">ACTION PLAN — MISSION OBJECTIVES</div>
      <div className="milestones-list">
        {milestones.map((m, i) => (
          <div
            key={i}
            className="milestone-card"
            style={{ animationDelay: `${i * 0.08}s` }}
          >
            <div className="milestone-step">
              {String(i + 1).padStart(2, '0')}
            </div>
            <div className="milestone-body">
              <div className="milestone-action">{m.action}</div>
              <div className="milestone-meta">
                {m.duration && (
                  <span className="milestone-duration">⏱ {m.duration}</span>
                )}
                {m.priority && (
                  <span className={`milestone-priority ${priorityClass(m.priority)}`}>
                    {m.priority.toUpperCase()}
                  </span>
                )}
              </div>
              {m.success_metric && (
                <div className="milestone-success">{m.success_metric}</div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
