import { useMemo, useState } from "react";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { Link } from "react-router-dom";
import { ErrorMessage, LoadingState, PageHeader, ProgressBar } from "../../components/CommonComponents";
import Icon from "../../components/Icon";
import NeonStudent from "../../components/NeonStudent";

const INTERESTS = ["Data & Analytics", "Business Strategy", "Visualization", "Statistics", "AI / ML", "Mathematics", "Research", "Software Engineering", "Problem Solving", "Web Development", "Design", "Cloud & Infrastructure", "Security", "Product"];
const ACTIVITIES = ["Building dashboards", "Querying databases", "Writing APIs", "Designing UIs", "Training models", "Automating deployments", "Writing tests", "Solving puzzles"];
const SKILLS = ["Python", "SQL", "Excel", "Java", "JavaScript", "React", "DSA", "OOP", "Git", "Linux", "Statistics", "HTML", "CSS"];

function Chip({ label, selected, onClick }) {
  return (
    <button type="button" onClick={onClick} aria-pressed={selected} className={`chip${selected ? " is-on" : ""}`}>
      {label}
    </button>
  );
}

const TONES = ["violet", "blue", "cyan", "pink", "green", "orange"];

export default function CareerDiscovery() {
  const { refreshUser } = useAuth();
  const [form, setForm] = useState({
    interests: [],
    activities: [],
    known_skills: [],
    favorite_subjects: ["Mathematics"],
    problem_solving_style: "analytical",
    career_goals: "high_growth",
    work_style: "flexible",
    confidence_level: 3,
    learning_style: "practical",
  });
  const [result, setResult] = useState(null);
  const [compare, setCompare] = useState([]);
  const [compareData, setCompareData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState("");
  const [roleDetails, setRoleDetails] = useState(null);
  const [assessingSkill, setAssessingSkill] = useState("");
  const [assessmentSession, setAssessmentSession] = useState(null);
  const [assessmentAnswers, setAssessmentAnswers] = useState({});
  const [assessmentStartedAt, setAssessmentStartedAt] = useState(null);
  const [assessmentBusy, setAssessmentBusy] = useState(false);
  const [assessmentFeedback, setAssessmentFeedback] = useState("");
  const [skillEvidence, setSkillEvidence] = useState(() => { try { return JSON.parse(localStorage.getItem("skillforge.skillEvidence") || "{}"); } catch { return {}; } });

  function toggle(field, value) {
    setForm((prev) => {
      const set = new Set(prev[field]);
      if (set.has(value)) set.delete(value);
      else set.add(value);
      return { ...prev, [field]: [...set] };
    });
  }

  const SKILL_CATEGORY = {
    Python: "Python", SQL: "SQL", DSA: "DSA", DBMS: "DBMS", OOP: "OOP", Java: "OOP",
    JavaScript: "Web", React: "Web", HTML: "Web", CSS: "Web",
    Excel: "Statistics/Data Analysis", Statistics: "Statistics/Data Analysis",
    Git: "Problem Solving", Linux: "Problem Solving",
  };

  async function beginSkillAssessment(skill) {
    const category = SKILL_CATEGORY[skill] || "Problem Solving";
    setAssessingSkill(skill); setAssessmentFeedback(""); setAssessmentAnswers({}); setAssessmentSession(null); setAssessmentBusy(true);
    try {
      let data;
      try { data = await api.assessments.start(category, "Advanced"); }
      catch (advancedError) {
        try { data = await api.assessments.start(category, "Intermediate"); }
        catch { throw advancedError; }
      }
      setAssessmentSession(data); setAssessmentStartedAt(Date.now());
      if (data.difficulty !== "Advanced") setAssessmentFeedback(`No Advanced question set is available for ${category}; using the strongest available fallback: ${data.difficulty}.`);
    } catch (e) { setAssessmentFeedback(e.message || `No assessment questions are available for ${skill} yet. Check the assessment question bank.`); }
    finally { setAssessmentBusy(false); }
  }

  async function submitInlineSkillAssessment() {
    if (!assessmentSession) return;
    setAssessmentBusy(true); setAssessmentFeedback("");
    try {
      const result = await api.assessments.submit({
        category: assessmentSession.category, difficulty: assessmentSession.difficulty,
        time_taken_seconds: Math.floor((Date.now() - assessmentStartedAt) / 1000),
        answers: assessmentSession.questions.map((q) => ({ question_id: q.id, selected_answer: assessmentAnswers[q.id] || "" })),
      });
      const evidence = { ...skillEvidence, [assessingSkill]: { percentage: result.percentage, proficiency: result.proficiency_level, difficulty: result.difficulty, category: result.category, assessedAt: new Date().toISOString(), weakTopics: result.weak_topics || [] } };
      setSkillEvidence(evidence); localStorage.setItem("skillforge.skillEvidence", JSON.stringify(evidence));
      setAssessmentFeedback(`${assessingSkill}: ${result.percentage}% — ${result.proficiency_level}. ${Number(result.percentage) >= 70 ? "Assessment passed; this skill can be included in your career match." : "This score suggests you should strengthen the weak topics before relying on this skill."}`);
      setAssessmentSession(null);
    } catch (e) { setAssessmentFeedback(e.message || "Assessment could not be scored."); }
    finally { setAssessmentBusy(false); }
  }

  async function runMatch(e) {
    e.preventDefault();
    setError("");
    const notAssessed = form.known_skills.filter((skill) => !skillEvidence[skill]);
    if (notAssessed.length) {
      setError(`Complete an advanced assessment for each selected skill before calculating career matches: ${notAssessed.join(", ")}.`);
      return;
    }
    setLoading(true);
    try {
      const data = await api.careers.match(form);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function saveTarget(roleId) {
    setSaving(roleId);
    try {
      const selectedRole = top.find((role) => role.id === roleId) || roleDetails;
      await api.careers.setTarget({ role_id: roleId });
      if (selectedRole) {
        localStorage.setItem("skillforge.targetRole", JSON.stringify({
          id: selectedRole.id, title: selectedRole.title, description: selectedRole.description || selectedRole.explanation?.summary || "",
          requiredSkills: Object.keys(selectedRole.required_skills || {}), learningPriorities: selectedRole.learning_priorities || [],
          responsibilities: selectedRole.responsibilities || [], selectedAt: new Date().toISOString()
        }));
      }
      await refreshUser();
      window.dispatchEvent(new Event("skillforge:journey-refresh"));
      setRoleDetails(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving("");
    }
  }

  async function runCompare() {
    if (compare.length < 2) return;
    const data = await api.careers.compare({ role_ids: compare });
    setCompareData(data);
  }

  const top = useMemo(() => result?.recommended_roles?.slice(0, 6) || [], [result]);

  return (
    <div>
      <PageHeader
        title="Career Discovery"
        subtitle="Explore careers, skills and growth opportunities based on your interests and strengths. Scores are heuristic planning guides, not a validated psychological assessment."
        breadcrumbs="Prepare / Careers"
      />
      <div className="split">
        <div>
          <form onSubmit={runMatch} className="card" style={{ padding: 24, marginBottom: 24 }}>
            <p className="form-label">Interests</p>
            {INTERESTS.map((i) => <Chip key={i} label={i} selected={form.interests.includes(i)} onClick={() => toggle("interests", i)} />)}
            <p className="form-label" style={{ marginTop: 18 }}>Activities you enjoy</p>
            {ACTIVITIES.map((i) => <Chip key={i} label={i} selected={form.activities.includes(i)} onClick={() => toggle("activities", i)} />)}
            <p className="form-label" style={{ marginTop: 18 }}>Skills you already have</p>
            {SKILLS.map((i) => <Chip key={i} label={i} selected={form.known_skills.includes(i)} onClick={() => toggle("known_skills", i)} />)}
            {form.known_skills.length > 0 && (
              <div style={{ marginTop: 14, padding: 14, borderRadius: 12, border: "1px solid var(--border-color, #e5e7eb)" }}>
                <strong style={{ fontSize: 13 }}>Verify your selected skills before matching</strong>
                <p style={{ fontSize: 12, color: "var(--neutral-600)", margin: "6px 0 10px" }}>Advanced questions are scored by the assessment service. Some skills share a related question bank (for example, Java uses OOP and React uses Web).</p>
                <div style={{ display: "grid", gap: 8 }}>
                  {form.known_skills.map((skill) => { const evidence = skillEvidence[skill]; return <div key={skill} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, fontSize: 13 }}><span>{skill} {evidence ? <span className="badge badge-success">{evidence.percentage}% · {evidence.proficiency}</span> : <span className="badge badge-warning">Not assessed</span>}</span><button type="button" className="btn btn-sm btn-secondary" onClick={() => beginSkillAssessment(skill)} disabled={assessmentBusy}>{evidence ? "Retake assessment" : "Take assessment"}</button></div>; })}
                </div>
              </div>
            )}
            <div className="grid-2" style={{ marginTop: 18 }}>
              <div className="form-group">
                <label className="form-label">Problem-solving style</label>
                <select className="form-select" value={form.problem_solving_style} onChange={(e) => setForm({ ...form, problem_solving_style: e.target.value })}>
                  <option value="analytical">Analytical</option><option value="creative">Creative</option>
                  <option value="systematic">Systematic</option><option value="collaborative">Collaborative</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Goal</label>
                <select className="form-select" value={form.career_goals} onChange={(e) => setForm({ ...form, career_goals: e.target.value })}>
                  <option value="high_growth">High growth</option><option value="research">Research</option>
                  <option value="entrepreneurship">Entrepreneurship</option><option value="stable">Stable</option>
                </select>
              </div>
            </div>
            {error && <ErrorMessage message={error} />}
            <button className="btn btn-primary" type="submit" disabled={loading}><Icon name="sparkle" size={16} /> {loading ? "Matching..." : "Calculate matches"}</button>
          </form>

          {loading && <LoadingState message="Scoring 13 roles..." />}

          {result && (
            <>
              <div className="alert alert-info">{result.disclaimer}</div>
              <h2 style={{ fontSize: 18, margin: "8px 0 14px" }}>Your top matches</h2>
              <div className="grid-2">
                {top.map((role, idx) => (
                  <div key={role.id} className="card card-hover" style={{ padding: 20, display: "flex", flexDirection: "column" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                      <span className={`icon-tile tone-${TONES[idx % TONES.length]}`}><Icon name="briefcase" size={22} /></span>
                      <h3 style={{ flex: 1, fontSize: 16 }}>{role.title}</h3>
                      <span className={`badge ${role.match_score >= 70 ? "badge-success" : "badge-primary"}`}>{role.match_score}% match</span>
                    </div>
                    <ProgressBar percentage={role.match_score} height={6} />
                    <p style={{ fontSize: 13, color: "var(--neutral-600)", margin: "12px 0" }}>{role.explanation.summary}</p>
                    <div style={{ fontSize: 12.5, color: "var(--neutral-600)", display: "grid", gap: 4, flex: 1 }}>
                      <p><strong>Matching interests:</strong> {role.explanation.matching_interests.join(", ") || "None"}</p>
                      <p><strong>Strengths:</strong> {role.explanation.strengths.join(", ") || "None yet"}</p>
                      <p><strong>Missing skills:</strong> {role.explanation.missing_skills.slice(0, 6).join(", ")}</p>
                      <p><strong>Learn next:</strong> {role.learning_priorities.slice(0, 2).join(" · ")}</p>
                    </div>
                    <div style={{ display: "flex", gap: 8, marginTop: 14 }}>
                      <button className="btn btn-primary btn-sm" onClick={() => setRoleDetails(role)}>View role details</button>
                      <button className="btn btn-secondary btn-sm" onClick={() => setCompare((c) => c.includes(role.id) ? c.filter((x) => x !== role.id) : [...c, role.id])}>
                        {compare.includes(role.id) ? "Selected" : "Compare"}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
              {compare.length >= 2 && (
                <div style={{ marginTop: 16 }}><button className="btn btn-outline" onClick={runCompare}>Compare selected roles</button></div>
              )}
              {compareData && (
                <div className="grid-2" style={{ marginTop: 16 }}>
                  {compareData.compared_roles.map((r) => (
                    <div key={r.id} className="card" style={{ padding: 18 }}>
                      <h4>{r.title}</h4>
                      <p style={{ fontSize: 13, margin: "6px 0" }}>{r.description}</p>
                      <p style={{ fontSize: 12.5 }}><strong>Skills:</strong> {Object.keys(r.required_skills || {}).join(", ")}</p>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>

        <aside className="promo-card">
          <NeonStudent className="art" showNotes={false} />
          <h3>Your future is built by the skills you develop today.</h3>
          <p>Pick a target role, then follow a roadmap built around the skills it asks for.</p>
          <Link to="/roadmap" className="btn btn-sm">Explore Roadmap</Link>
        </aside>
      </div>

      {assessingSkill && (
        <div role="dialog" aria-modal="true" aria-label={`${assessingSkill} skill assessment`} onClick={(e) => { if (e.target === e.currentTarget && !assessmentBusy) { setAssessingSkill(""); setAssessmentSession(null); } }} style={{ position: "fixed", inset: 0, zIndex: 1100, background: "rgba(15, 18, 40, .65)", display: "grid", placeItems: "center", padding: 18 }}>
          <section className="card" style={{ width: "min(780px, 100%)", maxHeight: "86vh", overflow: "auto", padding: 24 }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}><div><span className="badge badge-primary">Advanced assessment</span><h2 style={{ margin: "10px 0" }}>Evaluate {assessingSkill}</h2></div><button className="btn btn-secondary btn-sm" onClick={() => { setAssessingSkill(""); setAssessmentSession(null); }} disabled={assessmentBusy}>Close</button></div>
            {assessmentBusy && !assessmentSession && <p>Preparing assessment and scoring service…</p>}
            {assessmentFeedback && <div className="alert alert-info">{assessmentFeedback}</div>}
            {assessmentSession && <><p style={{ fontSize: 13, color: "var(--neutral-600)" }}>Question bank: {assessmentSession.category} · {assessmentSession.total_questions} questions. Answer honestly; this evidence informs your career match.</p>
              {assessmentSession.questions.map((q, index) => <div key={q.id} style={{ padding: "14px 0", borderBottom: "1px solid var(--neutral-100)" }}><strong>{index + 1}. {q.question_text}</strong><p style={{ fontSize: 12, color: "var(--neutral-500)" }}>{q.topic_tag} · {q.question_type}</p>{q.code_starter && <pre style={{ whiteSpace: "pre-wrap", background: "var(--neutral-100)", padding: 10, borderRadius: 8 }}>{q.code_starter}</pre>}{(q.options || []).length ? q.options.map((option) => <label key={option} style={{ display: "block", marginTop: 7, fontSize: 13 }}><input type="radio" name={`career-${q.id}`} checked={assessmentAnswers[q.id] === option} onChange={() => setAssessmentAnswers((prev) => ({ ...prev, [q.id]: option }))} /> {option}</label>) : <textarea className="form-textarea" rows={3} value={assessmentAnswers[q.id] || ""} onChange={(e) => setAssessmentAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))} />}</div>)}
              <button className="btn btn-primary" style={{ marginTop: 16 }} onClick={submitInlineSkillAssessment} disabled={assessmentBusy}>{assessmentBusy ? "Scoring…" : "Submit and evaluate skill"}</button></>}
            {assessmentFeedback && !assessmentSession && <button className="btn btn-primary" onClick={() => { setAssessingSkill(""); setAssessmentFeedback(""); }}>Return to career discovery</button>}
          </section>
        </div>
      )}

      {roleDetails && (
        <div role="dialog" aria-modal="true" aria-label={`${roleDetails.title} role details`} onClick={(e) => { if (e.target === e.currentTarget) setRoleDetails(null); }} style={{ position: "fixed", inset: 0, zIndex: 1000, background: "rgba(15, 18, 40, .62)", display: "grid", placeItems: "center", padding: 18 }}>
          <section className="card" style={{ width: "min(760px, 100%)", maxHeight: "85vh", overflow: "auto", padding: 26 }}>
            <div style={{ display: "flex", alignItems: "start", justifyContent: "space-between", gap: 12 }}>
              <div><span className="badge badge-primary">{roleDetails.match_score ?? "—"}% match</span><h2 style={{ margin: "12px 0 8px" }}>{roleDetails.title}</h2></div>
              <button className="btn btn-secondary btn-sm" onClick={() => setRoleDetails(null)}>Close</button>
            </div>
            <p style={{ lineHeight: 1.7 }}>{roleDetails.description || roleDetails.explanation?.summary || "This role combines the skills listed below with practical project and problem-solving experience."}</p>
            <h3>What you will do</h3><ul>{(roleDetails.responsibilities || []).length ? roleDetails.responsibilities.map((x, i) => <li key={i}>{x}</li>) : <li>Build and maintain role-specific solutions, analyze problems, and communicate technical decisions.</li>}</ul>
            <h3>Skills to develop</h3><div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>{Object.keys(roleDetails.required_skills || {}).map((skill) => <span key={skill} className="badge badge-neutral">{skill}</span>)}{!(Object.keys(roleDetails.required_skills || {}).length) && (roleDetails.learning_priorities || []).map((skill) => <span key={skill} className="badge badge-neutral">{skill}</span>)}</div>
            <h3 style={{ marginTop: 18 }}>Suggested learning path</h3><ol>{(roleDetails.learning_priorities || []).map((item, i) => <li key={i} style={{ marginBottom: 6 }}>{item}</li>)}</ol>
            <div className="alert alert-info" style={{ marginTop: 16 }}>Setting this target will personalize your roadmap, projects, assessments, learning suggestions, and emergency preparation around this role.</div>
            <button className="btn btn-primary" disabled={saving === roleDetails.id} onClick={() => saveTarget(roleDetails.id)}>{saving === roleDetails.id ? "Saving target..." : "I understand — set as target"}</button>
          </section>
        </div>
      )}
    </div>
  );
}
