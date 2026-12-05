import { useEffect, useState } from "react";
import { api } from "../../api/client";

const WEEKS_PER_MONTH = 4.345;

export default function WhatIf() {
  const [roles, setRoles] = useState([]);
  const [rolesError, setRolesError] = useState("");
  const [roleId, setRoleId] = useState("");
  const [hours, setHours] = useState("1");
  const [weeks, setWeeks] = useState("8");
  const [projects, setProjects] = useState("1");
  const [skills, setSkills] = useState("SQL, Python, Excel");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  useEffect(() => {
    let cancelled = false;
    api.careers
      .list()
      .then((data) => {
        if (cancelled) return;
        const list = data?.roles || [];
        setRoles(list);
        if (list.length) setRoleId((current) => current || list[0].id);
      })
      .catch((e) => {
        if (!cancelled) setRolesError(e.message || "Could not load career roles.");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const totalHours = Number(hours) * Number(weeks) * 7;
  const roleTitle = roles.find((r) => r.id === roleId)?.title || "";

  function invalidate() {
    setResult(null);
    setError("");
  }

  async function simulate(event) {
    event.preventDefault();
    if (!roleId) {
      setError("Please choose a target career first.");
      return;
    }
    const months = Math.max(1, Math.round(Number(weeks) / WEEKS_PER_MONTH));
    setLoading(true);
    setError("");
    try {
      const data = await api.whatIf.simulate({
        scenario_a: {
          name: "My plan",
          daily_hours: Number(hours),
          additional_skills: skills.split(",").map((s) => s.trim()).filter(Boolean),
          projects_to_complete: Number(projects),
          months_until_placement: months,
          target_role: roleId,
        },
      });
      setResult({ data: data.scenario_a_result, disclaimer: data.disclaimer, months, roleTitle, weeks, hours, totalHours });
    } catch (e) {
      setResult(null);
      setError(e.message || "The simulation failed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  const r = result?.data;

  return (
    <main className="whatif-page">
      <style>{`
        .whatif-page {
          max-width: 1050px;
          margin: auto;
          padding: 30px 22px;
          font-family: Inter, system-ui, sans-serif;
          color: var(--text-primary, #20213a);
        }
        .whatif-hero {
          padding: 30px;
          border-radius: 22px;
          color: white;
          background: var(--grad-hero);
          margin-bottom: 24px;
        }
        .whatif-hero h1 { margin: 12px 0; font-size: 32px; }
        .whatif-hero p { line-height: 1.7; margin-bottom: 0; }
        .whatif-card {
          padding: 24px;
          border: 1px solid var(--border-color, #e5e7eb);
          border-radius: 18px;
          background: var(--card-bg, #fff);
          margin-bottom: 20px;
        }
        .whatif-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
          gap: 18px;
          margin: 22px 0;
        }
        .whatif-field label {
          display: block;
          font-size: 14px;
          font-weight: 600;
          margin-bottom: 8px;
        }
        .whatif-field input, .whatif-field select {
          width: 100%;
          box-sizing: border-box;
          padding: 12px;
          border-radius: 10px;
          border: 1px solid var(--border-color, #d1d5db);
          background: var(--input-bg, #fff);
          color: var(--text-primary, #20213a);
          font-size: 14px;
        }
        .whatif-button {
          border: 0;
          border-radius: 10px;
          padding: 13px 20px;
          color: white;
          background: #6a4ff2;
          font-weight: 700;
          cursor: pointer;
        }
        .whatif-stat {
          padding: 20px;
          border-radius: 14px;
          background: var(--upload-bg, #f5f3ff);
        }
        .whatif-stat strong {
          display: block;
          font-size: 27px;
          color: #7c63ff;
          margin-bottom: 8px;
        }
        .whatif-muted {
          color: var(--text-secondary, #6b7280);
          line-height: 1.7;
          font-size: 14px;
        }
      
        .whatif-error { color: #b91c1c; margin-top: 14px; font-size: 14px; }
        .whatif-list { line-height: 1.8; padding-left: 20px; margin: 6px 0 14px; }
`}</style>

      <section className="whatif-hero">
        <div style={{ fontSize: 12, letterSpacing: 1.5, fontWeight: 700 }}>
          SKILLFORAGE AI · CAREER SIMULATOR
        </div>
        <h1>What If? 🚀</h1>
        <p>
          Explore how your learning time and target skills could shape
          your career preparation. Projections use the skills you have already
          evidenced in SkillForage.
        </p>
      </section>

      <form className="whatif-card" onSubmit={simulate}>
        <h2>Design your future scenario</h2>
        <p className="whatif-muted">
          Change the options below to estimate your learning commitment and skill coverage.
        </p>

        <div className="whatif-grid">
          <div className="whatif-field">
            <label htmlFor="targetRole">Target career</label>
            <select id="targetRole" value={roleId} onChange={(e) => { setRoleId(e.target.value); invalidate(); }} disabled={!roles.length}>
              {roles.map((role) => (
                <option key={role.id} value={role.id}>{role.title}</option>
              ))}
            </select>
          </div>

          <div className="whatif-field">
            <label htmlFor="hours">Learning hours per day</label>
            <select id="hours" value={hours} onChange={(e) => { setHours(e.target.value); invalidate(); }}>
              <option value="0.5">30 minutes</option>
              <option value="1">1 hour</option>
              <option value="2">2 hours</option>
              <option value="3">3 hours</option>
              <option value="4">4 hours</option>
            </select>
          </div>

          <div className="whatif-field">
            <label htmlFor="weeks">Plan duration</label>
            <select id="weeks" value={weeks} onChange={(e) => { setWeeks(e.target.value); invalidate(); }}>
              <option value="2">2 weeks</option>
              <option value="4">4 weeks</option>
              <option value="8">8 weeks</option>
              <option value="12">12 weeks</option>
              <option value="16">16 weeks</option>
            </select>
          </div>

          <div className="whatif-field">
            <label htmlFor="projects">Projects you will complete</label>
            <select id="projects" value={projects} onChange={(e) => { setProjects(e.target.value); invalidate(); }}>
              {[0, 1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </div>

          <div className="whatif-field">
            <label htmlFor="skills">Skills you want to learn</label>
            <input id="skills" value={skills} onChange={(e) => { setSkills(e.target.value); invalidate(); }} placeholder="e.g. SQL, Python, DSA" />
          </div>
        </div>

        <button className="whatif-button" type="submit" disabled={loading || !roles.length}>
          {loading ? "Simulating…" : "Simulate My Plan →"}
        </button>
        {rolesError && <p className="whatif-error" role="alert">{rolesError}</p>}
        {error && <p className="whatif-error" role="alert">{error}</p>}
      </form>

      {result && r && (
        <section className="whatif-card" aria-live="polite">
          <h2>Your learning scenario 📊</h2>
          <p className="whatif-muted">{result.disclaimer}</p>

          <div className="whatif-grid">
            <div className="whatif-stat">
              <strong>{result.totalHours}</strong>
              Planned learning hours ({result.hours} hr/day × {result.weeks} weeks)
            </div>
            <div className="whatif-stat">
              <strong>{r.projected_skill_coverage_pct}%</strong>
              Projected skill coverage for {result.roleTitle}
            </div>
            <div className="whatif-stat">
              <strong>{r.projected_readiness_pct}%</strong>
              Projected readiness (estimate)
            </div>
          </div>

          <h3>Milestones</h3>
          <p className="whatif-muted">
            The projection rounds your plan to {result.months} month{result.months === 1 ? "" : "s"}, so milestone hours are approximate.
          </p>
          <ol className="whatif-list">
            {r.milestone_timeline.map((m, i) => (
              <li key={i}>Month {m.month}: {m.focus} (~{m.expected_hours} hrs)</li>
            ))}
          </ol>

          {r.key_advantages.length > 0 && (
            <>
              <h3>Advantages</h3>
              <ul className="whatif-list">{r.key_advantages.map((a, i) => <li key={i}>{a}</li>)}</ul>
            </>
          )}
          {r.tradeoffs_and_risks.length > 0 && (
            <>
              <h3>Trade-offs and risks</h3>
              <ul className="whatif-list">{r.tradeoffs_and_risks.map((a, i) => <li key={i}>{a}</li>)}</ul>
            </>
          )}
        </section>
      )}
    </main>
  );
}
