
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../../api/client";
import {
  ErrorMessage,
  LoadingState,
  PageHeader,
} from "../../components/CommonComponents";

export default function LessonDetail() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [lesson, setLesson] = useState(null);
  const [answer, setAnswer] = useState("");
  const [quizResult, setQuizResult] = useState(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function loadLesson() {
    setError("");

    try {
      const result = await api.learning.get(id);
      setLesson(result);
    } catch (e) {
      setError(e.message || "Unable to load this lesson.");
    }
  }

  useEffect(() => {
    loadLesson();
  }, [id]);

  async function submitQuiz(e) {
    e.preventDefault();

    if (!answer) {
      setError("Choose an answer before submitting the quiz.");
      return;
    }

    setSubmitting(true);
    setError("");

    try {
      const result = await api.learning.submitQuiz(id, {
        selected_answer: answer,
        time_spent_minutes: Math.max(1, lesson.estimated_minutes || 1),
      });

      setQuizResult(result);
      await loadLesson();
    } catch (e) {
      setError(e.message || "Quiz submission failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function toggleBookmark() {
    try {
      const nextValue = !lesson.is_bookmarked;

      await api.learning.toggleBookmark(id, {
        is_bookmarked: nextValue,
      });

      setLesson((current) => ({
        ...current,
        is_bookmarked: nextValue,
      }));
    } catch (e) {
      setError(e.message || "Unable to update bookmark.");
    }
  }

  if (!lesson && !error) return <LoadingState />;

  if (error && !lesson) {
    return (
      <ErrorMessage
        message={error}
        onRetry={loadLesson}
      />
    );
  }

  if (!lesson) return null;

  const quiz = lesson.quiz || {};
  const resources = lesson.external_resources || [];

  const youtubeSearch = `https://www.youtube.com/results?search_query=${encodeURIComponent(
    `${lesson.skill_category} ${lesson.title} tutorial for beginners`
  )}`;

  return (
    <div>
      <PageHeader
        title={lesson.title}
        subtitle={`${lesson.skill_category} · ${lesson.difficulty} · ${lesson.estimated_minutes} minutes`}
        breadcrumbs="Learn / Lessons / Study"
      />

      {error && <ErrorMessage message={error} onRetry={loadLesson} />}

      <div
        className="card"
        style={{
          padding: 18,
          marginBottom: 16,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 12,
        }}
      >
        <div>
          <strong>
            {lesson.is_completed
              ? "✓ Lesson completed"
              : "Your learning session"}
          </strong>
          <p style={{ marginBottom: 0, fontSize: 13, opacity: 0.75 }}>
            Pass the quiz to complete this lesson.
          </p>
        </div>

        <button
          className="btn btn-secondary btn-sm"
          onClick={toggleBookmark}
        >
          {lesson.is_bookmarked ? "★ Bookmarked" : "☆ Save lesson"}
        </button>
      </div>

      <div className="card" style={{ padding: 22, marginBottom: 18 }}>
        <h2 style={{ marginTop: 0 }}>📘 Learn the concept</h2>

        <div
          style={{
            whiteSpace: "pre-wrap",
            overflowWrap: "anywhere",
            fontSize: 15,
            lineHeight: 1.85,
          }}
        >
          {lesson.content_markdown || "Study content will appear here."}
        </div>
      </div>

      <div className="card" style={{ padding: 20, marginBottom: 18 }}>
        <h2 style={{ marginTop: 0 }}>▶ Video learning</h2>

        <p style={{ lineHeight: 1.7 }}>
          Prefer learning visually? Find tutorials matching this exact topic.
          Choose a video and follow along with the lesson.
        </p>

        <a
          href={youtubeSearch}
          target="_blank"
          rel="noreferrer"
          className="btn btn-primary"
          style={{ display: "inline-block", textDecoration: "none" }}
        >
          Search YouTube tutorials ↗
        </a>
      </div>

      <div className="card" style={{ padding: 20, marginBottom: 18 }}>
        <h2 style={{ marginTop: 0 }}>🧠 Check your understanding</h2>

        {quiz.question ? (
          <form onSubmit={submitQuiz}>
            <p style={{ fontSize: 16, lineHeight: 1.7 }}>
              {quiz.question}
            </p>

            {(quiz.options || []).map((option, index) => (
              <label
                key={option}
                style={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: 10,
                  padding: 12,
                  marginTop: 8,
                  border: "1px solid var(--border-color, #e5e7eb)",
                  borderRadius: 10,
                  cursor: "pointer",
                }}
              >
                <input
                  type="radio"
                  name="lesson-quiz"
                  value={option}
                  checked={answer === option}
                  onChange={() => setAnswer(option)}
                  style={{ marginTop: 4 }}
                />

                <span>
                  <strong>{String.fromCharCode(65 + index)}.</strong>{" "}
                  {option}
                </span>
              </label>
            ))}

            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
              style={{ marginTop: 16 }}
            >
              {submitting ? "Checking answer..." : "Submit answer"}
            </button>
          </form>
        ) : (
          <p>No quiz is available for this lesson yet.</p>
        )}

        {quizResult && (
          <div
            className={`alert ${
              quizResult.is_correct ? "alert-success" : "alert-danger"
            }`}
            style={{ marginTop: 16 }}
          >
            <strong>
              {quizResult.is_correct ? "Correct! 🎉" : "Not quite — try again."}
            </strong>

            <p style={{ marginBottom: 4 }}>
              {quizResult.message}
            </p>

            {quizResult.explanation && (
              <p style={{ marginBottom: 4 }}>
                {quizResult.explanation}
              </p>
            )}

            {quizResult.lesson_completed && (
              <p style={{ marginBottom: 0 }}>
                Your lesson has been marked complete.
              </p>
            )}
          </div>
        )}
      </div>

      <div className="card" style={{ padding: 20 }}>
        <h2 style={{ marginTop: 0 }}>🔗 Additional study resources</h2>

        {resources.length === 0 ? (
          <p>No additional resources are listed for this lesson yet.</p>
        ) : (
          <div style={{ display: "grid", gap: 12 }}>
            {resources.map((resource, index) => (
              <div
                key={`${resource.url}-${index}`}
                style={{
                  padding: 12,
                  border: "1px solid var(--border-color, #e5e7eb)",
                  borderRadius: 10,
                }}
              >
                <a
                  href={resource.url}
                  target="_blank"
                  rel="noreferrer"
                >
                  {resource.title || resource.url} ↗
                </a>

                <div style={{ fontSize: 12, opacity: 0.7, marginTop: 5 }}>
                  {resource.type || "External resource"}
                </div>
              </div>
            ))}
          </div>
        )}

        <button
          className="btn btn-secondary"
          style={{ marginTop: 18 }}
          onClick={() => navigate("/learning")}
        >
          ← Back to Learning Hub
        </button>
      </div>
    </div>
  );
}