import { ArrowLeft, Send, Target } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Avatar, ErrorNote, JobFacts, ScoreRing, Skills, Spinner, Stamp } from "../components/bits.jsx";
import { timeAgo } from "../lib/format.js";
import { useSkillMatches } from "../lib/useSkillMatches.js";

export default function JobDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const location = useLocation();
  const matches = useSkillMatches();

  const [job, setJob] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [resume, setResume] = useState(undefined); // undefined = loading, null = none
  const [application, setApplication] = useState(null);
  const [fit, setFit] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  const isCandidate = user?.role === "candidate";

  useEffect(() => {
    setJob(null);
    setFit(null);
    setLoadError("");
    api.job(id).then(setJob).catch((err) => setLoadError(err.message));
  }, [id]);

  useEffect(() => {
    if (!isCandidate) return;
    api.latestResume().then(setResume).catch(() => setResume(null));
    api
      .myApplications()
      .then((list) => setApplication(list.find((a) => a.job.id === Number(id)) ?? null))
      .catch(() => {});
  }, [isCandidate, id]);

  async function run(action, call, onDone) {
    setBusy(action);
    setError("");
    try {
      onDone(await call());
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  if (loadError) {
    return (
      <div className="wrap section">
        <ErrorNote>{loadError}</ErrorNote>
        <Link to="/">Back to all jobs</Link>
      </div>
    );
  }
  if (!job) return <p className="wrap section muted">Loading job…</p>;

  return (
    <div className="wrap section">
      <Link className="back-link" to="/">
        <ArrowLeft size={16} aria-hidden="true" />
        All jobs
      </Link>
      <div className="detail">
        <article className="card card-pad">
          <header className="detail-head">
            <Avatar name={job.company} size={60} />
            <div>
              <h1 className="detail-title">{job.title}</h1>
              <p className="job-company">{job.company}</p>
            </div>
          </header>
          <JobFacts job={job} />
          <p className="detail-meta">
            {job.salary && <span className="salary">{job.salary}</span>}
            <span className="job-posted">Posted {timeAgo(job.created_at)}</span>
          </p>

          <h2 className="card-heading">About the job</h2>
          <p className="prose">{job.description}</p>

          <h2 className="card-heading">Skills</h2>
          <Skills skills={job.skills} match={matches.byJob.get(job.id)} />
          {isCandidate && resume && (
            <p className="legend">
              <span className="skill has">Green</span> skills appear on your resume.{" "}
              <span className="skill lacks">Dashed</span> ones do not.
            </p>
          )}
        </article>

        <aside className="card side-panel">
          {!job.is_open && <ErrorNote>This job is closed to new applications.</ErrorNote>}

          {!user && (
            <>
              <h2 className="side-title">Interested?</h2>
              <p className="muted">Log in to check how your resume fits this job and to apply.</p>
              <Link className="btn btn-block" to="/login" state={{ from: location.pathname }}>
                Log in
              </Link>
            </>
          )}

          {user?.role === "recruiter" &&
            (job.recruiter_id === user.id ? (
              <>
                <p>You posted this job.</p>
                <Link className="btn btn-block" to="/recruiter">
                  View applicants
                </Link>
              </>
            ) : (
              <p className="muted">Recruiter accounts cannot apply to jobs.</p>
            ))}

          {isCandidate && resume === null && (
            <>
              <h2 className="side-title">Interested?</h2>
              <p className="muted">Upload your resume to check your fit and apply.</p>
              <Link className="btn btn-block" to="/resume">
                Upload resume
              </Link>
            </>
          )}

          {isCandidate && resume && application && (
            <>
              <Stamp status={application.status} />
              <p className="muted">You applied {timeAgo(application.created_at)}.</p>
              {application.match_score != null && (
                <p>
                  AI match score sent to the recruiter: <strong>{application.match_score} of 100</strong>
                </p>
              )}
              {application.match_summary && <p className="muted">{application.match_summary}</p>}
            </>
          )}

          {isCandidate && resume && !application && job.is_open && (
            <>
              <button
                className="btn btn-block"
                disabled={!!busy}
                onClick={() => run("apply", () => api.apply(job.id), setApplication)}
              >
                {busy === "apply" ? <Spinner /> : <Send size={17} aria-hidden="true" />}
                {busy === "apply" ? "Sending application…" : "Apply with your resume"}
              </button>
              <button
                className="btn btn-ghost btn-block"
                disabled={!!busy}
                onClick={() => run("fit", () => api.checkFit(job.id), setFit)}
              >
                {busy === "fit" ? <Spinner /> : <Target size={17} aria-hidden="true" />}
                {busy === "fit" ? "Comparing your resume…" : "Check my fit first"}
              </button>
              <p className="muted small">
                Uses {resume.filename}. The fit check is private; nothing is sent to the recruiter.
              </p>
            </>
          )}

          <ErrorNote>{error}</ErrorNote>

          {fit && (
            <div className="fit">
              <div className="fit-head">
                <ScoreRing value={fit.match_score} size={92} label="Fit score" />
                <p>{fit.summary}</p>
              </div>
              {fit.matched_skills.length > 0 && (
                <>
                  <h3>You have</h3>
                  <Skills skills={fit.matched_skills} match={{ matched_skills: fit.matched_skills }} />
                </>
              )}
              {fit.missing_skills.length > 0 && (
                <>
                  <h3>Not on your resume</h3>
                  <Skills skills={fit.missing_skills} match={{ matched_skills: [] }} gapTone="gap" />
                </>
              )}
              {fit.tips.length > 0 && (
                <>
                  <h3>Before you apply</h3>
                  <ul className="tips">
                    {fit.tips.map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
