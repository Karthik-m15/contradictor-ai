export default function GapTable({ gaps }) {
  if (!gaps) return null;

  const rows = [
    { key: 'timeline_gap', label: 'TIMELINE' },
    { key: 'effort_gap', label: 'EFFORT' },
    { key: 'mindset_gap', label: 'MINDSET' },
  ];

  const getColor = (v) =>
    v > 0.65
      ? 'var(--red)'
      : v > 0.35
      ? 'var(--amber)'
      : 'var(--green)';

  return (
    <div
  className="gap-panel"
  style={{
    height: "fit-content",
    minHeight: 0,
    alignSelf: "flex-start",
    boxSizing: "border-box",
  }}
>
      <div className="panel-label">GAP ANALYSIS</div>

      {rows.map(({ key, label }) => {
        const val = gaps[key] ?? 0;
        const pct = Math.min(Math.round(val * 100), 100);
        const color = getColor(val);

        return (
          <div key={key} className="gap-item">
            <div className="gap-item-header">
              <span className="gap-item-name">
                {label}
              </span>

              <span
                className="gap-item-pct"
                style={{ color }}
              >
                {pct}% off
              </span>
            </div>

            <div className="gap-track">
              <div
                className="gap-fill"
                style={{
                  width: `${pct}%`,
                  background: color,
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}