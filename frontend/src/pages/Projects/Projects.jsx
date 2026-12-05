
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import {
  EmptyState,
  ErrorMessage,
  LoadingState,
  PageHeader,
} from "../../components/CommonComponents";

const inputStyle = {
  width: "100%",
  boxSizing: "border-box",
  padding: "10px 12px",
  borderRadius: 8,
  border: "1px solid var(--border-color, #d1d5db)",
  background: "var(--input-background, transparent)",
  color: "inherit",
  marginTop: 6,
};

function Section({ title, children }) {
  return (
    <section style={{ marginTop: 22 }}>
      <h3 style={{ marginBottom: 10 }}>{title}</h3>
      {children}
    </section>
  );
}

function BulletList({ items, emptyText }) {
  if (!items?.length) {
    return <p style={{ opacity: 0.7 }}>{emptyText || "Not provided."}</p>;
  }

  return (
    <ul style={{ paddingLeft: 22, lineHeight: 1.8 }}>
      {items.map((item, index) => (
        <li key={`${item}-${index}`}>{item}</li>
      ))}
    </ul>
  );
}

export default function Projects() {
  const [templates, setTemplates] = useState([]);
  const [mine, setMine] = useState([]);
  const [selected, setSelected] = useState(null);
  const [search, setSearch] = useState("");
  const [role, setRole] = useState(() => {
    try { const target = JSON.parse(localStorage.getItem("skillforge.targetRole") || "null"); return target?.title || target?.id || ""; } catch { return ""; }
  });
  const [difficulty, setDifficulty] = useState("");
  const [year, setYear] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [customTitle, setCustomTitle] = useState(() => new URLSearchParams(window.location.search).get("projectTitle") || "");
  const [customDueDate, setCustomDueDate] = useState("");
  const [customNotes, setCustomNotes] = useState(() => new URLSearchParams(window.location.search).get("projectNotes") || "");

  async function load() {
    setLoading(true);
    setError("");

    try {
      const [templateData, projectData] = await Promise.all([
        api.projects.templates(role, difficulty, year),
        api.projects.myProjects(),
      ]);

      setTemplates(Array.isArray(templateData) ? templateData : []);
      setMine(Array.isArray(projectData) ? projectData : []);
    } catch (e) {
      setError(e.message || "Unable to load projects.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [role, difficulty, year]);

  async function addCustomProject(event) {
    event.preventDefault();
    if (customTitle.trim().length < 3) { setError("Enter a project title with at least 3 characters."); return; }
    setError("");
    try {
      const noteParts = [];
      if (customDueDate) noteParts.push(`Scheduled due date: ${customDueDate}`);
      if (customNotes.trim()) noteParts.push(customNotes.trim());
      const created = await api.projects.create({ title: customTitle.trim(), template_id: null, notes: noteParts.join("\n") || null });
      setCustomTitle(""); setCustomDueDate(""); setCustomNotes("");
      await load(); setSelected(created);
    } catch (e) { setError(e.message || "Unable to schedule your project."); }
  }

  async function addProject(template) {
    setError("");

    try {
      const created = await api.projects.create({
        template_id: template.id,
        title: template.title,
      });

      await load();
      setSelected(created);
    } catch (e) {
      setError(e.message || "Unable to add this project.");
    }
  }

  async function updateProject(project, changes) {
    setBusyId(project.id);
    setError("");

    try {
      await api.projects.update(project.id, changes);
      await load();

      if (selected?.id === project.id) {
        const refreshed = await api.projects.myProjects();
        const updated = refreshed.find((item) => item.id === project.id);
        if (updated) setSelected(updated);
      }
    } catch (e) {
      setError(e.message || "Unable to save project changes.");
    } finally {
      setBusyId(null);
    }
  }

  async function removeProject(project) {
    if (!window.confirm(`Remove "${project.title}" from your projects?`)) {
      return;
    }

    setError("");

    try {
      await api.projects.delete(project.id);
      if (selected?.id === project.id) setSelected(null);
      await load();
    } catch (e) {
      setError(e.message || "Unable to remove project.");
    }
  }

  if (loading) return <LoadingState />;

  const visibleTemplates = templates.filter((template) =>
    `${template.title} ${template.problem_statement} ${(template.skills || []).join(" ")}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  const plannedCount = mine.filter(
    (project) => project.status === "planned"
  ).length;

  const completedCount = mine.filter(
    (project) => project.status === "completed"
  ).length;

  const activeProject = selected
    ? mine.find((project) => project.id === selected.id) || selected
    : null;

  const template = activeProject?.template ||
    templates.find((item) => item.id === activeProject?.template_id);

  const milestones = template?.milestones || [];
  const savedStates = activeProject?.milestone_state || [];

  function isMilestoneComplete(milestone) {
    const saved = savedStates.find((item) => item.id === milestone.id);
    return Boolean(saved?.completed);
  }

  async function toggleMilestone(milestone, checked) {
    if (!activeProject) return;

    const nextStates = milestones.map((item) => {
      const previous = savedStates.find((state) => state.id === item.id);

      return {
        id: item.id,
        title: item.title,
        completed:
          item.id === milestone.id ? checked : Boolean(previous?.completed),
      };
    });

    const completedMilestones = nextStates.filter(
      (item) => item.completed
    ).length;

    const progress = milestones.length
      ? Math.round((completedMilestones / milestones.length) * 100)
      : activeProject.progress_percent || 0;

    await updateProject(activeProject, {
      milestone_state: nextStates,
      progress_percent: progress,
      status: progress === 100 ? "completed" : progress > 0 ? "in progress" : "planned",
    });
  }

  return (
    <div>
      <PageHeader
        title="Projects Planner"
        subtitle={`Build real projects step by step${role ? ` aligned with ${role}` : ""}. Learn the stack, understand the architecture, and track your progress.`}
        breadcrumbs="Learn / Projects"
      />

      {error && (
        <div style={{ marginBottom: 16 }}>
          <ErrorMessage message={error} onRetry={load} />
        </div>
      )}

      <div className="grid-3" style={{ marginBottom: 22 }}>
        <div className="card" style={{ padding: 18 }}>
          <div style={{ fontSize: 13, opacity: 0.7 }}>My projects</div>
          <h2>{mine.length}</h2>
        </div>

        <div className="card" style={{ padding: 18 }}>
          <div style={{ fontSize: 13, opacity: 0.7 }}>Planned</div>
          <h2>{plannedCount}</h2>
        </div>

        <div className="card" style={{ padding: 18 }}>
          <div style={{ fontSize: 13, opacity: 0.7 }}>Completed</div>
          <h2>{completedCount}</h2>
        </div>
      </div>

      <Section title="🗓️ Schedule your own project">
        <form className="card" style={{ padding: 18 }} onSubmit={addCustomProject}>
          <p style={{ marginTop: 0, fontSize: 13, opacity: 0.75 }}>Create a personal project even if it is not in the template library. Your due date and notes are saved with the project.</p>
          <div className="grid-2">
            <label style={{ fontSize: 13, fontWeight: 600 }}>Project title<input style={inputStyle} value={customTitle} onChange={(e) => setCustomTitle(e.target.value)} placeholder="e.g. Build a Python portfolio analyzer" required minLength={3} /></label>
            <label style={{ fontSize: 13, fontWeight: 600 }}>Target completion date<input style={inputStyle} type="date" value={customDueDate} onChange={(e) => setCustomDueDate(e.target.value)} min={new Date().toISOString().slice(0, 10)} /></label>
          </div>
          <label style={{ display: "block", fontSize: 13, fontWeight: 600, marginTop: 12 }}>Plan / notes<textarea style={{ ...inputStyle, minHeight: 76, resize: "vertical" }} value={customNotes} onChange={(e) => setCustomNotes(e.target.value)} placeholder="Goal, milestones, technologies, or reminder…" /></label>
          <button className="btn btn-primary btn-sm" type="submit" style={{ marginTop: 12 }}>Add to my project workspace</button>
        </form>
      </Section>

      <Section title="🧭 Your project workspace">
        {mine.length === 0 ? (
          <EmptyState
            title="Your workspace is empty"
            description="Choose a project template below to get started."
          />
        ) : (
          <div className="grid-2">
            {mine.map((project) => (
              <div
                key={project.id}
                className="card"
                style={{
                  padding: 18,
                  border:
                    activeProject?.id === project.id
                      ? "2px solid var(--primary-color, #7c63ff)"
                      : undefined,
                }}
              >
                <h3 style={{ marginTop: 0 }}>{project.title}</h3>

                <p style={{ fontSize: 13, opacity: 0.75 }}>
                  Status: {project.status}
                </p>

                <div
                  style={{
                    height: 7,
                    background: "var(--border-color, #e5e7eb)",
                    borderRadius: 10,
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      height: "100%",
                      width: `${project.progress_percent || 0}%`,
                      background: "var(--primary-color, #7c63ff)",
                    }}
                  />
                </div>

                <p style={{ fontSize: 13 }}>
                  {project.progress_percent || 0}% complete
                </p>

                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button
                    className="btn btn-primary btn-sm"
                    onClick={() => setSelected(project)}
                  >
                    Open workspace
                  </button>

                  <button
                    className="btn btn-secondary btn-sm"
                    disabled={busyId === project.id}
                    onClick={() =>
                      updateProject(project, {
                        status:
                          project.status === "in progress"
                            ? "planned"
                            : "in progress",
                      })
                    }
                  >
                    {project.status === "in progress"
                      ? "Pause"
                      : "Start project"}
                  </button>

                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => removeProject(project)}
                  >
                    Remove
                  </button>

                  <Link
                    to="/recruiter"
                    className="btn btn-secondary btn-sm"
                    style={{ textDecoration: "none" }}
                    title="Simulate a project-based interview on this project"
                  >
                    🎙️ Practice with Recruiter
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </Section>

      {activeProject && (
        <div
          className="card"
          style={{ padding: 22, marginTop: 24 }}
        >
          <h2 style={{ marginTop: 0 }}>
            🛠️ {activeProject.title}
          </h2>

          <p style={{ opacity: 0.75, lineHeight: 1.7 }}>
            Use this workspace to learn, implement, test, and document your
            project. Save your repository and demo links as you progress.
          </p>

          {!template ? (
            <div className="alert alert-danger">
              The original template details are unavailable for this saved
              project. Your saved project can still be updated below.
            </div>
          ) : (
            <>
              <Section title="1. Problem to solve">
                <p style={{ lineHeight: 1.8 }}>
                  {template.problem_statement}
                </p>
                <p style={{ lineHeight: 1.8 }}>
                  <strong>Career relevance:</strong> {template.relevance}
                </p>
              </Section>

              <Section title="2. Technology stack and skills to learn">
                <p>
                  The following skills come from the project template.
                  Choose the tools that fit your implementation and explain
                  those choices in your README.
                </p>

                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {(template.skills || []).map((skill) => (
                    <span className="badge badge-neutral" key={skill}>
                      {skill}
                    </span>
                  ))}
                </div>
              </Section>

              <Section title="3. Project architecture">
                <div
                  style={{
                    padding: 16,
                    borderRadius: 10,
                    background: "var(--surface-secondary, rgba(127,127,127,.08))",
                    lineHeight: 1.8,
                    whiteSpace: "pre-wrap",
                  }}
                >
                  {template.architecture || "Architecture not specified."}
                </div>

                <p style={{ fontSize: 13, opacity: 0.75 }}>
                  Start by identifying the input data, processing components,
                  storage (if needed), and user-facing output. Keep each
                  component responsible for one task.
                </p>
              </Section>

              <Section title="4. Build milestones">
                {milestones.length === 0 ? (
                  <p>No milestones are available for this template.</p>
                ) : (
                  <div style={{ display: "grid", gap: 10 }}>
                    {milestones.map((milestone, index) => {
                      const done = isMilestoneComplete(milestone);

                      return (
                        <label
                          key={milestone.id}
                          style={{
                            display: "flex",
                            gap: 12,
                            alignItems: "flex-start",
                            padding: 14,
                            border: "1px solid var(--border-color, #e5e7eb)",
                            borderRadius: 10,
                            cursor: "pointer",
                          }}
                        >
                          <input
                            type="checkbox"
                            checked={done}
                            disabled={busyId === activeProject.id}
                            onChange={(event) =>
                              toggleMilestone(milestone, event.target.checked)
                            }
                            style={{ marginTop: 5 }}
                          />

                          <span style={{ flex: 1 }}>
                            <strong>
                              Step {index + 1}: {milestone.title}
                            </strong>

                            <span
                              style={{
                                display: "block",
                                fontSize: 13,
                                opacity: 0.7,
                                marginTop: 4,
                              }}
                            >
                              Estimated time: {milestone.hours} hours
                            </span>
                          </span>

                          <span className="badge badge-neutral">
                            {done ? "Done" : "Pending"}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                )}
              </Section>

              <Section title="5. Datasets and inputs">
                <BulletList
                  items={template.datasets}
                  emptyText="No datasets specified."
                />
              </Section>

              <Section title="6. Expected deliverables">
                <BulletList
                  items={template.deliverables}
                  emptyText="No deliverables specified."
                />
              </Section>

              <Section title="7. Self-evaluation checklist">
                <BulletList
                  items={template.evaluation_checklist}
                  emptyText="No evaluation checklist specified."
                />
              </Section>

              <Section title="8. Advanced extensions">
                <BulletList
                  items={template.extensions}
                  emptyText="No extension ideas specified."
                />
              </Section>
            </>
          )}

          <Section title="9. Save your project links and notes">
            <form
              onSubmit={(event) => {
                event.preventDefault();

                const form = new FormData(event.currentTarget);

                updateProject(activeProject, {
                  github_url: form.get("github_url") || null,
                  demo_url: form.get("demo_url") || null,
                  notes: form.get("notes") || null,
                });
              }}
            >
              <label>
                GitHub repository URL
                <input
                  name="github_url"
                  type="url"
                  defaultValue={activeProject.github_url || ""}
                  placeholder="https://github.com/username/repository"
                  style={inputStyle}
                />
              </label>

              <label style={{ display: "block", marginTop: 14 }}>
                Live demo URL
                <input
                  name="demo_url"
                  type="url"
                  defaultValue={activeProject.demo_url || ""}
                  placeholder="https://your-project.example"
                  style={inputStyle}
                />
              </label>

              <label style={{ display: "block", marginTop: 14 }}>
                Progress notes
                <textarea
                  name="notes"
                  rows={4}
                  defaultValue={activeProject.notes || ""}
                  placeholder="What did you learn? What is the next task? What needs debugging?"
                  style={{ ...inputStyle, resize: "vertical" }}
                />
              </label>

              <button
                className="btn btn-primary"
                type="submit"
                disabled={busyId === activeProject.id}
                style={{ marginTop: 14 }}
              >
                {busyId === activeProject.id ? "Saving..." : "Save workspace"}
              </button>
            </form>
          </Section>

          <button
            className="btn btn-secondary"
            style={{ marginTop: 20 }}
            onClick={() => setSelected(null)}
          >
            Close workspace
          </button>
        </div>
      )}

      <Section title="💡 Discover your next project">
        <div className="card" style={{ padding: 18, marginBottom: 16 }}>
          <input
            className="form-input"
            placeholder="Search projects, skills, or topics..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            style={{ marginBottom: 12 }}
          />

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
              gap: 10,
            }}
          >
            <select
              className="form-select"
              value={role}
              onChange={(event) => setRole(event.target.value)}
            >
              <option value="">All target roles</option>
              {[...new Set(templates.map((item) => item.target_role))]
                .filter(Boolean)
                .map((item) => (
                  <option key={item} value={item}>
                    {item.replaceAll("-", " ")}
                  </option>
                ))}
            </select>

            <select
              className="form-select"
              value={difficulty}
              onChange={(event) => setDifficulty(event.target.value)}
            >
              <option value="">All difficulties</option>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>

            <select
              className="form-select"
              value={year}
              onChange={(event) => setYear(event.target.value)}
            >
              <option value="">All college years</option>
              {[1, 2, 3, 4].map((item) => (
                <option key={item} value={item}>
                  Year {item}
                </option>
              ))}
            </select>
          </div>
        </div>

        {visibleTemplates.length === 0 ? (
          <EmptyState
            title="No matching projects"
            description="Try changing the search or filters."
          />
        ) : (
          <div className="grid-2">
            {visibleTemplates.map((item) => (
              <div
                className="card"
                key={item.id}
                style={{ padding: 18 }}
              >
                <div
                  style={{
                    display: "flex",
                    gap: 8,
                    flexWrap: "wrap",
                    marginBottom: 10,
                  }}
                >
                  <span className="badge badge-neutral">
                    {item.difficulty}
                  </span>
                  <span className="badge badge-neutral">
                    {item.duration_hours} hours
                  </span>
                </div>

                <h3 style={{ marginTop: 0 }}>{item.title}</h3>

                <p style={{ lineHeight: 1.7, fontSize: 14 }}>
                  {item.problem_statement}
                </p>

                <p style={{ fontSize: 13 }}>
                  <strong>Target role:</strong>{" "}
                  {(item.target_role || "").replaceAll("-", " ")}
                </p>

                <p style={{ fontSize: 13 }}>
                  <strong>Skills:</strong>{" "}
                  {(item.skills || []).join(", ")}
                </p>

                <p style={{ fontSize: 13, lineHeight: 1.7 }}>
                  <strong>Architecture:</strong>{" "}
                  {item.architecture || "Not specified"}
                </p>

                <button
                  className="btn btn-primary"
                  onClick={() => addProject(item)}
                >
                  + Add to my projects
                </button>
              </div>
            ))}
          </div>
        )}
      </Section>
    </div>
  );
}