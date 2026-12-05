import { Link } from "react-router-dom";
import Icon from "../../components/Icon";
import Logo from "../../components/Logo";
import "./auth.css";

const FEATS = [
  { icon: "compass", tone: "tone-green", title: "Personalized Career Guidance", sub: "Get AI-driven career recommendations" },
  { icon: "brain", tone: "tone-violet", title: "Skill Gap Analysis", sub: "Identify your strengths & gaps" },
  { icon: "market", tone: "tone-orange", title: "Real Market Insights", sub: "Explore current job trends" },
  { icon: "book", tone: "tone-blue", title: "Interactive Learning", sub: "Learn through hands-on projects" },
  { icon: "bot", tone: "tone-cyan", title: "AI-Powered Support", sub: "Practice interviews with an AI recruiter" },
];

export function AuthField({ icon, children }) {
  return <div className="field">{icon && <Icon name={icon} size={18} />}{children}</div>;
}

// tab: "login" | "register" | undefined (verification etc.)
export default function AuthShell({ title, subtitle, tab, children }) {
  return (
    <div className="auth-page">
      <div className="auth-frame">
        <aside className="auth-side">
          <Logo size={40} />
          <h2>Build Skills. Shape Your Future.</h2>
          <ul className="auth-feats">
            {FEATS.map((f) => (
              <li key={f.title}>
                <span className={`icon-tile sm ${f.tone}`}><Icon name={f.icon} size={18} /></span>
                <div><strong>{f.title}</strong><span className="sub">{f.sub}</span></div>
              </li>
            ))}
          </ul>
          <div className="auth-quote">
            <span>“The future belongs to those who keep learning.”</span>
            <Icon name="arrow" size={34} stroke={1.4} />
          </div>
        </aside>
        <section className="auth-main">
          {tab && (
            <div className="auth-tabs" role="tablist">
              <Link to="/login" className={tab === "login" ? "is-on" : ""} role="tab" aria-selected={tab === "login"}>Login</Link>
              <Link to="/register" className={tab === "register" ? "is-on" : ""} role="tab" aria-selected={tab === "register"}>Register</Link>
            </div>
          )}
          <h1>{title}</h1>
          <p className="sub">{subtitle}</p>
          {children}
        </section>
      </div>
    </div>
  );
}
