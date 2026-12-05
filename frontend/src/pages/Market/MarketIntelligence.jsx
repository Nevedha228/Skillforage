import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import { ErrorMessage, LoadingState, PageHeader, StatCard } from "../../components/CommonComponents";
import Icon from "../../components/Icon";

export default function MarketIntelligence() {
  const [origin, setOrigin] = useState("synthetic_demo");
  const [analytics, setAnalytics] = useState(null);
  const [gap, setGap] = useState(null);
  const [status, setStatus] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [jobRole, setJobRole] = useState(() => { try { return JSON.parse(localStorage.getItem("skillforge.targetRole") || "null")?.title || ""; } catch { return ""; } });
  const [jobOrigin, setJobOrigin] = useState("all");
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  function load() {
    setLoading(true);
    Promise.all([
      api.market.analytics(origin),
      api.market.skillGap(),
      api.market.status(),
      api.market.jobs(jobRole, jobOrigin, 30),
    ])
      .then(([a, g, s, j]) => {
        setAnalytics(a);
        setGap(g);
        setStatus(s);
        setJobs(j?.jobs || []);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, [origin, jobOrigin, jobRole]);

  async function syncLiveJobs() {
    setSyncing(true); setSyncMessage(""); setError("");
    try {
      const result = await api.market.syncAdzuna(jobRole || "Software Engineer", "Puducherry");
      setSyncMessage(`Live sync finished: ${result.imported_jobs ?? 0} new postings saved; ${result.skipped_duplicates ?? 0} duplicates skipped.`);
      setJobOrigin("collected"); setOrigin("collected");
    } catch (e) {
      setError(`${e.message} Live postings require valid Adzuna API credentials in backend/.env. Demo records are examples only and do not have verified apply links.`);
    } finally { setSyncing(false); }
  }

  async function importFile(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      await api.market.importFile(fd);
      setOrigin("imported");
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) return <LoadingState message="Loading labeled market analytics..." />;

  const topSkills = analytics?.top_skills || analytics?.skills || [];
  const skillRows = Array.isArray(topSkills)
    ? topSkills.slice(0, 12).map((s) => (typeof s === "string" ? { skill: s, count: 1 } : { skill: s.skill || s.name, count: s.count || s.frequency || 0 }))
    : Object.entries(topSkills).map(([skill, count]) => ({ skill, count }));

  const maxCount = Math.max(1, ...skillRows.map((r) => r.count));
  const ORIGIN_LABEL = { synthetic_demo: "Demo data", imported: "Imported", collected: "Collected" };

  return (
    <div>
      <PageHeader
        title="Market Intelligence"
        subtitle="Real job-market insights, skills in demand and career trends. Charts are labeled by data origin; synthetic demo postings are never mixed into collected statistics."
        breadcrumbs="Learn / Market"
      />
      {error && <ErrorMessage message={error} onRetry={load} />}
      <div className="alert alert-warning">
        <Icon name="shield" size={18} />
        <div>
          Data source: <strong>{{ synthetic_demo: "Demo examples (not real vacancies)", imported: "Your imported file", collected: "Collected from a job provider", all: "All available sources" }[analytics?.data_origin || origin] || "Unknown source"}</strong>
          {analytics?.low_sample_warning && <div>{analytics.low_sample_warning}</div>}
          <div style={{ marginTop: 6, fontSize: 13 }}>
            Demo examples help test the charts. Imported records come from a CSV/JSON file you provide. Collected records are fetched from the configured job provider. These sources are kept separate so example data is not mistaken for real hiring trends.
          </div>
          {status && <div style={{ marginTop: 6, fontSize: 13 }}>Live job provider: {(status.integrations?.adzuna_api?.credentials_configured ?? status.adzuna_configured ?? false) ? "credentials detected — use Fetch live jobs to try a connection" : "not connected yet — add your Adzuna app ID and key to backend/.env"}. AI feedback service: {(status.integrations?.llm_service?.credentials_configured ?? status.llm_configured ?? false) ? "credentials detected" : "not configured (basic app features still work)"}.</div>}
        </div>
      </div>

      <div style={{ display: "flex", gap: 12, marginBottom: 18, flexWrap: "wrap", alignItems: "center" }}>
        <div className="tabs" role="tablist" aria-label="Data origin">
          {["synthetic_demo", "imported", "collected"].map((o) => (
            <button key={o} role="tab" aria-selected={origin === o} className={`tab${origin === o ? " is-on" : ""}`} onClick={() => setOrigin(o)}>{ORIGIN_LABEL[o]}</button>
          ))}
        </div>
        <label className="btn btn-outline btn-sm" style={{ cursor: "pointer" }}>
          <Icon name="upload" size={16} /> Import CSV/JSON
          <input type="file" accept=".json,.csv" hidden onChange={importFile} />
        </label>
      </div>

      <div className="card" style={{ padding: 20, marginBottom: 20 }}>
        <h3 className="card-title">Jobs & internships you can apply to</h3>
        <p style={{ color: "var(--neutral-600)", fontSize: 13, lineHeight: 1.6 }}>
          <strong>Collected</strong> = fetched from a connected job provider; <strong>Imported</strong> = loaded from a CSV/JSON file; <strong>Demo</strong> = sample records for testing, not real vacancies.
          Only use an Apply link when the record includes a source URL. SkillForge does not create or verify external vacancies itself.
        </p>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "end", marginBottom: 14 }}>
          <div className="form-group" style={{ margin: 0, minWidth: 220, flex: 1 }}><label className="form-label">Role / keyword</label><input className="form-control" value={jobRole} onChange={(e) => setJobRole(e.target.value)} placeholder="e.g. Data Analyst, AI Intern" /></div>
          <div className="form-group" style={{ margin: 0 }}><label className="form-label">Source</label><select className="form-select" value={jobOrigin} onChange={(e) => setJobOrigin(e.target.value)}><option value="all">All sources</option><option value="collected">Live collected</option><option value="imported">Imported</option><option value="synthetic_demo">Demo examples</option></select></div>
          <button className="btn btn-primary" onClick={syncLiveJobs} disabled={syncing}>{syncing ? "Fetching..." : "Fetch live jobs"}</button>
        </div>
        {syncMessage && <div className="alert alert-info">{syncMessage}</div>}
        {jobs.length === 0 ? <div className="alert alert-warning">No postings match this filter yet. Choose “Fetch live jobs” to query the configured provider, or switch the source to view imported/demo records. If live collection is not configured, add valid provider credentials to the backend environment file.</div> : (
          <div className="grid-2">{jobs.map((job) => <article key={job.id} className="card" style={{ padding: 16 }}>
            <div style={{ display: "flex", gap: 8, alignItems: "start", justifyContent: "space-between" }}><h4 style={{ margin: 0 }}>{job.title}</h4><span className={`badge ${job.is_demo ? "badge-warning" : "badge-success"}`}>{job.is_demo ? "Demo" : job.data_origin === "collected" ? "Collected" : "Imported"}</span></div>
            <p style={{ margin: "8px 0", fontSize: 13 }}><strong>{job.company}</strong> · {job.location} · {job.experience_level || "entry"}</p>
            <p style={{ fontSize: 13, lineHeight: 1.6 }}>{job.description || "No description supplied by the source."}</p>
            {job.skills?.length > 0 && <p style={{ fontSize: 12 }}><strong>Skills:</strong> {job.skills.join(", ")}</p>}
            {job.salary_min != null && <p style={{ fontSize: 12 }}><strong>Salary:</strong> {job.salary_min}{job.salary_max != null ? ` – ${job.salary_max}` : ""}</p>}
            {job.url && !job.is_demo ? <a className="btn btn-primary btn-sm" href={job.url} target="_blank" rel="noreferrer">View job / apply ↗</a> : <span className="badge badge-neutral">No verified apply link available</span>}
          </article>)}</div>
        )}
      </div>

      <div className="grid-3" style={{ marginBottom: 20 }}>
        <StatCard title="Postings" value={Number(analytics?.posting_count || analytics?.total_postings || 0).toLocaleString()} icon="briefcase" tone="violet" />
        <StatCard title="Date range" value={<span style={{ fontSize: 17 }}>{analytics?.date_range || "n/a"}</span>} icon="history" tone="blue" />
        <StatCard title="Freshness" value={<span style={{ fontSize: 17 }}>{analytics?.freshness || analytics?.last_updated || "seed"}</span>} icon="trend" tone="green" />
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card" style={{ padding: 20, minHeight: 320 }}>
          <h3 className="card-title" style={{ marginBottom: 12 }}>In-demand skills <span style={{ color: "var(--neutral-400)", fontWeight: 500, fontSize: 12 }}>({ORIGIN_LABEL[origin]})</span></h3>
          {skillRows.length === 0 && <p style={{ color: "var(--neutral-500)", fontSize: 14 }}>No skill data for this origin yet.</p>}
          {skillRows.slice(0, 8).map((r) => (
            <div className="bar-row" key={r.skill}>
              <span>{r.skill}</span>
              <div className="progress-bar-container"><div className="progress-bar-fill" style={{ width: `${(r.count / maxCount) * 100}%` }} /></div>
              <span className="val">{r.count}</span>
            </div>
          ))}
        </div>
        <div className="card" style={{ padding: 20, height: 320 }}>
          <h3 className="card-title" style={{ marginBottom: 8 }}>Top skills by mentions</h3>
          <ResponsiveContainer width="100%" height="88%">
            <BarChart data={skillRows}>
              <defs>
                <linearGradient id="mk-bar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#8b5cf6" /><stop offset="1" stopColor="#3b82f6" /></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e5f5" vertical={false} />
              <XAxis dataKey="skill" hide />
              <YAxis stroke="#9ca2c6" fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip cursor={{ fill: "rgba(124,99,255,0.08)" }} />
              <Bar dataKey="count" fill="url(#mk-bar)" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {analytics?.trend_over_time && (
        <div className="card" style={{ padding: 20, height: 260, marginBottom: 20 }}>
          <h3 className="card-title" style={{ marginBottom: 8 }}>Posting trend ({ORIGIN_LABEL[origin]})</h3>
          <ResponsiveContainer width="100%" height="85%">
            <LineChart data={analytics.trend_over_time}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e5f5" vertical={false} />
              <XAxis dataKey="date" stroke="#9ca2c6" fontSize={12} tickLine={false} />
              <YAxis stroke="#9ca2c6" fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip />
              <Line dataKey="count" stroke="#6a4ff2" strokeWidth={3} dot={{ r: 4, fill: "#6a4ff2" }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {gap && (
        <div className="card" style={{ padding: 20 }}>
          <h3 className="card-title">Personalized skill gap vs {gap.target_role || gap.role_title}</h3>
          <p style={{ fontSize: 13, color: "var(--neutral-600)", margin: "6px 0 12px" }}>{gap.disclaimer || "Comparison uses evidenced skills and role requirements."}</p>
          <div>
            {(gap.prioritized_gaps || gap.gaps || []).slice(0, 12).map((g, i) => {
              const pr = g.priority || g.severity || "gap";
              return <span key={i} className={`badge ${pr === "high" ? "badge-danger" : pr === "medium" ? "badge-warning" : "badge-neutral"}`} style={{ margin: "0 8px 8px 0", padding: "6px 12px" }}>{g.skill || g.name} · {pr}</span>;
            })}
          </div>
        </div>
      )}
    </div>
  );
}
