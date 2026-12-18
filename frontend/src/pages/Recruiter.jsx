import { Mail, Plus, Trash2, Users, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Avatar, ErrorNote, SkeletonList, Spinner, Stamp } from "../components/bits.jsx";
import { JOB_TYPES, WORK_MODES, timeAgo } from "../lib/format.js";

const BLANK = {
  title: "",
  company: "",
  location: "",
  job_type: "full-time",
  work_mode: "hybrid",
  experience_min: 0,
  salary: "",
  skills: "",
  description: "",
};

function JobForm({ onPosted }) {
  const [form, setForm] = useState(BLANK);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.createJob({
        ...form,
        experience_min: Number(form.experience_min) || 0,
        salary: form.salary.trim() || null,
        skills: form.skills.split(","),
      });
      setForm(BLANK);
      onPosted();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card card-pad job-form" onSubmit={submit}>
      <label className="field">
        <span>Job title</span>
        <input value={form.title} onChange={set("title")} required minLength={2} maxLength={160} />
      </label>
      <label className="field">
        <span>Company</span>
        <input value={form.company} onChange={set("company")} required maxLength={160} />
      </label>
      <label className="field">
        <span>City</span>
        <input value={form.location} onChange={set("location")} required maxLength={120} />
      </label>
      <label className="field">
        <span>Job type</span>
        <select value={form.job_type} onChange={set("job_type")}>
          {JOB_TYPES.map((type) => (
            <option key={type}>{type}</option>
          ))}
        </select>
      </label>
      <label className="field">
        <span>Work mode</span>
        <select value={form.work_mode} onChange={set("work_mode")}>
          {WORK_MODES.map((mode) => (
            <option key={mode}>{mode}</option>
          ))}
        </select>
      </label>
      <label className="field">
        <span>Minimum experience (years)</span>
        <input type="number" min="0" max="40" value={form.experience_min} onChange={set("experience_min")} />
      </label>
      <label className="field">
        <span>Salary (optional)</span>
        <input value={form.salary} onChange={set("salary")} placeholder="₹8-12 LPA" maxLength={80} />
      </label>
      <label className="field field-wide">
        <span>Required skills, separated by commas</span>
        <input value={form.skills} onChange={set("skills")} placeholder="Python, FastAPI, PostgreSQL" />
      </label>
      <label className="field field-wide">
        <span>Description (at least 30 characters)</span>
        <textarea rows={5} value={form.description} onChange={set("description")} required minLength={30} maxLength={8000} />
      </label>
      <div className="field-wide">
        <button className="btn" disabled={busy}>
          {busy ? <Spinner /> : <Plus size={17} aria-hidden="true" />}
          {busy ? "Posting…" : "Post job"}
        </button>
        <ErrorNote>{error}</ErrorNote>
      </div>
    </form>
  );
}

function Applicants({ job }) {
  const [applicants, setApplicants] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api.applicants(job.id).then(setApplicants).catch((err) => setError(err.message));
  }, [job.id]);

  useEffect(() => {
    setApplicants(null);
    setError("");
    load();
  }, [load]);

  async function move(applicant, status) {
    try {
      await api.setStatus(applicant.id, status);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="card card-pad applicants">
      <h2>Applicants for {job.title}</h2>
      <p className="muted small">
        Sorted by AI match score. The score is a reading aid from a language model, not a hiring decision; read the
        resume before you reject anyone.
      </p>
      <ErrorNote>{error}</ErrorNote>
      {applicants === null && !error && <p className="muted">Loading applicants…</p>}
      {applicants?.length === 0 && <p className="muted">Nobody has applied to this job yet.</p>}
      <ul className="applicant-list">
        {applicants?.map((a) => (
          <li key={a.id} className="applicant">
            <div className="applicant-head">
              <Avatar name={a.candidate.name} size={40} />
              <div>
                <h3 className="job-title">{a.candidate.name}</h3>
                <p className="muted small">
                  <a className="mail" href={`mailto:${a.candidate.email}`}>
                    <Mail size={13} aria-hidden="true" />
                    {a.candidate.email}
                  </a>
                  , applied {timeAgo(a.created_at)}
                </p>
              </div>
              <Stamp status={a.status} />
            </div>
            <p className="applicant-scores">
              <span className="match match-good">
                {a.match_score != null ? `AI match ${a.match_score} of 100` : "AI match not available"}
              </span>
              {a.resume?.overall_score != null && (
                <span className="match">Resume score {a.resume.overall_score} of 100</span>
              )}
            </p>
            {a.match_summary && <p>{a.match_summary}</p>}
            {a.resume && (
              <>
                <p className="muted">{a.resume.headline}</p>
                <ul className="skills">
                  {a.resume.skills.slice(0, 12).map((skill) => (
                    <li key={skill} className="skill">
                      {skill}
                    </li>
                  ))}
                </ul>
              </>
            )}
            <div className="row-actions">
              {a.status !== "shortlisted" && (
                <button className="btn btn-sm" onClick={() => move(a, "shortlisted")}>
                  Shortlist
                </button>
              )}
              {a.status !== "rejected" && (
                <button className="btn btn-ghost btn-sm btn-danger" onClick={() => move(a, "rejected")}>
                  Mark not selected
                </button>
              )}
              {a.status !== "applied" && (
                <button className="btn btn-ghost btn-sm" onClick={() => move(a, "applied")}>
                  Move back to applied
                </button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Recruiter() {
  const [jobs, setJobs] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [posting, setPosting] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api.myJobs().then(setJobs).catch((err) => setError(err.message));
  }, []);
  useEffect(load, [load]);

  const selected = jobs?.find((job) => job.id === selectedId) ?? null;

  async function toggleOpen(job) {
    const { id, recruiter_id, created_at, applicant_count, ...body } = job;
    try {
      await api.updateJob(id, { ...body, is_open: !job.is_open });
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(job) {
    if (!window.confirm(`Delete “${job.title}” and its ${job.applicant_count} application(s)? This cannot be undone.`)) return;
    try {
      await api.deleteJob(job.id);
      if (selectedId === job.id) setSelectedId(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="wrap section">
      <div className="page-head">
        <h1 className="page-title">Your job posts</h1>
        <button className={posting ? "btn btn-ghost" : "btn"} onClick={() => setPosting(!posting)} aria-expanded={posting}>
          {posting ? <X size={17} aria-hidden="true" /> : <Plus size={17} aria-hidden="true" />}
          {posting ? "Close form" : "Post a job"}
        </button>
      </div>

      {posting && (
        <JobForm
          onPosted={() => {
            setPosting(false);
            load();
          }}
        />
      )}
      <ErrorNote>{error}</ErrorNote>
      {jobs === null && !error && <SkeletonList rows={2} />}
      {jobs?.length === 0 && !posting && (
        <p className="card empty">You have not posted a job yet. Use “Post a job” to add your first one.</p>
      )}

      {jobs?.length > 0 && (
        <div className="recruiter-grid">
          <ul className="job-list">
            {jobs.map((job) => (
              <li key={job.id} className={job.id === selectedId ? "job-row card is-selected" : "job-row card"}>
                <Avatar name={job.company} />
                <div className="job-main">
                  <h3 className="job-title">
                    <Link to={`/jobs/${job.id}`}>{job.title}</Link>
                  </h3>
                  <p className="job-company">
                    {job.company}, {job.location}
                  </p>
                  <p className="muted small">
                    <span className={job.is_open ? "dot dot-open" : "dot"} aria-hidden="true" />
                    {job.is_open ? "Open" : "Closed"}, posted {timeAgo(job.created_at)}
                  </p>
                  <div className="row-actions">
                    <button
                      className={job.applicant_count > 0 ? "btn btn-sm" : "btn btn-ghost btn-sm"}
                      onClick={() => setSelectedId(job.id)}
                    >
                      <Users size={15} aria-hidden="true" />
                      {job.applicant_count === 1 ? "View 1 applicant" : `View ${job.applicant_count} applicants`}
                    </button>
                    <button className="btn btn-ghost btn-sm" onClick={() => toggleOpen(job)}>
                      {job.is_open ? "Close job" : "Reopen job"}
                    </button>
                    <button className="btn btn-ghost btn-sm btn-danger" onClick={() => remove(job)}>
                      <Trash2 size={15} aria-hidden="true" />
                      Delete
                    </button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
          {selected ? (
            <Applicants job={selected} />
          ) : (
            <p className="card empty applicants">Choose “View applicants” on a job to see who applied.</p>
          )}
        </div>
      )}
    </div>
  );
}
