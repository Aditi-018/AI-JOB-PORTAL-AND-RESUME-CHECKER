import { CircleCheck, CircleX, FileUp, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { ErrorNote, ScoreRing, Spinner } from "../components/bits.jsx";
import { timeAgo } from "../lib/format.js";

// Must mirror RUBRIC_WEIGHTS in backend/app/ai/analyzer.py.
const RUBRIC = [
  { key: "impact", label: "Impact", weight: 35 },
  { key: "skills_relevance", label: "Skills fit", weight: 30 },
  { key: "ats_readiness", label: "ATS readiness", weight: 20 },
  { key: "clarity", label: "Clarity", weight: 15 },
];

const PRIORITY = { high: "Fix first", medium: "Worth doing", low: "Polish" };

function Review({ resume }) {
  const a = resume.analysis;
  return (
    <article className="review">
      <header className="card review-head">
        <ScoreRing value={a.overall_score} size={136} label="Overall resume score" />
        <div>
          <h2 className="review-name">{a.candidate_name || resume.filename}</h2>
          <p className="review-headline">{a.headline}</p>
          <p className="muted small">
            {resume.filename}, reviewed {timeAgo(resume.created_at)}
            {resume.target_role && <> for the role “{resume.target_role}”</>}
          </p>
        </div>
      </header>

      <section aria-label="How the score is built">
        <div className="rubric">
          {RUBRIC.map(({ key, label, weight }) => (
            <div key={key} className="card rubric-card">
              <p className="rubric-label">
                {label} <span className="chip">{weight}%</span>
              </p>
              <p className="rubric-score">
                {a[key].score}
                <small> of 10</small>
              </p>
              <span className="bar" aria-hidden="true">
                <span style={{ width: `${a[key].score * 10}%` }} />
              </span>
              <p className="rubric-reason">{a[key].reason}</p>
            </div>
          ))}
        </div>
        <p className="muted small rubric-note">
          The model scores four criteria out of 10. The overall score is their weighted sum, calculated by the app.
        </p>
      </section>

      <div className="two-col">
        <section className="card card-pad">
          <h3 className="card-title">Working well</h3>
          <ul className="check-list is-good">
            {a.strengths.map((item) => (
              <li key={item}>
                <CircleCheck size={18} aria-hidden="true" />
                {item}
              </li>
            ))}
          </ul>
        </section>
        <section className="card card-pad">
          <h3 className="card-title">Holding it back</h3>
          <ul className="check-list is-bad">
            {a.weaknesses.map((item) => (
              <li key={item}>
                <CircleX size={18} aria-hidden="true" />
                {item}
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="card card-pad">
        <h3 className="card-title">What to change</h3>
        <ol className="suggestions">
          {a.suggestions.map((s, index) => (
            <li key={s.title}>
              <span className="step" aria-hidden="true">
                {index + 1}
              </span>
              <div>
                <p className="suggestion-title">
                  {s.title} <span className={`prio prio-${s.priority}`}>{PRIORITY[s.priority] ?? s.priority}</span>
                </p>
                <p className="muted">{s.detail}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <div className="two-col">
        <section className="card card-pad">
          <h3 className="card-title">Skills found</h3>
          <ul className="skills">
            {a.skills.map((skill) => (
              <li key={skill} className="skill has">
                {skill}
              </li>
            ))}
          </ul>
        </section>
        {a.missing_keywords.length > 0 && (
          <section className="card card-pad">
            <h3 className="card-title">Keywords recruiters may look for</h3>
            <ul className="skills">
              {a.missing_keywords.map((keyword) => (
                <li key={keyword} className="skill gap">
                  {keyword}
                </li>
              ))}
            </ul>
            <p className="muted small after-chips">Add one only if you have really used it.</p>
          </section>
        )}
      </div>

      {a.suitable_roles.length > 0 && (
        <section className="card card-pad">
          <h3 className="card-title">Roles to search for</h3>
          <p className="role-links">
            {a.suitable_roles.map((role) => (
              <Link key={role} className="btn btn-ghost btn-sm" to={`/?q=${encodeURIComponent(role)}`}>
                {role}
              </Link>
            ))}
          </p>
        </section>
      )}
    </article>
  );
}

export default function ResumePage() {
  const [resume, setResume] = useState(undefined); // undefined = loading, null = none yet
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [targetRole, setTargetRole] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fileInput = useRef(null);

  useEffect(() => {
    api
      .latestResume()
      .then((latest) => {
        setResume(latest);
        setTargetRole(latest?.target_role ?? "");
      })
      .catch((err) => {
        setResume(null);
        setError(err.message);
      });
  }, []);

  async function submit(e) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      setResume(await api.uploadResume(file, targetRole.trim()));
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function drop(e) {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files[0];
    if (dropped) setFile(dropped);
  }

  const zoneClass = ["dropzone", dragging && "is-dragging", file && "has-file"].filter(Boolean).join(" ");

  return (
    <div className="wrap section">
      <h1 className="page-title">Resume review</h1>
      <form className="card upload" onSubmit={submit}>
        <label
          className={zoneClass}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={drop}
        >
          <input
            ref={fileInput}
            className="sr-only"
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(e) => setFile(e.target.files[0] ?? null)}
          />
          <span className="tile">
            <FileUp size={22} aria-hidden="true" />
          </span>
          {file ? (
            <>
              <strong>{file.name}</strong>
              <span className="muted small">{Math.max(1, Math.round(file.size / 1024))} KB, ready to review</span>
            </>
          ) : (
            <>
              <strong>Drop your resume here, or click to choose a file</strong>
              <span className="muted small">PDF, DOCX or TXT, up to 5 MB</span>
            </>
          )}
        </label>

        <div className="upload-side">
          <label className="field">
            <span>Role you are aiming for (optional)</span>
            <input
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="Backend Engineer"
              maxLength={160}
            />
          </label>
          <button className="btn btn-lg btn-block" disabled={busy || !file}>
            {busy ? <Spinner /> : <Sparkles size={18} aria-hidden="true" />}
            {busy ? "Reviewing your resume…" : resume ? "Review new version" : "Review my resume"}
          </button>
          <p className="muted small">
            {busy ? "This can take up to 20 seconds." : "Your resume text is sent to the AI model for review."}
          </p>
        </div>
      </form>

      <ErrorNote>{error}</ErrorNote>
      {resume === undefined && <p className="muted">Loading your last review…</p>}
      {resume === null && !error && (
        <p className="card empty">
          No review yet. Upload your resume above; the review also unlocks job matching and one-click applying.
        </p>
      )}
      {resume && <Review resume={resume} />}
    </div>
  );
}
