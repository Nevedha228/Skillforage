import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import Icon from "../../components/Icon";
import Logo from "../../components/Logo";
import NeonStudent from "../../components/NeonStudent";
import { NAV_LINKS, FEATURES, MODULES, JOURNEY, YEARS, DEMO_STEPS, STATS, PILLARS } from "./landingContent";
import "./landing.css";

const TONE = { violet: "tone-violet", blue: "tone-blue", teal: "tone-green", cyan: "tone-cyan", amber: "tone-yellow", orange: "tone-orange", indigo: "tone-blue", mint: "tone-green", lavender: "tone-pink" };

function Nav({ user }) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);
  const auth = user
    ? <Link to="/dashboard" className="lp-btn lp-btn--primary">Open Dashboard</Link>
    : <><Link to="/login" className="lp-btn lp-btn--ghost">Login</Link><Link to="/register" className="lp-btn lp-btn--primary">Get Started</Link></>;
  return (
    <header className="lp-nav">
      <div className="lp-nav-inner">
        <Logo size={38} />
        <nav className={`lp-nav-links${open ? " is-open" : ""}`} aria-label="Primary">
          {NAV_LINKS.map((l, i) => <a key={l.label} href={l.href} className={i === 0 ? "is-on" : ""} onClick={() => setOpen(false)}>{l.label}</a>)}
          <div className="lp-nav-auth lp-only-mobile">{auth}</div>
        </nav>
        <div className="lp-nav-auth lp-only-desktop">{auth}</div>
        <button type="button" className="lp-burger" aria-label="Toggle menu" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
          <Icon name={open ? "close" : "menu"} size={22} />
        </button>
      </div>
    </header>
  );
}

function HackathonPopup({ data, onDismiss }) {
  const { event } = data;
  return (
    <div className="modal-backdrop">
      <div className="modal-dialog" role="dialog" aria-modal="true" aria-labelledby="lp-hack-title" style={{ padding: 28 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 16 }}>
          <div>
            <span className="badge badge-warning" style={{ marginBottom: 6 }}>Featured Event</span>
            <h3 id="lp-hack-title" style={{ fontSize: 18, fontWeight: 700 }}>Featured Student Hackathon</h3>
          </div>
          <button onClick={onDismiss} aria-label="Dismiss" style={{ background: "none", border: "none", fontSize: 20, cursor: "pointer", color: "var(--neutral-500)" }}>✕</button>
        </div>
        <div style={{ marginBottom: 16 }}>
          <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 4 }}>{event.name}</div>
          <div style={{ fontSize: 13, marginBottom: 8, color: "var(--neutral-600)" }}>Organized by: <strong>{event.organizer}</strong> • {String(event.mode || "").toUpperCase()}</div>
          <p style={{ fontSize: 13, lineHeight: 1.5, color: "var(--neutral-600)" }}>{event.description}</p>
        </div>
        <div style={{ fontSize: 11, marginBottom: 20, color: "var(--neutral-500)" }}>Verified: {data.data_last_updated} • {data.disclaimer}</div>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: 12 }}>
          <button onClick={onDismiss} className="btn btn-secondary">Dismiss for Session</button>
          <a href={event.official_link} target="_blank" rel="noopener noreferrer" className="btn btn-primary">View Official Portal ↗</a>
        </div>
      </div>
    </div>
  );
}

export function Landing() {
  const { user } = useAuth();
  const [popup, setPopup] = useState(null);

  useEffect(() => {
    if (sessionStorage.getItem("sf_hackathon_popup_dismissed")) return;
    api.hackathons.getPopup()
      .then((res) => { if (res && res.show_popup && res.event && !res.event.is_demo) setPopup(res); })
      .catch(() => {});
  }, []);
  const dismissPopup = () => { sessionStorage.setItem("sf_hackathon_popup_dismissed", "true"); setPopup(null); };
  const go = (to) => (user ? "/dashboard" : to);

  return (
    <div className="lp" id="top">
      <a className="lp-skip" href="#main">Skip to content</a>
      <Nav user={user} />
      <main id="main">
        <section className="lp-hero">
          <div className="lp-container lp-hero-grid">
            <div className="lp-hero-copy">
              <h1>From Skills to <span className="lp-grad">Dreams</span> — Powered by <span className="lp-grad">AI</span> <span className="lp-spark">✦</span></h1>
              <p className="lp-lead">
                Your <span className="lp-hl">personalized</span> career development platform. Discover your potential, build in-demand skills,
                get real-time <span className="lp-hl">market insights</span> and become interview-ready — all in one place.
              </p>
              <div className="lp-hero-actions">
                <Link to={go("/register")} className="lp-btn lp-btn--primary lp-btn--lg">{user ? "Open Dashboard" : "Get Started Free"}</Link>
                <a href="#how" className="lp-btn lp-btn--outline lp-btn--lg">Learn More</a>
              </div>
            </div>
            <div className="lp-hero-visual"><NeonStudent /></div>
          </div>
          <div className="lp-container">
            <div className="lp-stats" role="list">
              {STATS.map((s) => (
                <div className="lp-stat" role="listitem" key={s.label}>
                  <span className="lp-stat-ico"><Icon name={s.icon} size={24} /></span>
                  <div><strong>{s.value}</strong><span>{s.label}</span></div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="features" className="lp-section lp-container">
          <h2 className="lp-h2">Everything you need, in one place</h2>
          <p className="lp-sub">Five things SkillForge AI does for you from day one.</p>
          <div className="lp-feature-grid">
            {FEATURES.map((f) => (
              <article className="lp-card" key={f.title}>
                <span className={`icon-tile ${TONE[f.tone] || ""}`}><Icon name={f.icon} size={22} /></span>
                <h3>{f.title}</h3><p>{f.text}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="how" className="lp-section lp-container">
          <h2 className="lp-h2">How SkillForge AI works</h2>
          <p className="lp-sub">The same workflow you will follow inside the app.</p>
          <ol className="lp-journey">
            {JOURNEY.map((j) => (
              <li key={j.label}><span className={`icon-tile ${TONE[j.tone] || ""}`}><Icon name={j.icon} size={22} /></span><span>{j.label}</span></li>
            ))}
          </ol>
          <ol className="lp-steps">{DEMO_STEPS.map((s, i) => <li key={s}><b>{i + 1}</b><span>{s}</span></li>)}</ol>
        </section>

        <section id="modules" className="lp-section lp-container">
          <h2 className="lp-h2">Ten modules, one connected journey</h2>
          <p className="lp-sub">Each module feeds the next, so your progress is never scattered.</p>
          <div className="lp-module-grid">
            {MODULES.map((m) => (
              <Link key={m.title} to={go("/register")} className="lp-card lp-module">
                <span className={`icon-tile sm ${TONE[m.tone] || ""}`}><Icon name={m.icon} size={18} /></span>
                <div><h3>{m.title}</h3><p>{m.text}</p>{m.note && <em>{m.note}</em>}</div>
              </Link>
            ))}
          </div>
        </section>

        <section className="lp-section lp-container">
          <h2 className="lp-h2">A plan for every year of college</h2>
          <div className="lp-years">
            {YEARS.map((y) => (
              <article className="lp-card" key={y.year}>
                <span className={`icon-tile ${TONE[y.tone] || ""}`}><Icon name={y.icon} size={22} /></span>
                <small>{y.year}</small><h3>{y.title}</h3><p>{y.text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="lp-container">
          <div className="lp-cta">
            <div><h2>Your Dreams. Our AI. A Better You.</h2><p>Create a free account and start with career discovery today.</p></div>
            <Link to={go("/register")} className="lp-btn lp-btn--light lp-btn--lg">{user ? "Open Dashboard" : "Get Started Free"} <Icon name="arrow" size={18} /></Link>
          </div>
        </section>
      </main>

      <footer className="lp-footer">
        <div className="lp-container lp-footer-in">
          <Logo size={34} tagline="Build Skills. Shape Your Future." />
          <ul>{PILLARS.map((p) => <li key={p.label}><Icon name={p.icon} size={18} />{p.label}</li>)}</ul>
          <span className="lp-footer-tag">Your Dreams. Our AI. A Better You.</span>
        </div>
      </footer>
      {popup && <HackathonPopup data={popup} onDismiss={dismissPopup} />}
    </div>
  );
}

export default Landing;
