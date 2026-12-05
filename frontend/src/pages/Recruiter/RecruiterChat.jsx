import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import { useSpeechInput } from "../../hooks/useSpeechInput";
import { PageHeader, LoadingState, ErrorMessage, EmptyState } from "../../components/CommonComponents";
import "./RecruiterChat.css";

const RECRUITER_MODES = [
  {
    id: "hr",
    category: "behavioral",
    title: "HR Recruiter",
    icon: "🤝",
    badge: "Behavioral",
    desc: "Simulates an HR & cultural fit interview covering self-intro, career aspirations, strengths, teamwork, and conflict resolution.",
    bullets: ["Self-introduction & background", "Core strengths & growth areas", "Teamwork & conflict resolution (STAR)", "Long-term 2-3 year career goals"]
  },
  {
    id: "technical",
    category: "technical",
    title: "Technical Recruiter",
    icon: "💻",
    badge: "🔥 Popular",
    desc: "Rigorous technical probing into your primary language, algorithms, system design, databases, concurrency, and API resilience.",
    bullets: ["Language internals & memory models", "DSA & time/space complexity tradeoffs", "DBMS, relational schemas & SQL indexing", "API resilience & error handling"]
  },
  {
    id: "project",
    category: "technical",
    title: "Project-Based Recruiter",
    icon: "🛠️",
    badge: "🏆 Capstone Ready",
    desc: "Deep architectural evaluation centered around your real projects, technology choices, individual ownership, and bottlenecks.",
    bullets: ["Architecture & framework tradeoffs", "Individual ownership & core modules", "Most difficult technical roadblocks", "Testing, edge cases & version 2.0"]
  },
  {
    id: "resume",
    category: "role",
    title: "Resume-Based Recruiter",
    icon: "📄",
    badge: "ATS Aligned",
    desc: "Walks line-by-line through your uploaded resume, validating education, internships, verified skills, and tangible metrics.",
    bullets: ["90-second executive walkthrough", "Probing highlighted resume skills", "Internship & practical deliverables", "Defending readiness for target role"]
  },
  {
    id: "job_specific",
    category: "role",
    title: "Job-Specific Recruiter",
    icon: "🎯",
    badge: "Custom JD",
    desc: "Simulates an interview mapped directly to a chosen role or pasted job description, identifying skill gaps.",
    bullets: ["Alignment with role requirements", "Role-specific technology stack probing", "Production sprint delivery & team reviews", "30-60-day ramp-up plan"]
  },
  {
    id: "screening",
    category: "behavioral",
    title: "Screening Interview",
    icon: "📞",
    badge: "Fast-Paced",
    desc: "Simulates a fast-paced 15-minute initial recruiter phone screen to assess graduation timeline, broad skills, and availability.",
    bullets: ["Graduation timeline & career goals", "Core primary tech stack comfort", "One major project highlight", "Work preferences & questions"]
  }
];

const RECRUITER_PERSONAS = [
  {
    id: "alex",
    name: "Alex Vance",
    role: "Senior Principal Architect",
    icon: "👨‍💻",
    specialty: "System architecture, memory models, trade-offs & edge cases"
  },
  {
    id: "sophia",
    name: "Sophia Chen",
    role: "VP of People & Culture",
    icon: "👩‍💼",
    specialty: "Behavioral fit, STAR storytelling, cross-functional leadership"
  },
  {
    id: "marcus",
    name: "Marcus Miller",
    role: "Engineering Director",
    icon: "🧑‍🚀",
    specialty: "Pragmatic engineering, product delivery, scaling & resilience"
  }
];

const QUICK_PROMPT_SUGGESTIONS = [
  { label: "💡 STAR Framework", prompt: "I'll structure my answer using the STAR method: Situation, Task, Action, and Result..." },
  { label: "⚡ Detail System Trade-offs", prompt: "When considering trade-offs between performance and maintainability..." },
  { label: "🔍 Ask for Clarification", prompt: "Could you clarify the expected scale and latency requirements for this scenario?" },
  { label: "⏱️ Provide Real-World Deliverable", prompt: "In my recent production project, the specific metric and outcome was..." }
];

export default function RecruiterChat() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  // Setup view states
  const [selectedMode, setSelectedMode] = useState("technical");
  const [modeFilter, setModeFilter] = useState("all");
  const [selectedPersonaId, setSelectedPersonaId] = useState("alex");
  const [targetRole, setTargetRole] = useState("Full Stack Developer");
  const [difficulty, setDifficulty] = useState("Intermediate");
  const [jobDescription, setJobDescription] = useState("");
  const [contextOptions, setContextOptions] = useState({
    use_resume: true,
    use_assessments: true,
    use_projects: true,
    use_career_goal: true,
  });
  const [contextPreview, setContextPreview] = useState(null);

  // Active Session states
  const [session, setSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [expandedFeedbackId, setExpandedFeedbackId] = useState(null);
  const [copiedId, setCopiedId] = useState(null);

  // Voice Interaction states
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);

  // History & Report drawer states
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyList, setHistoryList] = useState([]);
  const [viewingReport, setViewingReport] = useState(false);
  const [roadmapToast, setRoadmapToast] = useState("");
  const [addedSkills, setAddedSkills] = useState({});

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const dictatedRef = useRef(false); // true when the current answer text came (at least partly) from the microphone

  // Speech-to-text goes straight into the editable answer box. Nothing is auto-submitted.
  const speech = useSpeechInput({
    onText: (text) => {
      dictatedRef.current = true;
      setInputText((prev) => (prev.trim() ? `${prev.trim()} ${text}` : text));
      inputRef.current?.focus();
    },
  });

  // Load candidate context preview and session history on mount
  useEffect(() => {
    api.recruiter.getContextPreview()
      .then((data) => {
        setContextPreview(data);
        if (data.target_role) setTargetRole(data.target_role);
      })
      .catch(() => {});

    loadHistory();

    const urlSessionId = searchParams.get("session_id");
    if (urlSessionId) {
      loadSession(urlSessionId);
    }
  }, [searchParams]);

  // Scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isSubmitting]);

  // Text-to-speech for recruiter responses
  useEffect(() => {
    if (voiceEnabled && messages.length > 0) {
      const lastMsg = messages[messages.length - 1];
      if (lastMsg && lastMsg.sender === "recruiter") {
        speakRecruiterText(lastMsg.text);
      }
    }
  }, [messages, voiceEnabled]);

  function speakRecruiterText(text) {
    if (!window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const cleanText = text.replace(/[*_#]/g, "");
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.speak(utterance);
  }

  function handleCopyToClipboard(text, id) {
    if (!text) return;
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2200);
  }

  function handlePromptChipClick(promptText) {
    setInputText((prev) => (prev ? `${prev} ${promptText}` : promptText));
    inputRef.current?.focus();
  }

  async function loadHistory() {
    try {
      const list = await api.recruiter.listSessions();
      setHistoryList(list || []);
    } catch {
      setHistoryList([]);
    }
  }

  async function loadSession(sessionId) {
    setError("");
    try {
      const s = await api.recruiter.getSession(sessionId);
      setSession(s);
      setMessages(s.messages || []);
      if (s.status === "completed" && s.report && Object.keys(s.report).length > 0) {
        setViewingReport(true);
      } else {
        setViewingReport(false);
      }
    } catch (err) {
      setError(err.message || "Unable to load interview session.");
    }
  }

  async function handleStartSession() {
    setError("");
    setIsSubmitting(true);
    try {
      const payload = {
        mode: selectedMode,
        target_role: targetRole,
        difficulty,
        job_description: selectedMode === "job_specific" ? jobDescription : null,
        context_options: contextOptions,
      };
      const res = await api.recruiter.createSession(payload);
      setSession(res);
      setMessages(res.messages || []);
      setViewingReport(false);
      loadHistory();
    } catch (err) {
      setError(err.message || "Failed to start recruiter session.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSendMessage() {
    const text = inputText.trim();
    if (!text || isSubmitting || !session || speech.busy) return; // never send while a take is still being transcribed

    setError("");
    setIsSubmitting(true);
    setInputText("");
    const wasDictated = dictatedRef.current;
    dictatedRef.current = false;

    const optimisticMsg = {
      id: `temp-${Date.now()}`,
      sender: "candidate",
      text,
      timestamp: new Date().toISOString(),
      evaluation: null,
    };
    setMessages((prev) => [...prev, optimisticMsg]);

    try {
      const res = await api.recruiter.sendMessage(session.session_id, {
        message: text,
        is_audio: wasDictated,
      });

      setMessages((prev) => {
        const updated = [...prev];
        const lastIdx = updated.length - 1;
        if (lastIdx >= 0 && updated[lastIdx].sender === "candidate") {
          updated[lastIdx].evaluation = res.evaluation;
        }
        updated.push({
          id: res.message_id,
          sender: "recruiter",
          text: res.text,
          timestamp: res.timestamp,
        });
        return updated;
      });

      setSession((prev) => ({
        ...prev,
        current_turn: res.current_turn,
        status: res.session_status,
      }));

      if (res.session_status === "completed") {
        setTimeout(async () => {
          const finishedSession = await api.recruiter.getSession(session.session_id);
          setSession(finishedSession);
          setViewingReport(true);
          loadHistory();
        }, 1200);
      }
    } catch (err) {
      setError(err.message || "Error submitting response. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleEndSessionEarly() {
    if (!session) return;
    if (!window.confirm("Conclude this interview practice session and generate your comprehensive report?")) return;

    setError("");
    setIsSubmitting(true);
    try {
      const updated = await api.recruiter.endSession(session.session_id);
      setSession(updated);
      setViewingReport(true);
      loadHistory();
    } catch (err) {
      setError(err.message || "Unable to end session.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleAddGapToRoadmap(skillName) {
    if (!session || !skillName) return;
    try {
      const res = await api.recruiter.addRoadmapGap(session.session_id, { skill_name: skillName });
      setRoadmapToast(res.message);
      setAddedSkills((prev) => ({ ...prev, [skillName]: true }));
      setTimeout(() => setRoadmapToast(""), 4500);
    } catch (err) {
      setRoadmapToast(err.message || "Failed to update roadmap.");
      setTimeout(() => setRoadmapToast(""), 4500);
    }
  }

  async function handleDeleteSession(sessionId, e) {
    e.stopPropagation();
    if (!window.confirm("Delete this recruiter interview record permanently?")) return;
    try {
      await api.recruiter.deleteSession(sessionId);
      if (session?.session_id === sessionId) {
        setSession(null);
        setViewingReport(false);
      }
      loadHistory();
    } catch (err) {
      setError(err.message || "Failed to delete session.");
    }
  }

  const currentTurn = session?.current_turn || 0;
  const maxTurns = session?.max_turns || 6;
  const progressPercent = Math.min(100, Math.round((currentTurn / maxTurns) * 100));

  const activePersona = RECRUITER_PERSONAS.find((p) => p.id === selectedPersonaId) || RECRUITER_PERSONAS[0];

  const filteredModes = RECRUITER_MODES.filter((m) => {
    if (modeFilter === "all") return true;
    return m.category === modeFilter;
  });

  const overallReadinessScore = session?.report?.overall_readiness_score || session?.overall_score || 75;

  return (
    <div className="recruiter-container">
      {/* -----------------------------------------------------------------
          Top Hero Bar
          ----------------------------------------------------------------- */}
      <div className="recruiter-hero-header">
        <div>
          <div className="recruiter-eyebrow">
            <span className="recruiter-eyebrow-dot" />
            AI Recruiter 4.0 • Studio Edition
          </div>
          <h1 className="recruiter-main-title">
            Realistic AI Recruiter Studio
          </h1>
          <p className="recruiter-main-subtitle">
            Simulate high-stakes recruiter interviews with live context synchronization, turn-by-turn micro-evaluations, and direct SkillForage ecosystem remediation.
          </p>
        </div>

        {/* Global Action Controls */}
        <div className="hero-controls">
          {session && (
            <button
              className="btn-glass"
              onClick={() => {
                if (window.confirm("Leave current interview and start a new session?")) {
                  setSession(null);
                  setViewingReport(false);
                }
              }}
            >
              ➕ New Setup
            </button>
          )}

          {session && session.status === "completed" && (
            <button
              className={`btn-glass ${viewingReport ? "active" : ""}`}
              onClick={() => setViewingReport(!viewingReport)}
            >
              {viewingReport ? "💬 View Transcript" : "📊 View Report"}
            </button>
          )}

          <button className="btn-glass" onClick={() => setHistoryOpen(true)}>
            📋 History ({historyList.length})
          </button>
        </div>
      </div>

      {error && <ErrorMessage message={error} onDismiss={() => setError("")} />}

      {roadmapToast && (
        <div style={{
          padding: "1rem 1.4rem",
          background: "linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%)",
          border: "1.5px solid #86efac",
          borderRadius: 14,
          color: "#065f46",
          fontWeight: 800,
          display: "flex",
          alignItems: "center",
          gap: "0.75rem",
          boxShadow: "0 8px 24px rgba(16, 185, 129, 0.15)",
          animation: "slideFadeUp 0.3s ease-out"
        }}>
          ✅ {roadmapToast}
        </div>
      )}

      {/* ===================================================================
          1. SETUP VIEW: Mode Selector & Configuration Hub
          =================================================================== */}
      {!session && (
        <div className="setup-card">
          <div className="setup-header-content">
            <div className="setup-icon-bubble">🎙️</div>
            <div className="setup-title-box">
              <h2>Select Recruitment Practice Track</h2>
              <p>
                Each track simulates an authentic recruiter persona tailored to evaluate specific technical and behavioral competencies.
              </p>
            </div>
          </div>

          {/* Track Filter Tabs */}
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1.25rem" }}>
            {[
              { id: "all", label: "✨ All Tracks (6)" },
              { id: "technical", label: "💻 Technical & Architecture" },
              { id: "behavioral", label: "🤝 HR & Culture Fit" },
              { id: "role", label: "🎯 Resume & Job Specific" }
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                className={`btn-glass ${modeFilter === tab.id ? "active" : ""}`}
                style={{ fontSize: "0.82rem", padding: "0.45rem 1rem", borderRadius: 9999 }}
                onClick={() => setModeFilter(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Mode Selector Cards */}
          <div className="mode-grid">
            {filteredModes.map((m) => {
              const isSelected = selectedMode === m.id;
              return (
                <div
                  key={m.id}
                  className={`mode-card ${isSelected ? "selected" : ""}`}
                  onClick={() => setSelectedMode(m.id)}
                >
                  <div className="mode-card-top">
                    <div className="mode-icon-title">
                      <div className="mode-medallion">{m.icon}</div>
                      <span className="mode-title">{m.title}</span>
                    </div>
                    <span className="mode-tag">{m.badge}</span>
                  </div>

                  <p className="mode-description">{m.desc}</p>

                  <ul className="mode-bullets">
                    {m.bullets.map((b, idx) => (
                      <li key={idx}>{b}</li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>

          {/* Configuration Form: Role & Difficulty */}
          <div className="setup-form-grid">
            <div className="setup-form-group">
              <label>🎯 Target Job Role</label>
              <input
                className="setup-input"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                placeholder="e.g. Full Stack Developer, Data Scientist, DevOps Engineer"
              />
            </div>

            <div className="setup-form-group">
              <label>📊 Interview Difficulty</label>
              <div className="difficulty-pills">
                {[
                  { id: "Beginner", label: "🟢 Beginner" },
                  { id: "Intermediate", label: "🟡 Mid-Level" },
                  { id: "Advanced", label: "🔴 Senior" }
                ].map((d) => (
                  <button
                    key={d.id}
                    type="button"
                    className={`diff-btn ${difficulty === d.id ? `active ${d.id.toLowerCase()}` : ""}`}
                    onClick={() => setDifficulty(d.id)}
                  >
                    {d.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Custom JD Input for Job-Specific Mode */}
          {selectedMode === "job_specific" && (
            <div style={{ marginTop: "1.5rem" }}>
              <label style={{ fontSize: "0.88rem", fontWeight: 800, display: "block", marginBottom: 8, color: "#1e293b" }}>
                📋 Paste Job Description or Key Requirements (Optional)
              </label>
              <textarea
                className="form-control"
                rows={4}
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                placeholder="Paste the target job description or required skills. The AI Recruiter will extract competencies and tailor interview questions directly to this role."
                style={{ borderRadius: 14, border: "1.5px solid #cbd5e1", padding: "1rem", fontSize: "0.95rem" }}
              />
            </div>
          )}

          {/* Recruiter Persona Selector */}
          <div style={{ marginTop: "1.75rem" }}>
            <label style={{ fontSize: "0.88rem", fontWeight: 800, color: "#1e293b", display: "flex", alignItems: "center", gap: "0.4rem" }}>
              👤 Select Recruiter Persona & Interviewer Style
            </label>
            <div className="persona-selector-grid">
              {RECRUITER_PERSONAS.map((p) => {
                const isSelected = selectedPersonaId === p.id;
                return (
                  <div
                    key={p.id}
                    className={`persona-pill-card ${isSelected ? "selected" : ""}`}
                    onClick={() => setSelectedPersonaId(p.id)}
                  >
                    <div className="persona-avatar-sm">{p.icon}</div>
                    <div>
                      <div style={{ fontWeight: 800, fontSize: "0.95rem", color: "#0f172a" }}>{p.name}</div>
                      <div style={{ fontSize: "0.78rem", color: "#6a4ff2", fontWeight: 700 }}>{p.role}</div>
                      <div style={{ fontSize: "0.75rem", color: "#64748b", marginTop: 2 }}>{p.specialty}</div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Smart Candidate Intelligence Synchronization Hub */}
          <div className="context-hub-panel">
            <div className="context-hub-header">
              <div className="context-hub-title">
                <span>⚡</span> Candidate Context & Intelligence Synchronization
              </div>
              <span className="context-badge-pulse">
                <span className="context-pulse-dot" />
                Live Synchronization Active
              </span>
            </div>

            <div className="context-toggles-grid">
              <label className="context-checkbox-label">
                <input
                  type="checkbox"
                  checked={contextOptions.use_resume}
                  onChange={(e) => setContextOptions({ ...contextOptions, use_resume: e.target.checked })}
                />
                Sync Uploaded Resume Evidence
              </label>

              <label className="context-checkbox-label">
                <input
                  type="checkbox"
                  checked={contextOptions.use_assessments}
                  onChange={(e) => setContextOptions({ ...contextOptions, use_assessments: e.target.checked })}
                />
                Include Verified Skill Assessments
              </label>

              <label className="context-checkbox-label">
                <input
                  type="checkbox"
                  checked={contextOptions.use_projects}
                  onChange={(e) => setContextOptions({ ...contextOptions, use_projects: e.target.checked })}
                />
                Reference SkillForage Projects
              </label>

              <label className="context-checkbox-label">
                <input
                  type="checkbox"
                  checked={contextOptions.use_career_goal}
                  onChange={(e) => setContextOptions({ ...contextOptions, use_career_goal: e.target.checked })}
                />
                Align with Target Career Goal
              </label>
            </div>

            {/* Resume Skills Preview Chips */}
            {contextPreview?.resume_skills && contextPreview.resume_skills.length > 0 && contextOptions.use_resume && (
              <div className="skill-chips-row">
                <span style={{ fontSize: "0.82rem", fontWeight: 800, color: "#475569" }}>
                  Verified Resume Competencies:
                </span>
                {contextPreview.resume_skills.slice(0, 8).map((s, idx) => (
                  <span key={idx} className="skill-chip">
                    {s}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Launch Button */}
          <div className="launch-cta-wrap">
            <button
              className="launch-btn"
              onClick={handleStartSession}
              disabled={isSubmitting}
            >
              {isSubmitting ? "Initializing AI Recruiter Studio..." : "🚀 Launch Realistic Interview Practice"}
            </button>
          </div>
        </div>
      )}

      {/* ===================================================================
          2. LIVE CHAT EXPERIENCE: Chat Container & Recruiter Avatar
          =================================================================== */}
      {session && !viewingReport && (
        <div className="chat-shell">
          {/* Header */}
          <div className="chat-header">
            <div className="recruiter-profile">
              <div className="avatar-wrapper">
                {activePersona.icon}
                <div className="status-dot" />
              </div>

              <div>
                <div className="recruiter-meta-name">
                  {activePersona.name}
                  <span className="recruiter-badge">✓ {activePersona.role}</span>
                  {isSpeaking && (
                    <div className="sound-waves" title="Speaking response">
                      <div className="sound-bar" />
                      <div className="sound-bar" />
                      <div className="sound-bar" />
                      <div className="sound-bar" />
                    </div>
                  )}
                </div>

                <div className="recruiter-sub">
                  <span>Track: <strong style={{ color: "#0f172a" }}>{RECRUITER_MODES.find((m) => m.id === session.mode)?.title || session.mode}</strong></span>
                  <span>•</span>
                  <span>Target: <strong style={{ color: "#0f172a" }}>{session.target_role}</strong> ({session.difficulty})</span>
                </div>
              </div>
            </div>

            {/* Header Action Tools */}
            <div className="header-actions">
              <div className="progress-pill">
                <span>Turn {currentTurn}/{maxTurns}</span>
                <div className="progress-track">
                  <div className="progress-fill" style={{ width: `${progressPercent}%` }} />
                </div>
              </div>

              <button
                className={`btn-glass ${voiceEnabled ? "active" : ""}`}
                onClick={() => {
                  if (!voiceEnabled) speakRecruiterText("Recruiter voice enabled.");
                  setVoiceEnabled(!voiceEnabled);
                }}
                title="Toggle Text-to-Speech Voice"
              >
                {voiceEnabled ? "🔊 Voice: ON" : "🔇 Voice: OFF"}
              </button>

              {session.status === "in_progress" && (
                <button className="btn-glass" onClick={handleEndSessionEarly}>
                  🏁 End & Report
                </button>
              )}
            </div>
          </div>

          {/* Messages Flow */}
          <div className="chat-messages">
            {messages.map((m, idx) => {
              const isRecruiter = m.sender === "recruiter";
              const evalData = m.evaluation;
              const isLastMessage = idx === messages.length - 1;

              return (
                <div key={m.id || idx} className={`message-row ${isRecruiter ? "recruiter" : "candidate"}`}>
                  <div className="bubble">
                    {m.text}
                  </div>

                  <div className="msg-footer">
                    <span>{m.timestamp ? new Date(m.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "Just now"}</span>
                    {isRecruiter && (
                      <>
                        <button
                          className="msg-action-btn"
                          onClick={() => speakRecruiterText(m.text)}
                          title="Read question aloud"
                        >
                          🔊 Play
                        </button>
                        <button
                          className="msg-action-btn"
                          onClick={() => handleCopyToClipboard(m.text, m.id || idx)}
                          title="Copy question text"
                        >
                          {copiedId === (m.id || idx) ? "✓ Copied!" : "📋 Copy"}
                        </button>
                      </>
                    )}
                  </div>

                  {/* Micro-Evaluation Coaching Card under candidate answers */}
                  {!isRecruiter && evalData && (
                    <div className="feedback-card">
                      <div className="feedback-header">
                        <div className="feedback-header-title">
                          <span>⚡</span> AI Recruiter Micro-Evaluation
                        </div>

                        <div style={{ display: "flex", gap: "0.5rem" }}>
                          <span className={`score-badge-mini ${evalData.communication_score >= 75 ? "high" : evalData.communication_score >= 55 ? "med" : "low"}`}>
                            Comm: {evalData.communication_score}%
                          </span>

                          {evalData.technical_score !== null && (
                            <span className={`score-badge-mini ${evalData.technical_score >= 75 ? "high" : evalData.technical_score >= 55 ? "med" : "low"}`}>
                              Tech: {evalData.technical_score}%
                            </span>
                          )}
                        </div>
                      </div>

                      {expandedFeedbackId === m.id ? (
                        <>
                          <div className="feedback-section strengths">
                            <span className="feedback-section-title">🌟 What Went Well</span>
                            <div>{evalData.what_went_well}</div>
                          </div>

                          {evalData.missing_aspects && (
                            <div className="feedback-section gaps">
                              <span className="feedback-section-title">⚠️ Areas to Strengthen</span>
                              <div>{evalData.missing_aspects}</div>
                            </div>
                          )}

                          <div className="feedback-section coaching">
                            <span className="feedback-section-title">💡 Senior Recruiter Tip</span>
                            <div>{evalData.improvement_tip}</div>
                          </div>

                          {evalData.sample_strong_response && (
                            <div className="sample-response-box">
                              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                                <strong style={{ color: "#6a4ff2", fontSize: "0.8rem", textTransform: "uppercase" }}>
                                  Example Stronger Response:
                                </strong>
                                <button
                                  className="msg-action-btn"
                                  onClick={() => handleCopyToClipboard(evalData.sample_strong_response, `sample-${m.id}`)}
                                >
                                  {copiedId === `sample-${m.id}` ? "✓ Copied!" : "📋 Copy Sample"}
                                </button>
                              </div>
                              "{evalData.sample_strong_response}"
                            </div>
                          )}

                          <button
                            className="btn btn-link btn-sm"
                            style={{ padding: 0, textAlign: "left", fontSize: "0.78rem", marginTop: 4, fontWeight: 700 }}
                            onClick={() => setExpandedFeedbackId(null)}
                          >
                            ▲ Hide micro-evaluation details
                          </button>
                        </>
                      ) : (
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                          <span style={{ fontSize: "0.84rem", color: "#475569" }}>{evalData.what_went_well}</span>
                          <button
                            className="btn btn-link btn-sm"
                            style={{ padding: 0, fontSize: "0.8rem", fontWeight: 700 }}
                            onClick={() => setExpandedFeedbackId(m.id)}
                          >
                            ▼ View Coaching Tip
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Quick Prompt Suggestions when awaiting candidate answer */}
                  {isRecruiter && isLastMessage && session.status === "in_progress" && !isSubmitting && (
                    <div className="quick-prompt-chips">
                      <span style={{ fontSize: "0.74rem", fontWeight: 800, color: "#94a3b8", textTransform: "uppercase" }}>
                        Inspiration:
                      </span>
                      {QUICK_PROMPT_SUGGESTIONS.map((chip, chipIdx) => (
                        <button
                          key={chipIdx}
                          type="button"
                          className="prompt-chip-btn"
                          onClick={() => handlePromptChipClick(chip.prompt)}
                        >
                          {chip.label}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}

            {/* Typing Indicator */}
            {isSubmitting && (
              <div className="typing-indicator">
                <div className="typing-dots">
                  <div className="typing-dot" />
                  <div className="typing-dot" />
                  <div className="typing-dot" />
                </div>
                <span>{activePersona.name} is evaluating your answer and formulating follow-up...</span>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Live dictation status + errors (every failure is shown, none are swallowed) */}
          {(speech.busy || speech.error) && session.status === "in_progress" && (
            <div className="voice-review-box" role="status" aria-live="polite">
              {speech.state === "requesting" && (
                <div className="voice-review-title">🎙️ Waiting for microphone permission… (click the mic again to cancel)</div>
              )}
              {speech.listening && (
                <>
                  <div className="voice-review-title">🔴 Listening… speak your answer, then click the mic to stop.</div>
                  {speech.interim && <div style={{ fontStyle: "italic", color: "#475569" }}>{speech.interim}</div>}
                </>
              )}
              {speech.state === "stopping" && <div className="voice-review-title">Finishing transcription…</div>}
              {speech.error && !speech.busy && (
                <div style={{ color: "#b91c1c", display: "flex", justifyContent: "space-between", gap: "0.75rem" }}>
                  <span>⚠️ {speech.error.message}</span>
                  <button type="button" className="btn-glass" onClick={speech.clearError}>Dismiss</button>
                </div>
              )}
            </div>
          )}

          {/* Floating Input Dock */}
          {session.status === "in_progress" ? (
            <div className="chat-input-bar">
              <button
                type="button"
                className={`mic-btn ${speech.listening ? "recording" : ""}`}
                onClick={speech.toggle}
                aria-pressed={speech.busy}
                aria-label={speech.busy ? "Stop recording" : "Answer using the microphone"}
                title={
                  speech.supported
                    ? speech.busy ? "Stop recording" : "Speak your answer (you can edit the text before sending)"
                    : "Speech input is not supported in this browser. Use Chrome or Edge, or type your answer."
                }
                style={speech.supported ? undefined : { opacity: 0.55 }}
              >
                🎙️
              </button>

              <textarea
                ref={inputRef}
                className="chat-textarea"
                rows={1}
                placeholder="Type your response here... (Press Enter to send, Shift+Enter for new line)"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSendMessage();
                  }
                }}
              />

              <button
                type="button"
                className="send-btn"
                onClick={() => handleSendMessage()}
                disabled={isSubmitting || speech.busy || !inputText.trim()}
                title={speech.busy ? "Stop recording before sending" : undefined}
              >
                Send ➔
              </button>
            </div>
          ) : (
            <div style={{ padding: "1.75rem", background: "linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%)", borderTop: "1px solid #e2e8f0", textAlign: "center" }}>
              <p style={{ margin: "0 0 1rem", fontWeight: 800, fontSize: "1.08rem", color: "#0f172a" }}>
                🎉 Interview practice completed! Explore your comprehensive evaluation and SkillForage recommendations.
              </p>
              <button className="send-btn" style={{ margin: "0 auto" }} onClick={() => setViewingReport(true)}>
                📊 View Comprehensive Recruiter Report
              </button>
            </div>
          )}
        </div>
      )}

      {/* ===================================================================
          3. EXECUTIVE READINESS REPORT DASHBOARD
          =================================================================== */}
      {session && viewingReport && (
        <div className="report-container">
          <div className="report-header-row">
            <div>
              <span className="eco-badge">Final Executive Recruiter Evaluation</span>
              <h2 style={{ fontSize: "2rem", fontWeight: 900, color: "#0f172a", margin: "0.5rem 0 0.35rem", letterSpacing: -0.5 }}>
                Recruitment Readiness Report — {session.target_role}
              </h2>
              <p style={{ fontSize: "0.9rem", color: "#64748b", margin: 0 }}>
                Interviewer: <strong>{activePersona.name}</strong> ({activePersona.role}) · Track: {session.mode.toUpperCase()} · Evaluated on {new Date(session.updated_at).toLocaleDateString()} · {session.report?.total_questions_asked || currentTurn} Questions Analyzed
              </p>
            </div>

            <div style={{ display: "flex", gap: "0.6rem" }}>
              <button className="btn-glass" onClick={() => window.print()}>
                🖨️ Print Report
              </button>
              <button className="btn-glass" onClick={() => setViewingReport(false)}>
                💬 View Transcript
              </button>
            </div>
          </div>

          {/* Hero Score Cards */}
          <div className="report-hero-grid">
            <div className="score-hero-card primary">
              <div className="score-number">{overallReadinessScore}%</div>
              <div className="score-label">Overall Readiness Score</div>
              <span className={`verdict-chip ${overallReadinessScore >= 80 ? "strong" : "promising"}`}>
                {overallReadinessScore >= 80 ? "🟢 Strong Hire Candidate" : "🟡 Solid Candidate • Targeted Review"}
              </span>
            </div>

            <div className="score-hero-card">
              <div className="score-number" style={{ color: "#0ea5e9" }}>
                {session.report?.communication_score || session.communication_score || 72}%
              </div>
              <div className="score-label">Communication Score (out of 100)</div>
              <span style={{ fontSize: "0.78rem", color: "#64748b", marginTop: 4 }}>
                Evaluated on clarity, brevity & STAR structure
              </span>
            </div>

            {session.report?.technical_score !== null && (
              <div className="score-hero-card">
                <div className="score-number" style={{ color: "#8b5cf6" }}>
                  {session.report?.technical_score || session.technical_score || 70}%
                </div>
                <div className="score-label">Technical Score (out of 100)</div>
                <span style={{ fontSize: "0.78rem", color: "#64748b", marginTop: 4 }}>
                  Evaluated on accuracy, depth & trade-offs
                </span>
              </div>
            )}
          </div>

          {/* Transparent Rubric Breakdown */}
          <h3 style={{ fontSize: "1.25rem", fontWeight: 900, color: "#0f172a", marginTop: "1.5rem" }}>
            Transparent Rubric Breakdown
          </h3>

          <div className="rubric-grid">
            {/* Communication Breakdown */}
            <div className="rubric-card">
              <div className="rubric-card-title">
                <span>🗣️</span> Communication Rubric
              </div>
              {Object.entries(session.report?.communication_breakdown || {}).map(([crit, val]) => (
                <div key={crit} className="rubric-bar-item">
                  <div className="rubric-bar-header">
                    <span style={{ textTransform: "capitalize" }}>{crit.replace("_", " ")}</span>
                    <strong>{val}%</strong>
                  </div>
                  <div className="rubric-bar-track">
                    <div className="rubric-bar-fill" style={{ width: `${val}%` }} />
                  </div>
                </div>
              ))}
            </div>

            {/* Technical Breakdown */}
            {session.report?.technical_breakdown && (
              <div className="rubric-card">
                <div className="rubric-card-title">
                  <span>⚙️</span> Technical Rubric
                </div>
                {Object.entries(session.report?.technical_breakdown || {}).map(([crit, val]) => (
                  <div key={crit} className="rubric-bar-item">
                    <div className="rubric-bar-header">
                      <span style={{ textTransform: "capitalize" }}>{crit.replace("_", " ")}</span>
                      <strong>{val}%</strong>
                    </div>
                    <div className="rubric-bar-track">
                      <div className="rubric-bar-fill" style={{ width: `${val}%`, background: "linear-gradient(90deg, #0ea5e9, #7c63ff)" }} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Strengths & Growth Areas */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: "1.5rem", marginTop: "1rem" }}>
            <div style={{ background: "#f0fdf4", border: "1.5px solid #86efac", borderRadius: 20, padding: "1.6rem" }}>
              <h4 style={{ color: "#166534", margin: "0 0 1rem", fontSize: "1.1rem", fontWeight: 900, display: "flex", alignItems: "center", gap: "0.5rem" }}>
                🌟 Key Demonstrated Strengths
              </h4>
              <ul style={{ margin: 0, paddingLeft: "1.25rem", fontSize: "0.92rem", color: "#14532d", lineHeight: 1.7 }}>
                {(session.report?.demonstrated_strengths || []).map((s, idx) => (
                  <li key={idx} style={{ marginBottom: 6 }}>{s}</li>
                ))}
              </ul>
            </div>

            <div style={{ background: "#fffbeb", border: "1.5px solid #fde047", borderRadius: 20, padding: "1.6rem" }}>
              <h4 style={{ color: "#854d0e", margin: "0 0 1rem", fontSize: "1.1rem", fontWeight: 900, display: "flex", alignItems: "center", gap: "0.5rem" }}>
                🎯 Concepts Requiring Improvement
              </h4>
              <ul style={{ margin: 0, paddingLeft: "1.25rem", fontSize: "0.92rem", color: "#713f12", lineHeight: 1.7 }}>
                {(session.report?.concepts_requiring_improvement || []).map((g, idx) => (
                  <li key={idx} style={{ marginBottom: 6 }}>{g}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Skills Not Sufficiently Demonstrated with Add to Roadmap */}
          {session.report?.skills_not_sufficiently_demonstrated && session.report.skills_not_sufficiently_demonstrated.length > 0 && (
            <div style={{ marginTop: "2rem", padding: "1.75rem", background: "#f8fafc", borderRadius: 20, border: "1.5px solid #e2e8f0" }}>
              <h4 style={{ fontSize: "1.05rem", fontWeight: 800, margin: "0 0 0.5rem", color: "#0f172a" }}>
                ⚠️ Skills Not Sufficiently Demonstrated
              </h4>
              <p style={{ fontSize: "0.88rem", color: "#64748b", margin: "0 0 1.25rem" }}>
                These skills were not fully demonstrated in the conversation. Click to add them as high-priority milestones to your active SkillForage Roadmap:
              </p>
              <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                {session.report.skills_not_sufficiently_demonstrated.map((skill, idx) => {
                  const isAdded = addedSkills[skill];
                  return (
                    <button
                      key={idx}
                      className={isAdded ? "btn btn-primary btn-sm" : "btn btn-secondary btn-sm"}
                      style={{ borderRadius: 10, fontWeight: 700 }}
                      onClick={() => handleAddGapToRoadmap(skill)}
                      disabled={isAdded}
                      title="Add to your active SkillForage Roadmap"
                    >
                      {isAdded ? `✓ Added ${skill} to Roadmap` : `➕ Add ${skill} to Roadmap`}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* SkillForage Ecosystem Recommendations */}
          <h3 style={{ fontSize: "1.25rem", fontWeight: 900, color: "#0f172a", marginTop: "2.5rem" }}>
            🔗 Connected SkillForage Ecosystem Recommendations
          </h3>
          <p style={{ fontSize: "0.92rem", color: "#64748b", margin: "0.2rem 0 1rem" }}>
            Curated resources to close identified gaps and master technical concepts before actual interviews.
          </p>

          <div className="eco-grid">
            {/* Learning Hub Lessons */}
            {(session.report?.recommended_lessons || []).map((l) => (
              <div key={l.id} className="eco-card">
                <div>
                  <span className="eco-badge">📚 Learning Hub</span>
                  <h4 style={{ fontSize: "1.05rem", margin: "0.6rem 0 0.4rem", color: "#0f172a", fontWeight: 800 }}>{l.title}</h4>
                  <p style={{ fontSize: "0.84rem", color: "#64748b", margin: 0 }}>
                    {l.category} · {l.difficulty} · ~{l.estimated_minutes} min
                  </p>
                </div>
                <Link to={l.url} className="btn btn-secondary btn-sm" style={{ width: "100%", textAlign: "center", borderRadius: 10, fontWeight: 700 }}>
                  Start Lesson ➔
                </Link>
              </div>
            ))}

            {/* Coding Challenges */}
            {(session.report?.recommended_challenges || []).map((c) => (
              <div key={c.id} className="eco-card">
                <div>
                  <span className="eco-badge" style={{ background: "#fef3c7", color: "#b45309" }}>💻 Coding Challenge</span>
                  <h4 style={{ fontSize: "1.05rem", margin: "0.6rem 0 0.4rem", color: "#0f172a", fontWeight: 800 }}>{c.title}</h4>
                  <p style={{ fontSize: "0.84rem", color: "#64748b", margin: 0 }}>
                    Difficulty: {c.difficulty} · +{c.points} XP
                  </p>
                </div>
                <Link to={c.url} className="btn btn-secondary btn-sm" style={{ width: "100%", textAlign: "center", borderRadius: 10, fontWeight: 700 }}>
                  Solve Challenge ➔
                </Link>
              </div>
            ))}

            {/* Guided Projects */}
            {(session.report?.recommended_projects || []).map((p) => (
              <div key={p.id} className="eco-card">
                <div>
                  <span className="eco-badge" style={{ background: "#e0f2fe", color: "#0369a1" }}>🛠️ Guided Project</span>
                  <h4 style={{ fontSize: "1.05rem", margin: "0.6rem 0 0.4rem", color: "#0f172a", fontWeight: 800 }}>{p.title}</h4>
                  <p style={{ fontSize: "0.84rem", color: "#64748b", margin: 0 }}>
                    Difficulty: {p.difficulty} · Full-Stack Project
                  </p>
                </div>
                <Link to={p.url || "/projects"} className="btn btn-secondary btn-sm" style={{ width: "100%", textAlign: "center", borderRadius: 10, fontWeight: 700 }}>
                  Build Project ➔
                </Link>
              </div>
            ))}

            {/* Curated YouTube Video */}
            {(session.report?.recommended_youtube || []).slice(0, 1).map((y, idx) => (
              <div key={idx} className="eco-card">
                <div>
                  <span className="eco-badge" style={{ background: "#fee2e2", color: "#b91c1c" }}>🎥 YouTube Masterclass</span>
                  <h4 style={{ fontSize: "1.05rem", margin: "0.6rem 0 0.4rem", color: "#0f172a", fontWeight: 800 }}>{y.title}</h4>
                  <p style={{ fontSize: "0.84rem", color: "#64748b", margin: 0 }}>
                    Channel: {y.channel || "Official Tutorial"}
                  </p>
                </div>
                <a href={y.url} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm" style={{ width: "100%", textAlign: "center", borderRadius: 10, fontWeight: 700 }}>
                  Watch Video ↗
                </a>
              </div>
            ))}
          </div>

          {/* Next Recommended Practice Mode */}
          <div style={{ marginTop: "2.5rem", padding: "1.75rem", background: "linear-gradient(135deg, #f3f0ff 0%, #ede9fe 100%)", border: "1.5px solid #d2c8ff", borderRadius: 20 }}>
            <h4 style={{ color: "#2f2478", margin: "0 0 0.5rem", fontSize: "1.1rem", fontWeight: 900 }}>
              🚀 Recommended Next Practice:
            </h4>
            <p style={{ fontSize: "0.95rem", color: "#563fd4", margin: "0 0 1.25rem", lineHeight: 1.6 }}>
              {session.report?.next_practice_recommendation}
            </p>
            <button
              className="launch-btn"
              style={{ height: 48, fontSize: "0.95rem" }}
              onClick={() => {
                setSession(null);
                setViewingReport(false);
              }}
            >
              Start Another Interview Practice ➔
            </button>
          </div>

          <p style={{ fontSize: "0.82rem", color: "#94a3b8", marginTop: "2rem", textAlign: "center" }}>
            {session.report?.disclaimer}
          </p>
        </div>
      )}

      {/* ===================================================================
          4. HISTORY DRAWER MODAL
          =================================================================== */}
      {historyOpen && (
        <>
          <div className="history-drawer-backdrop" onClick={() => setHistoryOpen(false)} />
          <div className="history-drawer">
            <div className="history-header">
              <h3 style={{ fontSize: "1.2rem", fontWeight: 900, margin: 0, color: "#0f172a" }}>
                Previous Interview Sessions
              </h3>
              <button className="btn btn-secondary btn-sm" onClick={() => setHistoryOpen(false)}>✕</button>
            </div>

            <div className="history-list">
              {historyList.length === 0 ? (
                <EmptyState title="No previous sessions" description="Completed recruiter interviews will appear here." />
              ) : (
                historyList.map((h) => (
                  <div
                    key={h.session_id}
                    className="history-item"
                    onClick={() => {
                      loadSession(h.session_id);
                      setHistoryOpen(false);
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                      <span style={{ fontWeight: 800, fontSize: "0.96rem", color: "#0f172a" }}>
                        {RECRUITER_MODES.find((m) => m.id === h.mode)?.title || h.mode}
                      </span>
                      <button
                        style={{ background: "none", border: "none", color: "#ef4444", cursor: "pointer", fontSize: "1rem" }}
                        onClick={(e) => handleDeleteSession(h.session_id, e)}
                        title="Delete session"
                      >
                        🗑️
                      </button>
                    </div>

                    <div style={{ fontSize: "0.85rem", color: "#64748b" }}>
                      {h.target_role} ({h.difficulty}) · {h.message_count} messages
                    </div>

                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 10 }}>
                      <span style={{ fontSize: "0.78rem", color: "#94a3b8" }}>
                        {new Date(h.created_at).toLocaleDateString()}
                      </span>
                      <span style={{ fontWeight: 800, fontSize: "0.86rem", color: "#6a4ff2" }}>
                        {h.overall_score > 0 ? `${h.overall_score}% Readiness` : "In Progress"}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
