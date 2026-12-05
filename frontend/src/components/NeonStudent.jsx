// Original vector illustration: a student with a laptop and a friendly AI robot, floating skill tiles.
function Tile({ x, y, s = 58, from, to, children, rot = 0 }) {
  const id = `t${x}${y}`;
  return (
    <g transform={`translate(${x} ${y}) rotate(${rot} ${s / 2} ${s / 2})`}>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor={from} /><stop offset="1" stopColor={to} />
        </linearGradient>
      </defs>
      <rect width={s} height={s} rx={s * 0.3} fill={`url(#${id})`} />
      <rect width={s} height={s} rx={s * 0.3} fill="none" stroke="rgba(255,255,255,.45)" strokeWidth="1.5" />
      <g transform={`translate(${s / 2} ${s / 2})`} stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" fill="none">{children}</g>
    </g>
  );
}

export default function NeonStudent({ className = "", showNotes = true }) {
  return (
    <svg className={className} viewBox="0 0 560 470" role="img" aria-label="A student learning with a laptop next to a friendly AI robot">
      <defs>
        <radialGradient id="ns-glow" cx="50%" cy="55%" r="55%">
          <stop offset="0" stopColor="#7a4dff" stopOpacity=".55" /><stop offset="1" stopColor="#7a4dff" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="ns-hoodie" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#8b6bff" /><stop offset="1" stopColor="#5a3fe0" /></linearGradient>
        <linearGradient id="ns-pants" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3b2f9e" /><stop offset="1" stopColor="#241c6e" /></linearGradient>
        <linearGradient id="ns-robot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffffff" /><stop offset="1" stopColor="#c9c9f5" /></linearGradient>
        <linearGradient id="ns-ring" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#a259ff" /><stop offset="1" stopColor="#22d3ee" /></linearGradient>
      </defs>
      <ellipse cx="280" cy="260" rx="270" ry="210" fill="url(#ns-glow)" />

      {/* neon platform */}
      <ellipse cx="270" cy="410" rx="200" ry="34" fill="#1a1560" opacity=".85" />
      <ellipse cx="270" cy="408" rx="200" ry="34" fill="none" stroke="url(#ns-ring)" strokeWidth="3" />
      <ellipse cx="270" cy="408" rx="150" ry="22" fill="none" stroke="#7a4dff" strokeOpacity=".5" strokeWidth="2" />

      {/* floating skill tiles */}
      <Tile x={120} y={60} from="#22d3ee" to="#3b82f6" rot={-8}><circle r="9" /><path d="M-9 -12h4M9 -12h-4" /></Tile>
      <Tile x={300} y={42} s={64} from="#8b5cf6" to="#3b82f6" rot={6}><path d="M-12 12V0M0 12V-12M12 12V4" /></Tile>
      <Tile x={372} y={140} from="#6a4ff2" to="#22d3ee" rot={10}><path d="m-8-8-8 8 8 8M8-8l8 8-8 8" strokeWidth="3" /></Tile>
      <Tile x={52} y={170} s={52} from="#e879f9" to="#8b5cf6" rot={-6}><circle r="11" /><path d="M0-6v6l4 3" /></Tile>
      <Tile x={500} y={176} s={46} from="#34d399" to="#22d3ee" rot={8}><circle r="8" /><path d="M-3-12h6" /></Tile>

      {/* student */}
      <g>
        <path d="M120 400c10-48 60-66 150-66s140 18 150 66z" fill="url(#ns-pants)" />
        <path d="M205 245c0-26 30-36 66-36s66 10 66 36l12 98c-20 20-60 30-78 30s-58-10-78-30z" fill="url(#ns-hoodie)" />
        <path d="M236 214c10 22 52 22 70 0" fill="none" stroke="#c9bcff" strokeWidth="5" strokeLinecap="round" />
        <rect x="262" y="190" width="18" height="26" rx="8" fill="#e8b48f" />
        <circle cx="271" cy="168" r="36" fill="#f3c9a8" />
        <path d="M232 168c-6-44 22-62 46-62 32 0 50 22 44 62-6-18-18-30-34-34-14 10-34 14-56 34z" fill="#1d1650" />
        <path d="M232 168c-8 40-4 70 14 96-14-8-26-30-28-52-2-24 4-34 14-44zM316 160c12 14 20 40 8 80-4 12-10 20-18 26 10-24 14-60 10-106z" fill="#241b66" />
        <circle cx="258" cy="172" r="3.2" fill="#2a1d6e" /><circle cx="285" cy="172" r="3.2" fill="#2a1d6e" />
        <path d="M264 186c4 4 12 4 16 0" stroke="#b9674f" strokeWidth="2.4" strokeLinecap="round" fill="none" />
        <circle cx="250" cy="182" r="6" fill="#ff9aa8" opacity=".4" /><circle cx="294" cy="182" r="6" fill="#ff9aa8" opacity=".4" />
        {/* laptop */}
        <path d="M196 292h150l14 60H182z" fill="#1b1750" stroke="#8b6bff" strokeWidth="2.5" strokeLinejoin="round" />
        <rect x="204" y="298" width="134" height="46" rx="4" fill="#0f0c3d" opacity=".0" />
        <circle cx="271" cy="320" r="9" fill="#22d3ee" opacity=".9" />
        <path d="M262 321l6 5 10-12" stroke="#0f0c3d" strokeWidth="2.6" fill="none" strokeLinecap="round" />
        <path d="M168 352h206l6 12H162z" fill="#c9bcff" />
        {/* arms */}
        <path d="M214 262c-22 20-30 56-8 82l22-6c-10-18-8-34 8-52z" fill="#7b5bf5" />
        <path d="M328 262c22 20 30 56 8 82l-22-6c10-18 8-34-8-52z" fill="#7b5bf5" />
        <circle cx="214" cy="346" r="9" fill="#f3c9a8" /><circle cx="330" cy="346" r="9" fill="#f3c9a8" />
      </g>

      {/* robot */}
      <g className="ns-bob">
        <path d="M452 238v-22" stroke="#c9bcff" strokeWidth="4" strokeLinecap="round" /><circle cx="452" cy="212" r="7" fill="#22d3ee" />
        <rect x="414" y="238" width="76" height="62" rx="26" fill="url(#ns-robot)" />
        <rect x="424" y="250" width="56" height="34" rx="16" fill="#120e49" />
        <circle cx="441" cy="267" r="6" fill="#22d3ee" /><circle cx="463" cy="267" r="6" fill="#22d3ee" />
        <rect x="406" y="262" width="10" height="22" rx="5" fill="#a89cff" /><rect x="488" y="262" width="10" height="22" rx="5" fill="#a89cff" />
        <rect x="424" y="304" width="56" height="64" rx="24" fill="url(#ns-robot)" />
        <circle cx="452" cy="334" r="9" fill="#8b6bff" /><circle cx="452" cy="334" r="4" fill="#22d3ee" />
        <path d="M424 322c-16 6-24 18-22 32M480 322c16 6 24 18 22 32" stroke="#c9c9f5" strokeWidth="9" strokeLinecap="round" fill="none" />
        <ellipse cx="452" cy="376" rx="30" ry="8" fill="#22d3ee" opacity=".35" />
      </g>

      {showNotes && (
        <g fontFamily="Caveat, 'Segoe Script', cursive" fill="#fff" fontSize="30" opacity=".95">
          <text x="452" y="52" transform="rotate(-6 452 52)">Build</text>
          <text x="458" y="84" transform="rotate(-6 458 84)">Learn</text>
          <text x="464" y="116" transform="rotate(-6 464 116)">Grow</text>
        </g>
      )}
      <style>{`.ns-bob{animation:nsbob 4s ease-in-out infinite;transform-origin:452px 300px}@keyframes nsbob{50%{transform:translateY(-7px)}}`}</style>
    </svg>
  );
}
