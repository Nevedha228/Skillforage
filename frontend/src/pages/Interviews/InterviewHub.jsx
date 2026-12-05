import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import { EmptyState, ErrorMessage, LoadingState, PageHeader } from "../../components/CommonComponents";
import Icon from "../../components/Icon";

export default function InterviewHub() {
  const [form, setForm] = useState({ target_role: "sde", interview_type: "technical", difficulty: "Intermediate" });
  const [session, setSession] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [startedAt, setStartedAt] = useState(null);

  useEffect(() => {
    api.interviews.history().then(setHistory).catch(() => setHistory([]));
  }, [result]);

  async function start() {
    setError("");
    try {
      const data = await api.interviews.start(form);
      setSession(data);
      setResult(null);
      setAnswers({});
      setStartedAt(Date.now());
    } catch (e) {
      setError(e.message);
    }
  }

  async function submit() {
    const payload = {
      target_role: session.target_role,
      interview_type: session.interview_type,
      difficulty: session.difficulty,
      time_taken_seconds: Math.floor((Date.now() - startedAt) / 1000),
      answers: session.questions.map((q) => ({
        question_id: q.id,
        question: q.question,
        answer_text: answers[q.id] || "",
      })),
    };
    const data = await api.interviews.submit(payload);
    setResult(data);
    setSession(null);
  }

  const chart = (history || []).map((h) => ({
    name: new Date(h.created_at).toLocaleDateString(),
    score: h.total_percentage,
  }));

  return (
    <div>
      <PageHeader
        title="Interview hub"
        subtitle="Rubric scoring uses transparent keyword/coverage heuristics. Results do not predict real interview outcomes. No camera or microphone is required."
        breadcrumbs="Practice / Interviews"
      />
      {error && <ErrorMessage message={error} />}

      {/* Standout AI Recruiter Banner */}
      <div
        className="card"
        style={{
          padding: "1.5rem",
          marginBottom: "1.5rem",
          background: "var(--grad-hero)",
          color: "#ffffff",
          border: "none",
          borderRadius: "22px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "1rem",
          boxShadow: "0 12px 30px rgba(79, 70, 229, 0.3)",
          position: "relative",
          overflow: "hidden"
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
          <div
            style={{
              width: 52,
              height: 52,
              borderRadius: "16px",
              background: "rgba(255, 255, 255, 0.2)",
              backdropFilter: "blur(8px)",
              color: "#fff",
              display: "grid",
              placeItems: "center",
              fontSize: 26,
              boxShadow: "0 4px 14px rgba(0, 0, 0, 0.15)"
            }}
          >
            <Icon name="bot" size={28} />
          </div>
          <div>
            <div style={{ fontSize: "0.75rem", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", color: "#d2c8ff" }}>
              ✨ Recommended Practice Partner
            </div>
            <h3 style={{ margin: "2px 0 4px 0", fontSize: "1.2rem", fontWeight: 800, color: "#ffffff" }}>
              Experience the Interactive AI Recruiter
            </h3>
            <p style={{ margin: 0, fontSize: "0.88rem", color: "#e8e3ff", maxWidth: 620, lineHeight: 1.4 }}>
              Step beyond static Q&A. Practice realistic, multi-turn interviews across 6 recruitment modes (HR, Tech, Project, Resume, Job-Specific, Screening) with voice input & instant micro-coaching!
            </p>
          </div>
        </div>
        <Link
          to="/recruiter"
          className="btn"
          style={{
            background: "#ffffff",
            color: "#563fd4",
            fontWeight: 800,
            padding: "0.75rem 1.4rem",
            borderRadius: "12px",
            textDecoration: "none",
            boxShadow: "0 4px 14px rgba(0, 0, 0, 0.12)",
            transition: "all 0.2s ease"
          }}
        >
          Launch AI Recruiter ➔
        </Link>
      </div>
      {!session && (
        <div className="card" style={{ padding: 24, marginBottom: 16 }}>
          <div style={{ textAlign: "center", marginBottom: 20 }}>
            <span className="icon-tile tone-violet" style={{ margin: "0 auto 12px", width: 56, height: 56, borderRadius: 18 }}><Icon name="interview" size={28} /></span>
            <h3 style={{ fontSize: 18 }}>Ready for your next interview?</h3>
            <p style={{ fontSize: 13.5, color: "var(--neutral-500)" }}>Practice, improve and get rubric-based feedback.</p>
          </div>
          <div className="grid-3">
            <input className="form-control" value={form.target_role} onChange={(e) => setForm({ ...form, target_role: e.target.value })} placeholder="Role id e.g. sde" />
            <select className="form-select" value={form.interview_type} onChange={(e) => setForm({ ...form, interview_type: e.target.value })}>
              {["technical", "behavioral", "sql", "programming", "project", "hr"].map((t) => <option key={t}>{t}</option>)}
            </select>
            <select className="form-select" value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
              <option>Beginner</option>
              <option>Intermediate</option>
              <option>Advanced</option>
            </select>
          </div>
          <button className="btn btn-primary btn-block" style={{ marginTop: 16 }} onClick={start}>Start timed session</button>
        </div>
      )}
      {session && (
        <div className="card" style={{ padding: 16 }}>
          <p>{session.disclaimer}</p>
          {session.questions.map((q) => (
            <div key={q.id} style={{ marginTop: 16 }}>
              <strong>{q.question}</strong>
              <textarea className="form-textarea" rows={4} value={answers[q.id] || ""} onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })} />
            </div>
          ))}
          <button className="btn btn-primary" style={{ marginTop: 12 }} onClick={submit}>Submit for rubric scoring</button>
        </div>
      )}
      {result && (
        <div className="card" style={{ padding: 16, marginTop: 16 }}>
          <h3>{result.rubric_scores.total_percentage}%</h3>
          <p>Scoring method: {result.feedback.llm_status === "ai_evaluated" ? "AI model evaluation" : "built-in text rubric (word count, structure and keyword checks). It is not an AI model, does not verify technical correctness, and does not assess your voice."}</p>
          <p>{result.disclaimer}</p>
          {Object.entries(result.rubric_scores).map(([k, v]) => k !== "total_percentage" && <div key={k}>{k}: {v}</div>)}
        </div>
      )}
      <div className="card" style={{ padding: 16, height: 240, marginTop: 16 }}>
        <h3 className="card-title">Readiness trend</h3>
        {chart.length === 0 ? <EmptyState title="No sessions yet" description="Complete a mock interview to plot trend." /> : (
          <ResponsiveContainer>
            <LineChart data={chart}>
              <XAxis dataKey="name" />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Line dataKey="score" stroke="#6a4ff2" strokeWidth={3} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
