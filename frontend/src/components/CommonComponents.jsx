import Icon from "./Icon";

export function PageHeader({ title, subtitle, action, breadcrumbs }) {
  return (
    <div className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 16 }}>
      <div>
        {breadcrumbs && <div className="crumbs">{breadcrumbs}</div>}
        <h1 className="page-header-title">{title}</h1>
        {subtitle && <p className="page-header-subtitle">{subtitle}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

export function StatCard({ title, value, subtext, icon, trend, tone = "violet" }) {
  return (
    <div className="card stat-tile" style={{ alignItems: "flex-start" }}>
      {icon && <span className={`icon-tile ${`tone-${tone}`}`}>{typeof icon === "string" && icon.length > 2 ? <Icon name={icon} size={22} /> : <span style={{ fontSize: 20 }}>{icon}</span>}</span>}
      <div style={{ minWidth: 0 }}>
        <div className="lbl" style={{ fontWeight: 600 }}>{title}</div>
        <div className="num">{value}</div>
        {(subtext || trend) && (
          <div className="lbl" style={{ display: "flex", gap: 6, marginTop: 2 }}>
            {trend && <span style={{ fontWeight: 700, color: "var(--primary-600)" }}>{trend}</span>}
            <span>{subtext}</span>
          </div>
        )}
      </div>
    </div>
  );
}

export function ProgressBar({ percentage = 0, color, height = 8 }) {
  const clamped = Math.max(0, Math.min(100, percentage));
  return (
    <div className="progress-bar-container" style={{ height }}>
      <div className="progress-bar-fill" style={{ width: `${clamped}%`, ...(color ? { background: color } : {}) }} />
    </div>
  );
}

// Circular progress with a neon gradient stroke.
export function ProgressRing({ value = 0, size = 120, stroke = 11, label, sub }) {
  const v = Math.max(0, Math.min(100, value));
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const id = `pr${size}${stroke}`;
  return (
    <div className="ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} role="img" aria-label={`${Math.round(v)} percent`}>
        <defs>
          <linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#22d3ee" /><stop offset=".55" stopColor="#5a63ff" /><stop offset="1" stopColor="#b04dff" /></linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--neutral-100)" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={`url(#${id})`} strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)} style={{ transition: "stroke-dashoffset .6s ease" }} />
      </svg>
      <div className="ring-label"><strong>{label ?? `${Math.round(v)}%`}</strong>{sub && <span>{sub}</span>}</div>
    </div>
  );
}

export function SkillBadge({ name, status = "Not assessed" }) {
  let badgeClass = "badge-neutral";
  if (status === "Strong evidence") badgeClass = "badge-success";
  else if (status === "Demonstrated") badgeClass = "badge-primary";
  else if (status === "In progress") badgeClass = "badge-warning";
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 6, background: "var(--neutral-100)", padding: "4px 10px", borderRadius: 10, fontSize: 13, margin: 3 }}>
      <span style={{ fontWeight: 500 }}>{name}</span>
      <span className={`badge ${badgeClass}`} style={{ fontSize: 10, padding: "1px 6px" }}>{status}</span>
    </span>
  );
}

export function EmptyState({ title, description, icon = "📂", actionText, onAction }) {
  return (
    <div className="card" style={{ padding: "44px 24px", textAlign: "center", maxWidth: 600, margin: "32px auto" }}>
      <div style={{ fontSize: 44, marginBottom: 14 }}>{icon}</div>
      <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 8 }}>{title}</h3>
      <p style={{ fontSize: 14, color: "var(--neutral-500)", maxWidth: 420, margin: "0 auto 22px" }}>{description}</p>
      {actionText && onAction && <button onClick={onAction} className="btn btn-primary">{actionText}</button>}
    </div>
  );
}

export function LoadingState({ message = "Loading..." }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", padding: "64px 16px" }}>
      <div className="spin" style={{ width: 38, height: 38, border: "3px solid var(--neutral-200)", borderTopColor: "var(--primary-500)", borderRadius: "50%", marginBottom: 16 }} />
      <p style={{ color: "var(--neutral-500)", fontSize: 14 }}>{message}</p>
    </div>
  );
}

export function ErrorMessage({ message, onRetry }) {
  return (
    <div className="alert alert-danger" style={{ margin: "16px 0" }}>
      <div>⚠️</div>
      <div style={{ flex: 1 }}>
        <p style={{ fontWeight: 600 }}>{message || "An unexpected error occurred."}</p>
        {onRetry && <button onClick={onRetry} className="btn btn-secondary btn-sm" style={{ marginTop: 8 }}>Try Again</button>}
      </div>
    </div>
  );
}

export function ConfirmationModal({ isOpen, title, message, confirmText = "Confirm", cancelText = "Cancel", onConfirm, onCancel, isDanger = false }) {
  if (!isOpen) return null;
  return (
    <div className="modal-backdrop">
      <div className="modal-dialog">
        <div className="card-header"><h3 className="card-title">{title}</h3></div>
        <div className="card-body"><p style={{ fontSize: 14, color: "var(--neutral-600)" }}>{message}</p></div>
        <div className="card-footer" style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
          <button onClick={onCancel} className="btn btn-secondary">{cancelText}</button>
          <button onClick={onConfirm} className={`btn ${isDanger ? "btn-danger" : "btn-primary"}`}>{confirmText}</button>
        </div>
      </div>
    </div>
  );
}
