/**
 * Premium animated background — gradient mesh, neural lines, particles.
 * CSS-only animations for performance.
 */
export default function PremiumBackground() {
  return (
    <div className="premium-bg" aria-hidden="true">
      <div className="premium-bg__mesh" />
      <div className="premium-bg__orb premium-bg__orb--1" />
      <div className="premium-bg__orb premium-bg__orb--2" />
      <div className="premium-bg__orb premium-bg__orb--3" />

      <svg className="premium-bg__neural" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice">
        <defs>
          <linearGradient id="neural-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="rgba(99,102,241,0.15)" />
            <stop offset="50%" stopColor="rgba(56,189,248,0.1)" />
            <stop offset="100%" stopColor="rgba(168,85,247,0.12)" />
          </linearGradient>
        </defs>
        <g stroke="url(#neural-grad)" strokeWidth="0.6" fill="none" opacity="0.35">
          <path className="premium-bg__line premium-bg__line--1" d="M0,450 Q360,200 720,450 T1440,450" />
          <path className="premium-bg__line premium-bg__line--2" d="M0,300 Q480,600 960,300 T1440,300" />
          <path className="premium-bg__line premium-bg__line--3" d="M0,600 Q400,350 800,600 T1440,600" />
        </g>
        {[
          [120, 180], [380, 120], [620, 280], [900, 150], [1180, 320],
          [200, 520], [540, 680], [820, 580], [1100, 720], [1320, 480],
        ].map(([cx, cy], i) => (
          <circle
            key={i}
            cx={cx}
            cy={cy}
            r="2"
            fill="rgba(255,255,255,0.25)"
            className={`premium-bg__node premium-bg__node--${(i % 3) + 1}`}
          />
        ))}
      </svg>

      <div className="premium-bg__grid" />
      <div className="premium-bg__vignette" />
    </div>
  );
}
