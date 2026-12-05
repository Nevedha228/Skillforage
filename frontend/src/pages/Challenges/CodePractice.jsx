import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../api/client";
import { EmptyState, ErrorMessage, LoadingState, PageHeader } from "../../components/CommonComponents";

const LANGUAGE_LABELS = { python: "Python", java: "Java", c: "C" };
const VERDICT_TONE = {
  Accepted: "success",
  Completed: "primary",
  "Wrong Answer": "danger",
  "Compilation Error": "danger",
  "Syntax Error": "danger",
  "Runtime Error": "danger",
  "Time Limit Exceeded": "warning",
  "Memory Limit Exceeded": "warning",
  "Output Limit Exceeded": "warning",
};

const preStyle = {
  background: "#0f172a",
  color: "#e2e8f0",
  padding: 12,
  borderRadius: 8,
  fontSize: 12.5,
  overflowX: "auto",
  whiteSpace: "pre-wrap",
  wordBreak: "break-word",
  margin: "6px 0",
  maxHeight: 260,
};

function VerdictBadge({ verdict }) {
  return <span className={`badge badge-${VERDICT_TONE[verdict] || "primary"}`}>{verdict}</span>;
}

function RunnerBanner({ status }) {
  if (!status) return null;
  if (!status.available) {
    return (
      <div className="alert alert-danger" role="alert">
        <strong>Code execution is currently unavailable.</strong> {status.message}
        <div style={{ fontSize: 12, marginTop: 4 }}>
          You can still read problems and write code; Run and Submit are disabled because results are never simulated.
        </div>
      </div>
    );
  }
  if (status.isolation && status.isolation !== "namespaces" && status.isolation !== "remote") {
    return <div className="alert alert-warning">⚠️ {status.message}</div>;
  }
  return null;
}

function ResultPanel({ result, kind }) {
  if (!result) return null;
  const tests = result.results || [];
  return (
    <div className="card" style={{ padding: 14, marginTop: 12 }} aria-live="polite">
      <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
        <strong>{kind === "submit" ? "Submission result" : "Run result"}</strong>
        <VerdictBadge verdict={result.verdict} />
        {typeof result.passed === "number" && typeof result.total === "number" && (
          <span style={{ fontSize: 13 }}>
            {result.passed}/{result.total} tests passed
          </span>
        )}
        {(result.max_time_ms ?? result.time_ms) != null && (
          <span style={{ fontSize: 12, color: "var(--gray-500, #64748b)" }}>
            {result.max_time_ms ?? result.time_ms} ms
          </span>
        )}
      </div>

      {result.accepted && (
        <p style={{ margin: "8px 0 0", fontSize: 13 }}>
          {result.xp_awarded > 0
            ? `🎉 All tests passed. +${result.xp_awarded} XP awarded (first solve).`
            : "All tests passed. XP for this problem was already awarded earlier, so none is added again."}
        </p>
      )}

      {result.compile_output && (
        <>
          <div style={{ fontSize: 12, marginTop: 8 }}>Compiler output</div>
          <pre style={preStyle}>{result.compile_output}</pre>
        </>
      )}
      {result.stdout && (
        <>
          <div style={{ fontSize: 12, marginTop: 8 }}>Output</div>
          <pre style={preStyle}>{result.stdout}</pre>
        </>
      )}
      {result.stderr && (
        <>
          <div style={{ fontSize: 12, marginTop: 8 }}>Error output</div>
          <pre style={{ ...preStyle, color: "#fecaca" }}>{result.stderr}</pre>
        </>
      )}

      {tests.length > 0 && (
        <div style={{ marginTop: 10 }}>
          {tests.map((t) => (
            <details key={t.index} style={{ marginBottom: 6 }} open={!t.passed && !t.hidden}>
              <summary style={{ cursor: "pointer", fontSize: 13 }}>
                {t.passed ? "✅" : "❌"} {t.hidden ? `Hidden test ${t.index}` : `Test ${t.index}`} — {t.verdict}
                {t.time_ms != null ? ` (${t.time_ms} ms)` : ""}
              </summary>
              {t.hidden ? (
                <p style={{ fontSize: 12, margin: "6px 0 0 18px" }}>
                  Inputs and expected outputs of hidden tests are not shown. Think about edge cases: empty or minimal input,
                  negative numbers, duplicates and the largest allowed size.
                </p>
              ) : (
                <div style={{ marginLeft: 18 }}>
                  <div style={{ fontSize: 12 }}>Input</div>
                  <pre style={preStyle}>{t.input}</pre>
                  <div style={{ fontSize: 12 }}>Expected</div>
                  <pre style={preStyle}>{t.expected}</pre>
                  <div style={{ fontSize: 12 }}>Your output</div>
                  <pre style={preStyle}>{t.actual}</pre>
                  {t.stderr && (
                    <>
                      <div style={{ fontSize: 12 }}>Error output</div>
                      <pre style={{ ...preStyle, color: "#fecaca" }}>{t.stderr}</pre>
                    </>
                  )}
                </div>
              )}
            </details>
          ))}
        </div>
      )}
    </div>
  );
}

function ProblemList({ status }) {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api.coding
      .problems(topic, difficulty)
      .then((d) => active && setData(d))
      .catch((e) => active && setError(e.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [topic, difficulty]);

  return (
    <div>
      <PageHeader
        title="Coding Practice"
        subtitle="Write real code, run it against test cases in an isolated sandbox, and earn XP only when every test passes."
        breadcrumbs="Practice / Coding"
      />
      <RunnerBanner status={status} />
      {error && <ErrorMessage message={error} />}
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 12 }}>
        <select className="form-select" style={{ maxWidth: 260 }} value={topic} onChange={(e) => setTopic(e.target.value)} aria-label="Filter by topic">
          <option value="">All topics</option>
          {(data?.topics || []).map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
        <select className="form-select" style={{ maxWidth: 200 }} value={difficulty} onChange={(e) => setDifficulty(e.target.value)} aria-label="Filter by difficulty">
          <option value="">All difficulties</option>
          {(data?.difficulties || []).map((d) => (
            <option key={d} value={d}>{d}</option>
          ))}
        </select>
      </div>
      {data?.difficulty_definitions && (
        <details style={{ marginBottom: 12, fontSize: 13 }}>
          <summary style={{ cursor: "pointer" }}>What do the difficulty levels mean?</summary>
          <ul style={{ margin: "6px 0 0 18px" }}>
            {Object.entries(data.difficulty_definitions).map(([k, v]) => (
              <li key={k}><strong>{k}:</strong> {v}</li>
            ))}
          </ul>
        </details>
      )}
      {loading ? (
        <LoadingState />
      ) : !data || data.problems.length === 0 ? (
        <EmptyState title="No problems match" description="Try clearing the filters." />
      ) : (
        data.problems.map((p) => (
          <button
            key={p.slug}
            type="button"
            className="card"
            onClick={() => navigate(`/coding/${p.slug}`)}
            style={{ display: "flex", width: "100%", textAlign: "left", justifyContent: "space-between", alignItems: "center", padding: 14, marginBottom: 10, cursor: "pointer" }}
          >
            <div>
              <div style={{ fontWeight: 600 }}>{p.title}</div>
              <div style={{ fontSize: 12, opacity: 0.75 }}>
                {p.topic} · {p.languages.map((l) => LANGUAGE_LABELS[l] || l).join(", ")}
              </div>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <span className="badge badge-primary">{p.difficulty}</span>
              <span className="badge">{p.xp_reward} XP</span>
              {p.solved ? <span className="badge badge-success">Solved</span> : p.attempted ? <span className="badge badge-warning">Attempted</span> : null}
            </div>
          </button>
        ))
      )}
    </div>
  );
}

function ProblemView({ slug, status }) {
  const [problem, setProblem] = useState(null);
  const [error, setError] = useState("");
  const [language, setLanguage] = useState("");
  const [codeByLang, setCodeByLang] = useState({});
  const [useCustomInput, setUseCustomInput] = useState(false);
  const [customInput, setCustomInput] = useState("");
  const [busy, setBusy] = useState(""); // "" | "run" | "submit"
  const [result, setResult] = useState(null);
  const [resultKind, setResultKind] = useState("run");
  const [history, setHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);
  const [draftState, setDraftState] = useState("");
  const saveTimer = useRef(null);

  const loadHistory = useCallback(() => {
    api.coding.submissions(slug).then(setHistory).catch(() => setHistory([]));
  }, [slug]);

  useEffect(() => {
    let active = true;
    setProblem(null);
    setResult(null);
    setError("");
    api.coding
      .problem(slug)
      .then((p) => {
        if (!active) return;
        setProblem(p);
        const first = p.languages.includes("python") ? "python" : p.languages[0];
        setLanguage(first);
        const initial = {};
        p.languages.forEach((l) => {
          initial[l] = p.drafts?.[l] ?? p.starter_code?.[l] ?? "";
        });
        setCodeByLang(initial);
      })
      .catch((e) => active && setError(e.message));
    loadHistory();
    return () => {
      active = false;
      clearTimeout(saveTimer.current);
    };
  }, [slug, loadHistory]);

  const code = codeByLang[language] ?? "";
  const langStatus = status?.languages?.[language];
  const canExecute = Boolean(status?.available) && langStatus?.available !== false;

  function onCodeChange(value) {
    setCodeByLang((prev) => ({ ...prev, [language]: value }));
    setDraftState("Unsaved changes");
    clearTimeout(saveTimer.current);
    const lang = language;
    saveTimer.current = setTimeout(() => {
      api.coding
        .saveDraft(slug, { language: lang, source_code: value })
        .then(() => setDraftState("Draft saved"))
        .catch(() => setDraftState("Could not save draft"));
    }, 1500);
  }

  function onKeyDown(e) {
    if (e.key === "Tab") {
      e.preventDefault();
      const el = e.target;
      const { selectionStart: s, selectionEnd: en } = el;
      const next = code.slice(0, s) + "    " + code.slice(en);
      onCodeChange(next);
      requestAnimationFrame(() => {
        el.selectionStart = el.selectionEnd = s + 4;
      });
    }
  }

  function resetToStarter() {
    if (!window.confirm("Replace your code for this language with the empty starter template?")) return;
    onCodeChange(problem.starter_code?.[language] ?? "");
  }

  async function run() {
    if (busy) return;
    setBusy("run");
    setError("");
    try {
      const body = { language, source_code: code };
      if (useCustomInput) body.stdin = customInput;
      const res = await api.coding.run(slug, body);
      setResult(res);
      setResultKind("run");
    } catch (e) {
      setResult(null);
      setError(e.message);
    } finally {
      setBusy("");
    }
  }

  async function submit() {
    if (busy) return;
    setBusy("submit");
    setError("");
    try {
      const res = await api.coding.submit(slug, { language, source_code: code });
      setResult(res);
      setResultKind("submit");
      loadHistory();
      if (res.accepted) setProblem((p) => ({ ...p, solved: true, solution_explanation: res.solution_explanation }));
    } catch (e) {
      setResult(null);
      setError(e.message);
    } finally {
      setBusy("");
    }
  }

  const samples = useMemo(() => problem?.sample_io || [], [problem]);

  if (error && !problem) {
    return (
      <div>
        <Link to="/coding">← All problems</Link>
        <ErrorMessage message={error} />
      </div>
    );
  }
  if (!problem) return <LoadingState />;

  return (
    <div>
      <Link to="/coding" style={{ fontSize: 13 }}>← All problems</Link>
      <PageHeader title={problem.title} subtitle={`${problem.topic} · ${problem.difficulty} · ${problem.xp_reward} XP`} breadcrumbs="Practice / Coding" />
      <RunnerBanner status={status} />
      {problem.solved && <div className="alert alert-success">You have solved this problem.</div>}

      <div className="card" style={{ padding: 16, marginBottom: 12 }}>
        <p style={{ whiteSpace: "pre-wrap" }}>{problem.statement}</p>
        <h4>Input format</h4>
        <p style={{ whiteSpace: "pre-wrap" }}>{problem.input_format}</p>
        <h4>Output format</h4>
        <p style={{ whiteSpace: "pre-wrap" }}>{problem.output_format}</p>
        <h4>Constraints</h4>
        <p style={{ whiteSpace: "pre-wrap" }}>{problem.constraints_text}</p>
        <p style={{ fontSize: 12 }}>Limits: {problem.time_limit_seconds}s time, {problem.memory_limit_mb} MB memory per test.</p>
        {samples.map((s, i) => (
          <div key={i}>
            <h4>Example {i + 1}</h4>
            <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
              <div style={{ flex: 1, minWidth: 180 }}><div style={{ fontSize: 12 }}>Input</div><pre style={preStyle}>{s.input}</pre></div>
              <div style={{ flex: 1, minWidth: 180 }}><div style={{ fontSize: 12 }}>Output</div><pre style={preStyle}>{s.output}</pre></div>
            </div>
            {s.explanation && <p style={{ fontSize: 13 }}>{s.explanation}</p>}
          </div>
        ))}
        {(problem.hints || []).length > 0 && (
          <details>
            <summary style={{ cursor: "pointer" }}>Hints</summary>
            <ul>{problem.hints.map((h, i) => <li key={i}>{h}</li>)}</ul>
          </details>
        )}
        {problem.solution_explanation && (
          <details>
            <summary style={{ cursor: "pointer" }}>Approach (unlocked after solving)</summary>
            <p>{problem.solution_explanation}</p>
          </details>
        )}
      </div>

      <div className="card" style={{ padding: 16 }}>
        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", marginBottom: 8 }}>
          <label htmlFor="lang" style={{ fontSize: 13 }}>Language</label>
          <select id="lang" className="form-select" style={{ maxWidth: 160 }} value={language} onChange={(e) => setLanguage(e.target.value)}>
            {problem.languages.map((l) => (
              <option key={l} value={l}>{LANGUAGE_LABELS[l] || l}{status?.languages?.[l]?.available === false ? " (unavailable)" : ""}</option>
            ))}
          </select>
          <button type="button" className="btn btn-sm" onClick={resetToStarter}>Reset</button>
          <span style={{ fontSize: 12, opacity: 0.7 }}>{draftState}</span>
        </div>
        {language === "java" && <p style={{ fontSize: 12, margin: "0 0 6px" }}>Java: keep the class named <code>Main</code>. Read input from standard input.</p>}

        <textarea
          value={code}
          onChange={(e) => onCodeChange(e.target.value)}
          onKeyDown={onKeyDown}
          spellCheck={false}
          aria-label={`${LANGUAGE_LABELS[language] || language} code editor`}
          style={{ width: "100%", minHeight: 320, fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace", fontSize: 13.5, lineHeight: 1.5, padding: 12, borderRadius: 8, border: "1px solid #cbd5e1", background: "#0f172a", color: "#e2e8f0", tabSize: 4, resize: "vertical" }}
        />

        <label style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 10, fontSize: 13 }}>
          <input type="checkbox" checked={useCustomInput} onChange={(e) => setUseCustomInput(e.target.checked)} />
          Run with my own input instead of the examples
        </label>
        {useCustomInput && (
          <textarea className="form-textarea" rows={3} value={customInput} onChange={(e) => setCustomInput(e.target.value)} placeholder="Standard input for your program" style={{ width: "100%", fontFamily: "monospace", marginTop: 6 }} />
        )}

        <div style={{ display: "flex", gap: 10, marginTop: 12, flexWrap: "wrap" }}>
          <button type="button" className="btn btn-sm" onClick={run} disabled={!canExecute || Boolean(busy) || !code.trim()}>
            {busy === "run" ? "Running…" : useCustomInput ? "Run with my input" : "Run examples"}
          </button>
          <button type="button" className="btn btn-primary btn-sm" onClick={submit} disabled={!canExecute || Boolean(busy) || !code.trim()}>
            {busy === "submit" ? "Judging…" : "Submit"}
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setShowHistory((v) => !v)}>
            Submission history ({history.length})
          </button>
        </div>
        {!canExecute && <p style={{ fontSize: 12, marginTop: 6 }}>Run and Submit are disabled: {langStatus?.reason || status?.message || "execution backend unavailable."}</p>}
        {error && <ErrorMessage message={error} />}
      </div>

      <ResultPanel result={result} kind={resultKind} />

      {showHistory && (
        <div className="card" style={{ padding: 14, marginTop: 12 }}>
          <strong>Your submissions for this problem</strong>
          {history.length === 0 ? (
            <p style={{ fontSize: 13 }}>No submissions yet.</p>
          ) : (
            <table style={{ width: "100%", fontSize: 13, marginTop: 8 }}>
              <thead>
                <tr style={{ textAlign: "left" }}><th>When</th><th>Language</th><th>Verdict</th><th>Tests</th><th>XP</th><th /></tr>
              </thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id}>
                    <td>{new Date(`${h.created_at}Z`).toLocaleString()}</td>
                    <td>{LANGUAGE_LABELS[h.language] || h.language}</td>
                    <td><VerdictBadge verdict={h.verdict} /></td>
                    <td>{h.passed_count}/{h.total_count}</td>
                    <td>{h.xp_awarded}</td>
                    <td>
                      <button type="button" className="btn btn-sm" onClick={() => { setLanguage(h.language); setCodeByLang((p) => ({ ...p, [h.language]: h.source_code })); }}>
                        Load code
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}

export default function CodePractice() {
  const { slug } = useParams();
  const [status, setStatus] = useState(null);

  useEffect(() => {
    api.coding
      .status()
      .then(setStatus)
      .catch((e) => setStatus({ available: false, message: e.message, languages: {} }));
  }, []);

  return slug ? <ProblemView slug={slug} status={status} /> : <ProblemList status={status} />;
}
