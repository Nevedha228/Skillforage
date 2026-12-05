import { Link } from "react-router-dom";

export function LogoMark({ size = 36 }) {
  const id = `lg${size}`;
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <defs>
        <linearGradient id={id} x1="6" y1="4" x2="42" y2="44" gradientUnits="userSpaceOnUse">
          <stop stopColor="#a259ff" /><stop offset=".55" stopColor="#5b6bff" /><stop offset="1" stopColor="#22d3ee" />
        </linearGradient>
      </defs>
      <path d="M24 2.5 43 13.5v21L24 45.5 5 34.5v-21z" fill={`url(#${id})`} />
      <path d="M24 2.5 43 13.5v21L24 45.5 5 34.5v-21z" fill="none" stroke="rgba(255,255,255,.35)" strokeWidth="1.2" />
      <path d="M31 17.5c-1.6-2-4-3-7-3-4 0-6.8 1.9-6.8 5 0 3.3 3 4.3 6.8 5.3 3.6.9 6.8 1.9 6.8 5.4 0 3.2-3 5.2-7 5.2-3.2 0-5.8-1.2-7.6-3.4" fill="none" stroke="#fff" strokeWidth="3.4" strokeLinecap="round" />
    </svg>
  );
}

export default function Logo({ to = "/", size = 36, tagline, className = "" }) {
  return (
    <Link to={to} className={`brand ${className}`} aria-label="SkillForge AI home">
      <LogoMark size={size} />
      <span className="brand-text">
        <strong>SkillForge <em>AI</em></strong>
        {tagline && <small>{tagline}</small>}
      </span>
      <style>{`
        .brand{display:inline-flex;align-items:center;gap:10px;color:#fff}
        .brand:hover{color:#fff}
        .brand-text strong{font-size:18px;font-weight:800;letter-spacing:-.01em;display:block;line-height:1.1;color:#fff}
        .brand-text em{font-style:normal;background:linear-gradient(90deg,#b58cff,#6aa8ff);-webkit-background-clip:text;background-clip:text;color:transparent}
        .brand-text small{display:block;font-size:11px;color:#8e94cf;margin-top:2px}
      `}</style>
    </Link>
  );
}
