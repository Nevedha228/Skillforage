import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { ErrorMessage, LoadingState, PageHeader, ProgressBar, ProgressRing } from "../../components/CommonComponents";
import Icon from "../../components/Icon";

export default function SkillAssessment() {
  const [searchParams] = useSearchParams();
  const [meta, setMeta] = useState({ categories: [], difficulties: [] });
  const [category, setCategory] = useState(searchParams.get("category") || "Python");
  const [difficulty, setDifficulty] = useState(searchParams.get("difficulty") || "Advanced");
  const [session, setSession] = useState(null);
  const [answers, setAnswers] = useState({});
  const [startedAt, setStartedAt] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [remaining, setRemaining] = useState(null);
  const [progress, setProgress] = useState(null);

  useEffect(() => {
    api.assessments.getCategories().then((data) => {
      setMeta(data);
      const requested = searchParams.get("category");
      if (requested && data.categories?.includes(requested)) setCategory(requested);
      else if (requested) setCategory(data.categories?.includes(requested) ? requested : "Problem Solving");
      const requestedDifficulty = searchParams.get("difficulty");
      if (requestedDifficulty && data.difficulties?.includes(requestedDifficulty)) setDifficulty(requestedDifficulty);
    }).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    api.assessments.history().then(setProgress).catch(() => setProgress(null));
  }, [result]);

  useEffect(() => {
    if (!session || !startedAt) return undefined;
    const timer = setInterval(() => {
      const elapsed = Math.floor((Date.now() - startedAt) / 1000);
      setRemaining(Math.max(0, session.time_limit_seconds - elapsed));
    }, 500);
    return () => clearInterval(timer);
  }, [session, startedAt]);

  async function start() {
    setError("");
    setResult(null);
    setLoading(true);
    try {
      const data = await api.assessments.start(category, difficulty);
      setSession(data);
      setAnswers({});
      setStartedAt(Date.now());
      setRemaining(data.time_limit_seconds);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function submit() {
    const timeTaken = Math.floor((Date.now() - startedAt) / 1000);
    const payload = {
      category: session.category,
      difficulty: session.difficulty,
      time_taken_seconds: timeTaken,
      answers: session.questions.map((q) => ({
        question_id: q.id,
        selected_answer: answers[q.id] || "",
      })),
    };
    setLoading(true);
    try {
      const data = await api.assessments.submit(payload);
      const history = JSON.parse(localStorage.getItem("skillforge.skillEvidence") || "{}");
      history[data.category] = { percentage: data.percentage, proficiency: data.proficiency_level, difficulty: data.difficulty, assessedAt: new Date().toISOString(), weakTopics: data.weak_topics || [] };
      localStorage.setItem("skillforge.skillEvidence", JSON.stringify(history));
      const roadmapTaskId = searchParams.get("roadmapTaskId");
      if (roadmapTaskId && Number(data.percentage) >= 70) {
        try {
          await api.roadmaps.completeTask({ task_id: roadmapTaskId });
          data.roadmapGateMessage = "Assessment passed (70% or higher). The roadmap task has been marked complete.";
        } catch (completionError) { data.roadmapGateMessage = `Assessment passed, but the roadmap task could not be updated: ${completionError.message}`; }
      } else if (roadmapTaskId) {
        data.roadmapGateMessage = "You need at least 70% to complete this roadmap topic. Review the weak topics and try a new assessment.";
      }
      setResult(data);
      setSession(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Skill assessments"
        subtitle="Scoring happens only on the backend. Timed mode is optional and recorded."
        breadcrumbs="Prepare / Assessments"
              />

      <div className="split">
        <div>
      {!session && !result && (
        <div className="card" style={{ padding: 24 }}>
          <p className="form-label">Choose a category</p>
          <div className="grid-3" style={{ marginBottom: 18 }}>
            {(meta.categories || []).map((c) => (
              <button key={c} type="button" onClick={() => setCategory(c)} aria-pressed={category === c}
                className="card card-hover" style={{ padding: 16, textAlign: "left", cursor: "pointer", display: "flex", gap: 12, alignItems: "center", ...(category === c ? { borderColor: "var(--primary-500)", boxShadow: "0 0 0 3px rgba(124,99,255,.22)" } : {}) }}>
                <span className="icon-tile sm"><Icon name="assessment" size={18} /></span>
                <strong style={{ fontSize: 14, color: "var(--neutral-900)" }}>{c}</strong>
              </button>
            ))}
          </div>
          <p className="form-label">Difficulty</p>
          <div className="tabs" style={{ marginBottom: 20 }}>
            {(meta.difficulties || []).map((d) => (
              <button key={d} type="button" className={`tab${difficulty === d ? " is-on" : ""}`} onClick={() => setDifficulty(d)}>{d}</button>
            ))}
          </div>
          {error && <ErrorMessage message={error} />}
          <div><button className="btn btn-primary" onClick={start} disabled={loading}>Start {category} test</button></div>
        </div>
      )}

      {loading && <LoadingState />}

      {session && (
        <div className="card" style={{ padding: 24 }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
            <strong>{session.category} · {session.difficulty}</strong>
            <span className="badge badge-warning">Time left: {remaining}s</span>
          </div>
          <ProgressBar percentage={(Object.keys(answers).length / session.total_questions) * 100} />
          {session.questions.map((q, idx) => (
            <div key={q.id} style={{ marginTop: 20 }}>
              <p style={{ fontWeight: 600 }}>{idx + 1}. {q.question_text}</p>
              <p style={{ fontSize: 12, color: "var(--neutral-500)" }}>{q.topic_tag} · {q.question_type}</p>
              {q.code_starter && <pre style={{ background: "var(--neutral-100)", padding: 12, borderRadius: 8 }}>{q.code_starter}</pre>}
              {(q.options || []).map((opt) => (
                <label key={opt} style={{ display: "block", fontSize: 14, marginTop: 6 }}>
                  <input type="radio" name={`q-${q.id}`} checked={answers[q.id] === opt} onChange={() => setAnswers({ ...answers, [q.id]: opt })} /> {opt}
                </label>
              ))}
              {(!q.options || q.options.length === 0) && (
                <textarea className="form-textarea" rows={4} value={answers[q.id] || ""} onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })} />
              )}
            </div>
          ))}
          <button className="btn btn-primary" style={{ marginTop: 20 }} onClick={submit}>Submit for scoring</button>
        </div>
      )}

      {result && (
        <div className="card" style={{ padding: 24 }}>
          <h3>{result.percentage}% · {result.proficiency_level}</h3>
          <p>Score {result.score}/{result.max_score} in {result.time_taken_seconds}s. Evidence status: {result.verification_status}.</p>
          {result.roadmapGateMessage && <div className={`alert ${Number(result.percentage) >= 70 ? "alert-success" : "alert-warning"}`}>{result.roadmapGateMessage}</div>}
          <p style={{ fontSize: 13 }}><strong>Weak topics:</strong> {(result.weak_topics || []).join(", ") || "None flagged"}</p>
          <ul>{(result.recommendations || []).map((r) => <li key={r} style={{ fontSize: 13 }}>{r}</li>)}</ul>
          {(result.review || []).map((item) => (
            <div key={item.question_id} className="alert" style={{ background: item.is_correct ? "var(--success-50)" : "var(--danger-50)", marginTop: 8 }}>
              <div>
                <strong>{item.question_text}</strong>
                <div>Your answer: {item.selected_answer || "(blank)"}</div>
                <div>Correct: {item.correct_answer}</div>
                <div style={{ fontSize: 13 }}>{item.explanation}</div>
              </div>
            </div>
          ))}
          <button className="btn btn-secondary" onClick={() => setResult(null)}>Take another</button>
        </div>
      )}
        </div>
        <aside className="card" style={{ padding: 22, position: "sticky", top: 88 }}>
          <h3 style={{ fontSize: 15, marginBottom: 14 }}>Your Progress</h3>
          <div style={{ display: "flex", justifyContent: "center", marginBottom: 16 }}>
            <ProgressRing value={progress?.average_percentage || 0} size={130} stroke={12} sub="Avg score" />
          </div>
          <div className="bar-row" style={{ gridTemplateColumns: "1fr auto" }}><span>Total tests</span><span className="val">{progress?.total_taken ?? 0}</span></div>
          <div className="bar-row" style={{ gridTemplateColumns: "1fr auto" }}><span>Best score</span><span className="val">{progress?.best_percentage ?? 0}%</span></div>
          <Link className="btn btn-secondary btn-sm btn-block" style={{ marginTop: 12 }} to="/assessment-history">View history</Link>
        </aside>
      </div>
    </div>
  );
}
