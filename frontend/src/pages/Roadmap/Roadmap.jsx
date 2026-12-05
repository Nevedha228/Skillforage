import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import { EmptyState, ErrorMessage, LoadingState, PageHeader, ProgressBar } from "../../components/CommonComponents";

export default function Roadmap() {
  const navigate = useNavigate();
  const [targetRole, setTargetRole] = useState(null);
  const [myProjects, setMyProjects] = useState([]);
  const [roadmap, setRoadmap] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [weekly, setWeekly] = useState(10);

  function load() {
    setLoading(true);
    api.roadmaps
      .getCurrent()
      .then(setRoadmap)
      .catch((e) => {
        if (e.status === 404) setRoadmap(null);
        else setError(e.message);
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    try { setTargetRole(JSON.parse(localStorage.getItem("skillforge.targetRole") || "null")); } catch { setTargetRole(null); }
    load();
    api.projects.myProjects().then(setMyProjects).catch(() => setMyProjects([]));
  }, []);

  async function generate() {
    setLoading(true);
    try {
      const data = await api.roadmaps.generate({ weekly_hours: weekly });
      setRoadmap(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function beginTaskEvaluation(task, isFirstOpen) {
    if (!isFirstOpen) {
      setError("Complete the earlier roadmap topic first. Tasks must be completed in sequence.");
      return;
    }
    const supported = ["Python", "SQL", "DSA", "DBMS", "OOP", "Web", "Statistics/Data Analysis", "Problem Solving"];
    const skill = supported.find((s) => s.toLowerCase() === String(task.skill || "").toLowerCase()) || "Problem Solving";
    navigate(`/assessments?category=${encodeURIComponent(skill)}&difficulty=Intermediate&roadmapTaskId=${encodeURIComponent(task.id)}`);
  }

  async function reschedule() {
    const data = await api.roadmaps.reschedule({ reason: "Missed tasks — adjust pacing" });
    setRoadmap(data);
  }

  if (loading) return <LoadingState />;

  return (
    <div>
      <PageHeader title="Adaptive roadmap" subtitle={`A step-by-step plan${targetRole?.title ? ` for ${targetRole.title}` : " for your target role"}. Pass a topic assessment before it is marked complete.`} breadcrumbs="Learn / Roadmap" />
      {error && <ErrorMessage message={error} />}
      <div className="card" style={{ padding: 16, marginBottom: 16, display: "flex", gap: 12, alignItems: "end" }}>
        <div className="form-group" style={{ margin: 0 }}>
          <label className="form-label">Weekly hours</label>
          <input className="form-control" type="number" min={2} max={40} value={weekly} onChange={(e) => setWeekly(Number(e.target.value))} />
        </div>
        <button className="btn btn-primary" onClick={generate}>Generate / refresh roadmap</button>
      </div>
      {!roadmap ? (
        <EmptyState title="No roadmap saved" description="Generate a plan after choosing a target role." />
      ) : (
        <>
          <p>{roadmap.year_emphasis} · v{roadmap.version} · {roadmap.progress_percentage}%</p>
          <ProgressBar percentage={roadmap.progress_percentage} />
          {roadmap.rescheduling_suggestion && (
            <div className="alert alert-info">
              {roadmap.rescheduling_suggestion.message}
              <button className="btn btn-secondary btn-sm" style={{ marginLeft: 8 }} onClick={reschedule}>Reschedule without penalty</button>
            </div>
          )}
          {(() => {
            const orderedTasks = (roadmap.phases || []).flatMap((phase) => (phase.tasks || []).map((task) => ({ ...task, _phase: phase.phase_number })));
            const firstOpenId = orderedTasks.find((task) => !task.is_completed)?.id;
            return (roadmap.phases || []).map((phase) => (
              <div key={phase.phase_number} className="card" style={{ padding: 16, marginTop: 16 }}>
                <h3>Phase {phase.phase_number}: {phase.title}</h3>
                <p style={{ fontSize: 13, color: "var(--neutral-600)" }}>{phase.focus} · {phase.estimated_weeks} weeks · checkpoint: {phase.milestone}</p>
                {phase.tasks.map((t) => (
                  <div key={t.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, padding: "10px 0", borderBottom: "1px solid var(--neutral-100)", fontSize: 14 }}>
                    <span>{t.is_completed ? "✅ Done" : t.id === firstOpenId ? "🔓 Next topic" : "🔒 Locked"} · {t.title} ({t.skill}, {t.estimated_hours}h)</span>
                    {!t.is_completed && <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {t.task_type === "project" && <button className="btn btn-sm btn-secondary" onClick={() => navigate(`/projects?projectTitle=${encodeURIComponent(t.title)}&projectNotes=${encodeURIComponent(`Roadmap project for ${targetRole?.title || roadmap.target_role_title}. Topic: ${t.skill}. Completion criteria: ${t.completion_criteria}`)}`)}>Add project to workspace</button>}
                      {(() => { const linked = myProjects.find((project) => project.title === t.title); const projectGatePassed = t.task_type !== "project" || ["completed", "submitted"].includes(linked?.status); return <button className="btn btn-sm btn-secondary" disabled={t.id !== firstOpenId || !projectGatePassed} onClick={() => beginTaskEvaluation(t, t.id === firstOpenId)}>{!projectGatePassed ? "Complete linked project first" : t.id === firstOpenId ? "Take assessment" : "Complete earlier topics first"}</button>; })()}
                    </div>}
                  </div>
                ))}
              </div>
            ));
          })()}
        </>
      )}
    </div>
  );
}
