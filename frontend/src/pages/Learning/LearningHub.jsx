
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import {
  EmptyState,
  ErrorMessage,
  LoadingState,
  PageHeader,
  ProgressBar,
  StatCard,
} from "../../components/CommonComponents";
import Icon from "../../components/Icon";
import NeonStudent from "../../components/NeonStudent";

export default function LearningHub() {
  const [lessons, setLessons] = useState([]);
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [bookmarked, setBookmarked] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  async function load() {
    setLoading(true);
    setError("");

    try {
      const result = await api.learning.list(
        category,
        difficulty,
        bookmarked
      );
      setLessons(Array.isArray(result) ? result : []);
    } catch (e) {
      setError(e.message || "Unable to load lessons.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [category, difficulty, bookmarked]);

  const filteredLessons = lessons.filter((lesson) =>
    `${lesson.title} ${lesson.skill_category}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  const completed = lessons.filter((lesson) => lesson.is_completed).length;
  const percent = lessons.length
    ? Math.round((completed / lessons.length) * 100)
    : 0;

  if (loading) return <LoadingState />;

  const TONES = ["violet", "blue", "cyan", "pink", "green", "orange"];
  const toneFor = (cat = "") => TONES[[...cat].reduce((n, c) => n + c.charCodeAt(0), 0) % TONES.length];

  return (
    <div>
      <PageHeader
        title="Learning Hub"
        subtitle="Personalized lessons to help you upskill. Learn a skill, practise it, pass the quiz, and track your progress."
        breadcrumbs="Learn / Learning Hub"
      />
      <div className="split">
        <div>
          <div className="grid-3" style={{ marginBottom: 20 }}>
            <StatCard title="Available lessons" value={lessons.length} icon="book" tone="blue" />
            <StatCard title="Lessons completed" value={completed} icon="check" tone="green" />
            <StatCard title="Completion progress" value={`${percent}%`} icon="trend" tone="violet" />
          </div>
          <div style={{ marginBottom: 20 }}><ProgressBar percentage={percent} /></div>

          {error && <ErrorMessage message={error} onRetry={load} />}

          <div className="card" style={{ padding: 18, marginBottom: 20 }}>
            <h3 style={{ marginBottom: 12, fontSize: 15 }}>Find your next lesson</h3>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12, alignItems: "center" }}>
              <div className="search-field">
                <Icon name="search" size={18} />
                <input className="form-control" placeholder="Search lessons" value={search} onChange={(e) => setSearch(e.target.value)} />
              </div>
              <select className="form-select" value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="">All skills</option>
                {["Python", "SQL", "DSA", "DBMS", "OOP", "Web", "Statistics/Data Analysis", "Problem Solving"].map((item) => (
                  <option key={item} value={item}>{item}</option>
                ))}
              </select>
              <select className="form-select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option value="">All difficulties</option>
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
              <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 14 }}>
                <input type="checkbox" checked={bookmarked} onChange={(e) => setBookmarked(e.target.checked)} /> Bookmarks only
              </label>
            </div>
          </div>

          {filteredLessons.length === 0 ? (
            <EmptyState title="No lessons found" description="Try another search or clear your filters." />
          ) : (
            <div className="grid-2">
              {filteredLessons.map((lesson) => (
                <div key={lesson.id} className="card card-hover" style={{ padding: 18, display: "flex", flexDirection: "column", gap: 12 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                    <span className={`icon-tile tone-${toneFor(lesson.skill_category)}`}><Icon name="book" size={22} /></span>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <h3 style={{ fontSize: 15 }}>{lesson.title}</h3>
                      <p style={{ fontSize: 12.5, color: "var(--neutral-500)" }}>{lesson.difficulty} · {lesson.estimated_minutes} min</p>
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <span className="badge badge-neutral">{lesson.skill_category}</span>
                    <span className={`badge ${lesson.is_completed ? "badge-success" : "badge-primary"}`}>{lesson.is_completed ? "✓ Completed" : "Not completed"}</span>
                  </div>
                  <p style={{ fontSize: 13.5, lineHeight: 1.6, flex: 1, color: "var(--neutral-600)" }}>
                    Study the concept, explore learning resources, and complete the quiz to verify your understanding.
                  </p>
                  <div style={{ display: "flex", gap: 8 }}>
                    <Link to={`/learning/${lesson.id}`} className="btn btn-primary btn-sm" style={{ flex: 1 }}>
                      {lesson.is_completed ? "Review lesson" : "Start learning"}
                    </Link>
                    <a
                      href={`https://www.youtube.com/results?search_query=${encodeURIComponent(`${lesson.skill_category} ${lesson.title} tutorial`)}`}
                      target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm" title="Find YouTube tutorials"
                    >
                      <Icon name="play" size={15} /> Videos
                    </a>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <aside className="promo-card">
          <NeonStudent className="art" showNotes={false} />
          <h3>Learn today. Build tomorrow.</h3>
          <p>Finish lessons, pass the quizzes and your progress is saved to your account.</p>
          <Link to="/roadmap" className="btn btn-sm">View your roadmap</Link>
        </aside>
      </div>
    </div>
  );
}
