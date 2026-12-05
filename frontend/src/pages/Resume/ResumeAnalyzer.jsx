import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";

const MAX_BYTES = 5 * 1024 * 1024;
const ALLOWED = [".pdf", ".docx"];

// Normalise the saved-profile response into the same shape as an upload response.
function fromSavedProfile(p) {
  if (!p?.has_resume || !p.insights) return null;
  return {
    file_name: p.file_name,
    extraction_status: p.extraction_status,
    ats_score_estimate: p.ats_score_estimate,
    disclaimer: p.ats_feedback?.disclaimer,
    structured_data: p.structured_data,
    ats_feedback: p.ats_feedback,
    insights: p.insights,
    restored: true,
  };
}

function List({ items, empty }) {
  if (!items?.length) return <p className="ra-muted">{empty}</p>;
  return (
    <ul className="ra-list">
      {items.map((i, idx) => (
        <li key={idx}>{i}</li>
      ))}
    </ul>
  );
}

function Chips({ items, empty, warn }) {
  if (!items?.length) return <p className="ra-muted">{empty}</p>;
  return (
    <ul className="ra-chips">
      {items.map((i) => (
        <li key={i} className={`ra-chip${warn ? " warn" : ""}`}>
          {i}
        </li>
      ))}
    </ul>
  );
}

export default function ResumeAnalyzer() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    api.resumes
      .getProfile()
      .then((p) => {
        if (!cancelled) setResult(fromSavedProfile(p));
      })
      .catch(() => {}); // no saved resume or offline: simply start empty
    return () => {
      cancelled = true;
    };
  }, []);

  const handleFileChange = (event) => {
    const selected = event.target.files?.[0];
    setError("");
    if (!selected) {
      setFile(null);
      return;
    }
    const name = selected.name.toLowerCase();
    if (!ALLOWED.some((ext) => name.endsWith(ext))) {
      setFile(null);
      setError("Please upload your resume as a PDF or DOCX file.");
      event.target.value = "";
      return;
    }
    if (selected.size === 0) {
      setFile(null);
      setError("That file is empty.");
      event.target.value = "";
      return;
    }
    if (selected.size > MAX_BYTES) {
      setFile(null);
      setError("Your resume must be smaller than 5 MB.");
      event.target.value = "";
      return;
    }
    setFile(selected);
  };

  const analyzeResume = async () => {
    if (!file) {
      setError("Please select your resume (PDF or DOCX) first.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const data = await api.resumes.upload(formData);
      setResult(data);
    } catch (err) {
      if (err.status === 401) {
        setError("Your session has expired. Please log in again.");
      } else {
        setError(err.message || "Something went wrong while analyzing your resume.");
      }
    } finally {
      setLoading(false);
    }
  };

  const insights = result?.insights;
  const ats = result?.ats_feedback;
  const methodology = ats?.methodology;

  return (
    <main className="ra-page">
      <style>{`
        .ra-page {
          max-width: 1100px;
          margin: 0 auto;
          padding: 6px 0 48px;
          color: var(--text-primary, #20213a);
          font-family: Inter, system-ui, sans-serif;
        }
        .ra-hero {
          padding: 30px;
          border-radius: 24px;
          background: var(--grad-hero);
          box-shadow: 0 18px 44px rgba(91, 61, 240, 0.3);
          color: white;
          margin-bottom: 24px;
        }
        .ra-eyebrow {
          font-size: 12px;
          font-weight: 700;
          letter-spacing: 1.5px;
          text-transform: uppercase;
          opacity: .85;
        }
        .ra-hero h1 {
          font-size: clamp(26px, 4vw, 36px);
          margin: 12px 0;
        }
        .ra-hero p {
          line-height: 1.7;
          max-width: 650px;
          margin: 0;
          opacity: .92;
        }
        .ra-card {
          background: var(--card-bg, #fff);
          border: 1px solid var(--border-color, #e5e7eb);
          border-radius: 18px;
          padding: 24px;
          margin-bottom: 20px;
        }
        .ra-card h2 {
          font-size: 19px;
          margin: 0 0 8px;
        }
        .ra-muted {
          color: var(--text-secondary, #6b7280);
          font-size: 14px;
          line-height: 1.6;
        }
        .ra-upload {
          display: block;
          border: 2px dashed #b3a4ff;
          border-radius: 14px;
          padding: 30px 18px;
          text-align: center;
          cursor: pointer;
          margin: 20px 0;
          background: var(--upload-bg, #f6f3ff);
        }
        .ra-upload:hover {
          border-color: #7c63ff;
        }
        .ra-upload input {
          display: block;
          width: 100%;
          max-width: 330px;
          margin: 16px auto 0;
        }
        .ra-primary {
          background: #6a4ff2;
          color: white;
          border: 0;
          border-radius: 10px;
          padding: 13px 20px;
          font-size: 14px;
          font-weight: 700;
          cursor: pointer;
        }
        .ra-primary:hover {
          background: #563fd4;
        }
        .ra-primary:disabled {
          opacity: .55;
          cursor: not-allowed;
        }
        .ra-error {
          padding: 14px;
          border-radius: 10px;
          background: #fef2f2;
          color: #b91c1c;
          font-size: 14px;
          margin-top: 16px;
          overflow-wrap: anywhere;
        }
        .ra-score {
          display: flex;
          gap: 20px;
          align-items: center;
          flex-wrap: wrap;
          margin-bottom: 20px;
          padding: 20px;
          border-radius: 14px;
          background: var(--upload-bg, #f6f3ff);
        }
        .ra-score-number {
          font-size: 38px;
          font-weight: 800;
          color: #7c63ff;
        }
        .ra-results {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
          gap: 14px;
        }
        .ra-result-item {
          border: 1px solid var(--border-color, #e5e7eb);
          border-radius: 12px;
          padding: 16px;
          min-width: 0;
        }
        .ra-result-item h3 {
          font-size: 13px;
          margin: 0 0 10px;
          color: var(--text-secondary, #6b7280);
        }
        .ra-result-item p {
          white-space: pre-wrap;
          overflow-wrap: anywhere;
          margin: 0;
          font-size: 14px;
          line-height: 1.6;
        }
        .ra-status {
          font-size: 13px;
          margin-top: 12px;
          color: var(--text-secondary, #6b7280);
        }
        @media (max-width: 600px) {
          .ra-page { padding: 18px 12px 32px; }
          .ra-hero, .ra-card { padding: 20px; }
        }
      
        .ra-chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; padding: 0; list-style: none; }
        .ra-chip { background: #f3f0ff; color: #4332a6; border-radius: 999px; padding: 4px 12px; font-size: 13px; }
        .ra-chip.warn { background: #fff7ed; color: #9a3412; }
        .ra-list { margin: 0; padding-left: 20px; font-size: 14px; line-height: 1.7; }
        .ra-section-title { font-size: 15px; margin: 22px 0 10px; }
        .ra-role { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--border-color, #e5e7eb); font-size: 14px; }
        .ra-table { width: 100%; border-collapse: collapse; font-size: 14px; }
        .ra-table th, .ra-table td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border-color, #e5e7eb); }
        .ra-pre { white-space: pre-wrap; overflow-wrap: anywhere; max-height: 220px; overflow: auto; font-size: 13px; background: var(--upload-bg, #f6f3ff); padding: 12px; border-radius: 10px; }
        .ra-notice { padding: 12px 14px; border-radius: 10px; background: #fffbeb; color: #92400e; font-size: 13px; line-height: 1.6; margin-top: 14px; }
`}</style>

      <section className="ra-hero">
        <div className="ra-eyebrow">SkillForage AI · Career Toolkit</div>
        <h1>AI Resume Analyzer 📄</h1>
        <p>
          Upload a PDF or Word resume to see detected skills, matching roles, an estimated
          ATS-style score, and what to learn next.
        </p>
      </section>

      <section className="ra-card" style={{ background: "linear-gradient(135deg, #f3f0ff, #f5f3ff)", border: "1px solid #d2c8ff", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ width: 44, height: 44, borderRadius: "50%", background: "var(--primary-600, #6a4ff2)", color: "#fff", display: "grid", placeItems: "center", fontSize: 20 }}>
            🎙️
          </div>
          <div>
            <h3 style={{ margin: "0 0 2px 0", fontSize: 16, fontWeight: 700, color: "#2f2478" }}>
              Practice a Resume-Based Recruiter Interview
            </h3>
            <p style={{ margin: 0, fontSize: 13, color: "#4b5563" }}>
              Let the SkillForage AI Recruiter probe your verified skills, internships, and capstone impact in real time.
            </p>
          </div>
        </div>
        <Link to="/recruiter" className="ra-primary" style={{ textDecoration: "none", width: "auto" }}>
          Launch Recruiter ➔
        </Link>
      </section>

      <section className="ra-card">
        <h2>Upload your resume</h2>
        <p className="ra-muted">
          Upload a text-based PDF or DOCX resume. Scanned or image-only PDFs cannot be read and will be
          rejected rather than guessed at.
        </p>

        <label className="ra-upload">
          <span style={{ fontSize: 30 }} aria-hidden="true">☁️</span>
          <p>
            <strong>Choose your resume</strong>
          </p>
          <span className="ra-muted">PDF or DOCX · Maximum size 5 MB</span>
          <input
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={handleFileChange}
            aria-label="Resume file"
          />
        </label>

        {file && (
          <p className="ra-muted">
            Selected: <strong>{file.name}</strong> ({(file.size / 1024).toFixed(1)} KB)
          </p>
        )}

        <button className="ra-primary" onClick={analyzeResume} disabled={!file || loading}>
          {loading ? "Analyzing resume..." : "Analyze Resume →"}
        </button>

        {loading && <p className="ra-status" role="status">Reading and analyzing your resume…</p>}
        {error && <div className="ra-error" role="alert">{error}</div>}
      </section>

      {result && (
        <section className="ra-card" aria-live="polite">
          <h2>Analysis Results</h2>
          <p className="ra-muted">
            {result.restored ? "Showing your last saved analysis" : "Analysis of"}
            {result.file_name ? <> · <strong>{result.file_name}</strong></> : null}
          </p>

          <div className="ra-score">
            <div>
              <div className="ra-muted">Estimated ATS-style compatibility</div>
              <div className="ra-score-number">
                {result.ats_score_estimate}
                <span style={{ fontSize: 18 }}>/100</span>
              </div>
            </div>
            <p className="ra-muted" style={{ flex: 1, minWidth: 220, margin: 0 }}>
              {result.disclaimer}
            </p>
          </div>

          {insights && (
            <>
              <h3 className="ra-section-title">Detected skills</h3>
              <Chips items={insights.detected_skills} empty="No recognised skills were found in the text." />

              <h3 className="ra-section-title">Strengths</h3>
              <List items={insights.strengths} empty="No clear strengths were detected yet." />

              <h3 className="ra-section-title">Suggested roles</h3>
              {insights.role_suggestions?.length ? (
                insights.role_suggestions.map((r) => (
                  <div className="ra-role" key={r.role_id}>
                    <span>
                      <strong>{r.title}</strong>
                      <span className="ra-muted"> · {r.category}</span>
                    </span>
                    <span>{r.match_percent}% skill match</span>
                  </div>
                ))
              ) : (
                <p className="ra-muted">No role data available.</p>
              )}

              <h3 className="ra-section-title">Skills to learn</h3>
              {insights.skills_to_learn?.length ? (
                <table className="ra-table">
                  <thead>
                    <tr><th>Skill</th><th>Needed for</th><th>Postings mentioning it</th></tr>
                  </thead>
                  <tbody>
                    {insights.skills_to_learn.map((s) => (
                      <tr key={s.skill}>
                        <td>{s.skill}</td>
                        <td>{s.needed_for}</td>
                        <td>
                          {s.market_postings === null || s.market_postings === undefined
                            ? "n/a"
                            : `${s.market_postings} (${s.market_percent}%)`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="ra-muted">No missing skills identified for your top matching roles.</p>
              )}
              {insights.market_data_note && <div className="ra-notice">{insights.market_data_note}</div>}

              <h3 className="ra-section-title">Recommendations</h3>
              <List items={insights.recommendations} empty="No recommendations." />
            </>
          )}

          {ats && (
            <>
              <h3 className="ra-section-title">Score breakdown</h3>
              <table className="ra-table">
                <tbody>
                  {Object.entries(ats.score_components || {}).map(([k, v]) => (
                    <tr key={k}>
                      <td>{k.replace(/_/g, " ")}</td>
                      <td>{v} pts</td>
                      <td className="ra-muted">{methodology?.components?.[k]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <h3 className="ra-section-title">Sections detected</h3>
              <Chips items={Object.entries(ats.section_presence || {}).filter(([, v]) => v).map(([k]) => k)} empty="None" />
              <h3 className="ra-section-title">Sections not detected</h3>
              <Chips warn items={Object.entries(ats.section_presence || {}).filter(([, v]) => !v).map(([k]) => k)} empty="All expected sections detected." />
            </>
          )}

          {result.extracted_text_preview && (
            <>
              <h3 className="ra-section-title">Extracted text (first 1,500 characters)</h3>
              <pre className="ra-pre">{result.extracted_text_preview}</pre>
              {result.extraction_notes && <p className="ra-muted">{result.extraction_notes}</p>}
            </>
          )}
        </section>
      )}
    </main>
  );
}
