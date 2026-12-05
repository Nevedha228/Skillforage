import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import Icon from "./Icon";
import "./career-journey.css";

export default function CareerJourneyBar() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const [journey, setJourney] = useState(null);
  const [missions, setMissions] = useState([]);
  const [expanded, setExpanded] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([api.careerJourney.get(), api.careerJourney.missions()])
      .then(([j, m]) => {
        if (!active) return;
        setJourney(j);
        setMissions(m?.missions || []);
        setFailed(false);
      })
      .catch(() => { if (active) setFailed(true); });
    const refresh = () => {
      Promise.all([api.careerJourney.get(), api.careerJourney.missions()]).then(([j, m]) => {
        if (active) { setJourney(j); setMissions(m?.missions || []); }
      }).catch(() => {});
    };
    const timer = window.setInterval(refresh, 15000);
    window.addEventListener("skillforge:journey-refresh", refresh);
    return () => { active = false; window.clearInterval(timer); window.removeEventListener("skillforge:journey-refresh", refresh); };
  }, [pathname]);

  if (failed || !journey) return null;
  const readiness = Math.round(Number(journey.readiness_percentage || 0));
  const levelProgress = Math.round(Number(journey.level_progress_percentage || 0));
  const action = journey.next_action;

  return (
    <section className="career-journey-strip" aria-label="Career journey progress">
      <div className="journey-strip-main">
        <div className="journey-role-mark"><Icon name="compass" size={18} /></div>
        <div className="journey-role-copy">
          <span className="journey-eyebrow">YOUR CAREER JOURNEY</span>
          {journey.has_target_role ? (
            <strong title={journey.target_role_title}>{journey.target_role_title}</strong>
          ) : (
            <strong>Choose your target role</strong>
          )}
        </div>
        <div className="journey-readiness" title={journey.disclaimer}>
          <div className="journey-readiness-label"><span>Career readiness</span><b>{readiness}%</b></div>
          <div className="journey-progress-track"><span style={{ width: `${readiness}%` }} /></div>
        </div>
        <div className="journey-level">
          <span className="journey-level-icon">✦</span>
          <div><small>LEVEL {journey.level || 1} · {levelProgress}% TO NEXT</small><strong>{journey.level_title || "Novice Explorer"}</strong></div>
          <span className="journey-xp">{journey.xp || 0} XP</span>
        </div>
        <button className="journey-missions-toggle" type="button" onClick={() => setExpanded((v) => !v)} aria-expanded={expanded}>
          <Icon name="target" size={16} /> Missions <span>{missions.length}</span><Icon name="chevron" size={14} className={expanded ? "journey-chevron expanded" : "journey-chevron"} />
        </button>
        {action && <button className="journey-next-action" type="button" onClick={() => navigate(action.route || "/careers")} title={action.detail}>
          <span>Next step</span><strong>{action.title}</strong><Icon name="arrow" size={15} />
        </button>}
      </div>
      <div className="journey-level-progress"><span style={{ width: `${levelProgress}%` }} /></div>
      {expanded && <div className="journey-missions-panel">
        <div className="journey-missions-heading"><div><strong>Today’s career missions</strong><p>Earn XP by completing real learning and practice activities.</p></div><span>🎯 Build momentum</span></div>
        <div className="journey-mission-grid">
          {missions.map((mission) => <button key={mission.id} className="journey-mission-card" type="button" onClick={() => navigate(mission.route || "/dashboard")}>
            <span className="journey-mission-xp">+{mission.xp_reward} XP</span><strong>{mission.title}</strong><p>{mission.description}</p><span className="journey-mission-link">Start mission <Icon name="arrow" size={13} /></span>
          </button>)}
        </div>
        <p className="journey-disclaimer">{journey.disclaimer}</p>
      </div>}
    </section>
  );
}
