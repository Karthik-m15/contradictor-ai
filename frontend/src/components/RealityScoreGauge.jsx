import { useEffect, useRef, useState } from 'react';

export default function RealityScoreGauge({ score = 0, severity }) {
  const [displayed, setDisplayed] = useState(0);
  const frameRef = useRef(null);

  const safeScore = Math.max(0, Math.min(100, Number(score) || 0));

  useEffect(() => {
    let startTime = null;
    const duration = 1400;

    const animate = (time) => {
      if (!startTime) startTime = time;

      const progress = Math.min(
        (time - startTime) / duration,
        1
      );

      // Smooth ease-out
      const eased = 1 - Math.pow(1 - progress, 4);

      setDisplayed(Math.round(eased * safeScore));

      if (progress < 1) {
        frameRef.current = requestAnimationFrame(animate);
      }
    };

    setDisplayed(0);
    frameRef.current = requestAnimationFrame(animate);

    return () => {
      if (frameRef.current) {
        cancelAnimationFrame(frameRef.current);
      }
    };
  }, [safeScore]);

  /*
   * -----------------------------------------
   * SCORE STATE
   * -----------------------------------------
   */

  let scoreColor = '#f5a623';
  let glowColor = 'rgba(245,166,35,.35)';
  let status = 'CAUTION';
  let description = 'Your plan has a meaningful reality gap.';

  if (safeScore < 35) {
    scoreColor = '#ff4d67';
    glowColor = 'rgba(255,77,103,.35)';
    status = 'HIGH RISK';
    description = 'Your expectation is far from current reality.';
  } else if (safeScore >= 65) {
    scoreColor = '#35d99a';
    glowColor = 'rgba(53,217,154,.30)';
    status = 'ON TRACK';
    description = 'Your goal is closely aligned with reality.';
  }

  /*
   * -----------------------------------------
   * SVG GAUGE
   * -----------------------------------------
   */

  const size = 260;
  const center = size / 2;
  const radius = 104;
  const strokeWidth = 9;

  const startAngle = -220;
  const totalAngle = 260;

  const polar = (angle, r) => {
    const radians = (angle * Math.PI) / 180;

    return {
      x: center + r * Math.cos(radians),
      y: center + r * Math.sin(radians),
    };
  };

  const arc = (start, end, r) => {
    const startPoint = polar(start, r);
    const endPoint = polar(end, r);

    const largeArc = end - start > 180 ? 1 : 0;

    return `
      M ${startPoint.x} ${startPoint.y}
      A ${r} ${r} 0 ${largeArc} 1
      ${endPoint.x} ${endPoint.y}
    `;
  };

  const backgroundArc = arc(
    startAngle,
    startAngle + totalAngle,
    radius
  );

  const progressAngle =
    startAngle + (totalAngle * displayed) / 100;

  const progressArc = arc(
    startAngle,
    progressAngle,
    radius
  );

  /*
   * -----------------------------------------
   * NEEDLE
   * -----------------------------------------
   */

  const needlePoint = polar(
    progressAngle,
    radius - 18
  );

  const needleLeft = polar(
    progressAngle + 90,
    7
  );

  const needleRight = polar(
    progressAngle - 90,
    7
  );

  /*
   * -----------------------------------------
   * TICKS
   * -----------------------------------------
   */

  const ticks = Array.from(
    { length: 11 },
    (_, index) => {
      const angle =
        startAngle +
        (totalAngle * index) / 10;

      const outer = polar(angle, radius + 16);
      const inner = polar(
        angle,
        radius + 10
      );

      return {
        outer,
        inner,
        value: index * 10,
      };
    }
  );

  return (
    <div
      className="reality-score"
      style={{
        '--score-color': scoreColor,
        '--score-glow': glowColor,
      }}
    >

      {/* HEADER */}

      <div className="reality-score-header">

        <div>
          <span className="reality-score-eyebrow">
            REALITY SCORE
          </span>

          <h3>
            How realistic is your plan?
          </h3>
        </div>

        <span className="reality-score-live">
          <i />
          LIVE
        </span>

      </div>

      {/* GAUGE */}

      <div className="reality-score-gauge">

        <svg
          viewBox={`0 0 ${size} ${size}`}
          className="reality-score-svg"
        >

          <defs>

            <linearGradient
              id="realityScoreGradient"
              x1="0%"
              y1="0%"
              x2="100%"
              y2="100%"
            >
              <stop
                offset="0%"
                stopColor="#657cff"
              />

              <stop
                offset="55%"
                stopColor={scoreColor}
              />

              <stop
                offset="100%"
                stopColor={scoreColor}
              />
            </linearGradient>

            <filter
              id="realityScoreGlow"
              x="-50%"
              y="-50%"
              width="200%"
              height="200%"
            >
              <feGaussianBlur
                stdDeviation="5"
                result="blur"
              />

              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>

          </defs>

          {/* BACKGROUND ARC */}

          <path
            d={backgroundArc}
            fill="none"
            stroke="rgba(255,255,255,.055)"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
          />

          {/* PROGRESS ARC */}

          {displayed > 0 && (
            <path
              d={progressArc}
              fill="none"
              stroke="url(#realityScoreGradient)"
              strokeWidth={strokeWidth}
              strokeLinecap="round"
              filter="url(#realityScoreGlow)"
            />
          )}

          {/* TICKS */}

          {ticks.map((tick) => (
            <line
              key={tick.value}
              x1={tick.inner.x}
              y1={tick.inner.y}
              x2={tick.outer.x}
              y2={tick.outer.y}
              stroke={
                tick.value % 20 === 0
                  ? 'rgba(255,255,255,.25)'
                  : 'rgba(255,255,255,.09)'
              }
              strokeWidth={
                tick.value % 20 === 0
                  ? 2
                  : 1
              }
              strokeLinecap="round"
            />
          ))}

          {/* NEEDLE */}

          <polygon
            points={`
              ${needlePoint.x},${needlePoint.y}
              ${needleLeft.x},${needleLeft.y}
              ${center},${center}
              ${needleRight.x},${needleRight.y}
            `}
            fill={scoreColor}
            opacity=".9"
            style={{
              filter: `drop-shadow(0 0 7px ${scoreColor})`,
            }}
          />

          {/* CENTER */}

          <circle
            cx={center}
            cy={center}
            r="12"
            fill="#08090f"
            stroke={scoreColor}
            strokeWidth="2"
          />

          <circle
            cx={center}
            cy={center}
            r="4"
            fill={scoreColor}
          />

        </svg>

        {/* CENTER SCORE */}

        <div className="reality-score-value">

          <strong>
            {displayed}
          </strong>

          <span>/100</span>

          <small>
            REALITY INDEX
          </small>

        </div>

      </div>

      {/* STATUS */}

      <div className="reality-score-status">

        <div
          className="reality-score-status-dot"
        />

        <span>{status}</span>

      </div>

      <p className="reality-score-description">
        {description}
      </p>

      {/* SCALE */}

      <div className="reality-score-scale">

        <span>0</span>

        <div className="scale-line">
          <i />
          <i />
          <i />
          <i />
          <i />
        </div>

        <span>100</span>

      </div>

    </div>
  );
}