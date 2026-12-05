import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { ErrorMessage, LoadingState, ProgressRing } from "../../components/CommonComponents";
import Icon from "../../components/Icon";
import NeonStudent from "../../components/NeonStudent";
import "./dashboard.css";

function greeting() {
  const h = new Date().getHours();
  if (h < 12) return { text: "Good Morning", emoji: "☀️" };
  if (h < 17) return { text: "Good Afternoon", emoji: "🌤️" };
  return { text: "Good Evening", emoji: "🌙" };
}

// Derived from the real average assessment score; nothing is invented.
function skillLevel(stats) {
  if (!stats.total_assessments_taken) return { title: "Not assessed yet", sub: "Take an assessment" };
  const s = stats.average_assessment_score;
  if (s >= 70) return { title: "Advanced", sub: `Avg score ${s}%` };
  if (s >= 40) return { title: "Intermediate", sub: `Avg score ${s}%` };
  return { title: "Beginner", sub: `Avg score ${s}%` };
}

function buildRecommendations(stats) {
  const role = stats.target_role_title;
  const list = [];
  if (!stats.total_assessments_taken) list.push({ title: "Baseline skill assessment", meta: "See where you stand today", to: "/assessments", cta: "Start Assessment", icon: "assessment", tone: "violet" });
  list.push({ title: role ? `Lessons for ${role}` : "Learning Hub lessons", meta: "Concepts, resources and a quiz", to: "/learning", cta: "Start Learning", icon: "book", tone: "blue" });
  list.push({ title: "Coding practice", meta: "Problems by topic and difficulty", to: "/coding", cta: "Start Practice", icon: "terminal", tone: "cyan" });
  list.push({ title: "Mock interview", meta: "Rubric feedback on your answers", to: "/interviews", cta: "Start Interview", icon: "interview", tone: "pink" });
  if (!stats.resume_analyzed) list.push({ title: "Resume ATS check", meta: "Upload a PDF or DOCX", to: "/resume", cta: "Check Resume", icon: "resume", tone: "orange" });
  return list.slice(0, 3);
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  function load() {
    setLoading(true); setError("");
    api.dashboard.getStats().then(setStats).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }
  useEffect(() => { load(); }, []);

  const recs = useMemo(() => (stats ? buildRecommendations(stats) : []), [stats]);

  if (loading) return <LoadingState message="Loading your dashboard..." />;
  if (error) return <ErrorMessage message={error} onRetry={load} />;
  if (!stats) return null;

  const hi = greeting();
  const firstName = String(stats.username || "there").split(" ")[0];
  const checklist = stats.onboarding_checklist || [];
  const done = checklist.filter((i) => i.is_complete).length;
  const pct = checklist.length ? Math.round((done / checklist.length) * 100) : 0;
  const next = stats.suggested_next_action || {};
  const level = skillLevel(stats);

  return (
    <div className="dash">
      <section className="dash-hero">
        <div>
          <h1>{hi.text}, {firstName}! {hi.emoji}</h1>
          <p>Small steps every day lead to big results. Keep going!</p>
          <p style={{ fontSize: 12.5, marginTop: 4, opacity: 0.8 }}>
            Year {stats.year} · {stats.degree} · {stats.branch}{stats.target_role_title ? ` · Target: ${stats.target_role_title}` : ""}
          </p>
          <span className="dash-pill"><Icon name="trend" size={16} /> Your Journey Progress</span>
        </div>
        <div className="art" aria-hidden="true"><NeonStudent showNotes={false} /></div>
      </section>

      {stats.is_empty_state && (
        <div className="dash-empty">
          <span><strong>No evidence yet.</strong> Numbers here come only from your saved assessments, roadmaps, projects and interviews. Start with a career match or a baseline assessment.</span>
          <Link to="/careers" className="btn btn-primary btn-sm">Discover careers</Link>
        </div>
      )}

      <div className="dash-row">
        <section className="card dash-card">
          <h3>Journey checklist</h3>
          <div className="dash-progress">
            <ProgressRing value={pct} size={140} stroke={13} sub="Complete" />
            <ul className="dash-checks">
              {checklist.map((item) => (
                <li key={item.id}>
                  <Link to={item.action_url || "/dashboard"}>
                    <span className={`dash-dot${item.is_complete ? " on" : ""}`}>{item.is_complete && <Icon name="check" size={12} stroke={3} />}</span>
                    {item.title}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="card dash-card dash-milestone">
          <h3>Next Milestone</h3>
          <div className="head">
            <span className="icon-tile tone-yellow"><Icon name="challenge" size={22} /></span>
            <div><h4>{next.title || "Keep exploring"}</h4></div>
          </div>
          <p>{next.description}</p>
          <div className="meta"><span>{done}/{checklist.length} steps done</span><span>{pct}%</span></div>
          <div className="progress-bar-container"><div className="progress-bar-fill" style={{ width: `${pct}%` }} /></div>
          <Link to={next.url || "/careers"} className="dash-link">{next.button_text || "View Details"} <Icon name="arrow" size={14} /></Link>
        </section>
      </div>

      <div className="dash-stats">
        <div className="card dash-stat">
          <span className="icon-tile tone-blue"><Icon name="brain" size={22} /></span>
          <div><div className="lbl">Current Skill Level</div><div className="val">{level.title}</div><Link to="/assessments" className="dash-link">{level.sub}</Link></div>
        </div>
        <div className="card dash-stat">
          <span className="icon-tile tone-green"><Icon name="flame" size={22} /></span>
          <div><div className="lbl">Learning Streak</div><div className="val">{stats.current_streak_days} {stats.current_streak_days === 1 ? "Day" : "Days"}</div><Link to="/rewards" className="dash-link">{stats.current_streak_days > 0 ? "Keep it up!" : "Start today"}</Link></div>
        </div>
        <div className="card dash-stat">
          <span className="icon-tile tone-orange"><Icon name="star" size={22} /></span>
          <div><div className="lbl">XP Points</div><div className="val">{Number(stats.total_xp || 0).toLocaleString()}</div><Link to="/rewards" className="dash-link">View Rewards <Icon name="arrow" size={13} /></Link></div>
        </div>
      </div>

      <h2 className="dash-section-title">Recommended For You</h2>
      <div className="dash-recs">
        {recs.map((r) => (
          <div className="card dash-rec card-hover" key={r.title}>
            <div className="top">
              <span className={`icon-tile tone-${r.tone}`}><Icon name={r.icon} size={22} /></span>
              <div><h4>{r.title}</h4><small>{r.meta}</small></div>
            </div>
            <Link to={r.to} className="btn btn-primary btn-sm">{r.cta}</Link>
          </div>
        ))}
      </div>

      <section className="card dash-card">
        <h3>Recent activity</h3>
        {(stats.recent_activities || []).length === 0 ? (
          <p style={{ color: "var(--neutral-500)", fontSize: 14 }}>No activity yet. Finish an assessment and it will show up here.</p>
        ) : (
          <ul className="dash-act">
            {stats.recent_activities.map((a, i) => (
              <li key={i}><div>{a.title}<br /><span>{a.detail}</span></div><span>{a.date}</span></li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
