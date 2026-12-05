import { useEffect, useState } from "react";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { DEGREES, BRANCHES, YEARS } from "../../constants/academic";

export default function ProfileSettings() {
  const { refreshUser } = useAuth();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    api.profile
      .get()
      .then((p) => {
        if (!cancelled) {
          setProfile({
            username: p.username || "",
            email: p.email || "",
            degree: p.degree || DEGREES[0],
            branch: p.branch || BRANCHES[0],
            year: String(p.year || 1),
          });
        }
      })
      .catch((e) => {
        if (!cancelled) setError(e.message || "Could not load your profile.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function updateField(event) {
    const { name, value } = event.target;
    setProfile((current) => ({ ...current, [name]: value }));
    setSaved(false);
    setError("");
  }

  async function saveProfile(event) {
    event.preventDefault();
    const username = profile.username.trim();
    if (username.length < 2) {
      setError("Username must be at least 2 characters.");
      return;
    }
    setSaving(true);
    setError("");
    setSaved(false);
    try {
      const updated = await api.profile.update({
        username,
        degree: profile.degree,
        branch: profile.branch,
        year: Number(profile.year),
      });
      setProfile((c) => ({ ...c, username: updated.username }));
      await refreshUser(); // keep the rest of the app (sidebar, dashboard) in sync
      setSaved(true);
    } catch (e) {
      setError(e.message || "Could not save your profile.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <main style={styles.page}>
      <header style={styles.hero}>
        <span className="avatar" style={{ width: 64, height: 64, fontSize: 26 }}>{(profile?.username || "S").charAt(0).toUpperCase()}</span>
        <h1 style={styles.heading}>Profile Settings</h1>
        <p style={styles.subtitle}>
          Manage your student details and personalize your learning journey.
        </p>
      </header>

      {loading && <p role="status">Loading your profile…</p>}

      {!loading && !profile && (
        <p role="alert" style={{ color: "#b91c1c" }}>{error || "Profile unavailable."}</p>
      )}

      {profile && (
        <form onSubmit={saveProfile} style={styles.card}>
          <h2 style={styles.sectionTitle}>Personal & Academic Details</h2>

          <label style={styles.label}>
            Username
            <input
              name="username"
              value={profile.username}
              onChange={updateField}
              style={styles.input}
              minLength={2}
              maxLength={100}
              required
            />
          </label>

          <label style={styles.label}>
            Email address (cannot be changed)
            <input name="email" type="email" value={profile.email} style={styles.input} readOnly disabled />
          </label>

          <label style={styles.label}>
            Degree
            <select name="degree" value={profile.degree} onChange={updateField} style={styles.input}>
              {DEGREES.map((d) => <option key={d}>{d}</option>)}
            </select>
          </label>

          <label style={styles.label}>
            Branch / Stream
            <select name="branch" value={profile.branch} onChange={updateField} style={styles.input}>
              {BRANCHES.map((b) => <option key={b}>{b}</option>)}
            </select>
          </label>

          <label style={styles.label}>
            Year of study
            <select name="year" value={profile.year} onChange={updateField} style={styles.input}>
              {YEARS.map((y) => <option key={y} value={y}>Year {y}</option>)}
            </select>
          </label>

          <button type="submit" style={styles.button} disabled={saving}>
            {saving ? "Saving…" : "Save Profile"}
          </button>

          {saved && (
            <p role="status" style={styles.success}>
              Profile saved to your account. ✅
            </p>
          )}
          {error && (
            <p role="alert" style={{ color: "#b91c1c", marginTop: 16 }}>{error}</p>
          )}

          <p style={styles.note}>
            Your degree, branch and year personalise career matches and roadmaps. They are saved to your
            SkillForage account, so they persist across devices and sessions.
          </p>
        </form>
      )}
    </main>
  );
}

const styles = {
  page: {
    maxWidth: 900,
    margin: "0 auto",
    padding: "6px 0 28px",
    color: "var(--text-primary, #20213a)",
    fontFamily: "Inter, system-ui, sans-serif",
  },
  hero: {
    padding: 28,
    borderRadius: 22,
    color: "#fff",
    background: "var(--grad-hero)",
    boxShadow: "0 18px 44px rgba(91, 61, 240, 0.3)",
    marginBottom: 24,
  },
  eyebrow: { fontSize: 12, letterSpacing: 1.5, fontWeight: 700 },
  heading: { fontSize: 28, margin: "12px 0 4px", color: "#fff", fontWeight: 800 },
  subtitle: { lineHeight: 1.7, marginBottom: 0, color: "rgba(255,255,255,.85)" },
  card: {
    padding: 26,
    borderRadius: 20,
    border: "1px solid var(--neutral-200)",
    background: "#fff",
    boxShadow: "var(--shadow-sm)",
  },
  sectionTitle: { fontSize: 19, marginTop: 0, marginBottom: 22 },
  label: {
    display: "block",
    fontSize: 14,
    fontWeight: 600,
    marginBottom: 18,
  },
  input: {
    display: "block",
    width: "100%",
    boxSizing: "border-box",
    padding: "12px 14px",
    marginTop: 8,
    border: "1px solid var(--border-color, #d1d5db)",
    borderRadius: 12,
    fontSize: 14,
    background: "var(--input-bg, #fff)",
    color: "var(--text-primary, #20213a)",
  },
  button: {
    border: 0,
    borderRadius: 10,
    padding: "13px 20px",
    color: "#fff",
    background: "var(--grad-brand)",
    boxShadow: "0 6px 18px rgba(106,79,242,.35)",
    fontWeight: 700,
    cursor: "pointer",
  },
  success: { color: "#15803d", marginTop: 16 },
  note: { fontSize: 12, lineHeight: 1.6, color: "#6b7280", marginTop: 20 },
};