/**
 * Blended artistic chat background — domains + AI + growth motifs.
 */
export default function ChatArtBackground({ domain = '' }) {
  const d = domain.toLowerCase();

  return (
    <svg
      className="chat-art-bg"
      viewBox="0 0 800 600"
      preserveAspectRatio="xMidYMid slice"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <defs>
        <radialGradient id="chat-glow" cx="50%" cy="40%" r="60%">
          <stop offset="0%" stopColor="rgba(99,102,241,0.06)" />
          <stop offset="100%" stopColor="rgba(99,102,241,0)" />
        </radialGradient>
        <linearGradient id="chat-flow" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="rgba(56,189,248,0.04)" />
          <stop offset="100%" stopColor="rgba(168,85,247,0.04)" />
        </linearGradient>
      </defs>

      <rect width="800" height="600" fill="url(#chat-glow)" />
      <ellipse cx="400" cy="280" rx="320" ry="200" fill="url(#chat-flow)" />

      {/* Neural / AI constellation */}
      <g stroke="rgba(255,255,255,0.04)" strokeWidth="0.8" fill="none">
        <path d="M80,120 L200,180 L340,90 L480,200 L620,110 L720,190" />
        <path d="M60,380 L180,320 L300,420 L440,340 L580,440 L740,360" />
        <circle cx="200" cy="180" r="3" fill="rgba(99,102,241,0.12)" />
        <circle cx="480" cy="200" r="3" fill="rgba(56,189,248,0.12)" />
        <circle cx="300" cy="420" r="3" fill="rgba(168,85,247,0.12)" />
      </g>

      {/* Growth curve */}
      <path
        d="M40,480 Q200,420 360,380 T680,300"
        fill="none"
        stroke="rgba(255,255,255,0.03)"
        strokeWidth="1.5"
        strokeLinecap="round"
      />

      {/* Education — mortarboard silhouette */}
      {(d === 'education' || !d) && (
        <g transform="translate(680, 48)" opacity={d === 'education' ? 0.06 : 0.035} fill="none" stroke="white" strokeWidth="1.5">
          <polygon points="40,8 72,24 40,40 8,24" fill="rgba(255,255,255,0.03)" />
          <path d="M16 32 Q16 52 40 54 Q64 52 64 32" />
        </g>
      )}

      {/* Career — ascending steps */}
      {(d === 'career' || !d) && (
        <g transform="translate(48, 420)" opacity={d === 'career' ? 0.06 : 0.03} fill="none" stroke="white" strokeWidth="1.5">
          <rect x="0" y="40" width="24" height="24" rx="4" />
          <rect x="32" y="24" width="24" height="40" rx="4" />
          <rect x="64" y="8" width="24" height="56" rx="4" />
        </g>
      )}

      {/* Finance — chart wave */}
      {(d === 'finance' || !d) && (
        <g transform="translate(580, 420)" opacity={d === 'finance' ? 0.06 : 0.03} fill="none" stroke="white" strokeWidth="1.5">
          <polyline points="0,60 30,45 60,50 90,25 120,35 150,10" strokeLinecap="round" />
        </g>
      )}

      {/* Fitness — pulse ring */}
      {(d === 'fitness' || !d) && (
        <g transform="translate(620, 280)" opacity={d === 'fitness' ? 0.06 : 0.03} fill="none" stroke="white" strokeWidth="1.5">
          <circle cx="30" cy="30" r="22" />
          <circle cx="30" cy="30" r="12" />
        </g>
      )}

      {/* Startup — rocket outline */}
      {(d === 'startup' || !d) && (
        <g transform="translate(100, 80)" opacity={d === 'startup' ? 0.06 : 0.035} fill="none" stroke="white" strokeWidth="1.5">
          <path d="M30,70 Q30,30 45,8 Q60,30 60,70" />
          <circle cx="45" cy="38" r="8" />
        </g>
      )}

      {/* Data nodes — always visible */}
      <g fill="rgba(255,255,255,0.025)">
        {[...Array(12)].map((_, i) => (
          <circle key={i} cx={80 + (i % 4) * 180} cy={160 + Math.floor(i / 4) * 120} r="1.5" />
        ))}
      </g>
    </svg>
  );
}
