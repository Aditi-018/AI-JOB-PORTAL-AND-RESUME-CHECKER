import { ArrowRight, Bot, Check, MapPin, ScanSearch, Search, Sparkles, Target } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { ErrorNote, JobRow, SkeletonList } from "../components/bits.jsx";
import HeroPreview from "../components/HeroPreview.jsx";
import { JOB_TYPES, WORK_MODES } from "../lib/format.js";
import { useSkillMatches } from "../lib/useSkillMatches.js";

const FILTERS = ["q", "location", "job_type", "work_mode"];

const FEATURES = [
  {
    icon: ScanSearch,
    title: "Resume review",
    text: "Four scores with the reason behind each, your strongest points, and the edits to make first.",
  },
  {
    icon: Target,
    title: "Job matching",
    text: "See which of a job's skills your resume already shows, and run a fit check before you apply.",
  },
  {
    icon: Bot,
    title: "Career assistant",
    text: "Ask for jobs by skill or city, or what to fix in your resume. It searches the portal for you.",
  },
];

export default function Jobs() {
  const { user } = useAuth();
  // Filters live in the URL so searches can be linked to (the assistant does this).
  const [params, setParams] = useSearchParams();
  const active = Object.fromEntries(FILTERS.map((key) => [key, params.get(key) ?? ""]));
  const [form, setForm] = useState(active);
  const [jobs, setJobs] = useState(null);
  const [error, setError] = useState("");
  const matches = useSkillMatches();

  const search = params.toString();
  useEffect(() => {
    let live = true;
    setJobs(null);
    setError("");
    setForm(active);
    api
      .jobs(active)
      .then((result) => live && setJobs(result))
      .catch((err) => live && setError(err.message));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });
  const filtered = FILTERS.some((key) => active[key]);

  function submit(e) {
    e.preventDefault();
    setParams(Object.fromEntries(Object.entries(form).filter(([, value]) => value.trim())));
  }

  return (
    <>
      {!user && (
        <>
          <section className="hero wrap">
            <div className="hero-copy">
              <span className="pill">
                <Sparkles size={14} aria-hidden="true" />
                AI resume review and job matching
              </span>
              <h1>
                Know where your resume stands <span className="grad-text">before you apply.</span>
              </h1>
              <p className="hero-text">
                Upload your resume for a scored review, see which skills each job is still looking for, and ask the
                assistant anything about your search.
              </p>
              <div className="hero-actions">
                <Link className="btn btn-lg" to="/register">
                  Get your resume reviewed
                  <ArrowRight size={18} aria-hidden="true" />
                </Link>
                <a className="btn btn-ghost btn-lg" href="#jobs">
                  Browse jobs
                </a>
              </div>
              <ul className="hero-points">
                <li>
                  <Check size={16} aria-hidden="true" />
                  PDF, DOCX or TXT
                </li>
                <li>
                  <Check size={16} aria-hidden="true" />
                  Every score comes with a reason
                </li>
              </ul>
            </div>
            <HeroPreview />
          </section>

          <section className="wrap features" aria-label="What you can do here">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <div key={title} className="card feature">
                <span className="tile">
                  <Icon size={20} aria-hidden="true" />
                </span>
                <h2>{title}</h2>
                <p>{text}</p>
              </div>
            ))}
          </section>
        </>
      )}

      {user?.role === "candidate" && matches.list.length > 0 && !filtered && (
        <section className="wrap section">
          <div className="section-head">
            <h2>Closest to your resume</h2>
            <p className="muted">Ranked by how many of each job's listed skills your resume shows.</p>
          </div>
          <ul className="job-list">
            {matches.list.slice(0, 3).map((match) => (
              <JobRow key={match.job.id} job={match.job} match={match} />
            ))}
          </ul>
        </section>
      )}

      <section className="wrap section" id="jobs">
        <div className="section-head">
          <h2>{filtered ? "Search results" : "Open jobs"}</h2>
          {jobs && <p className="muted">{jobs.length === 1 ? "1 job" : `${jobs.length} jobs`}</p>}
        </div>

        <form className="search card" onSubmit={submit}>
          <label className="field field-icon field-grow">
            <span className="sr-only">Skill, title or company</span>
            <Search size={18} aria-hidden="true" />
            <input value={form.q} onChange={set("q")} placeholder="Skill, title or company" />
          </label>
          <label className="field field-icon">
            <span className="sr-only">City</span>
            <MapPin size={18} aria-hidden="true" />
            <input value={form.location} onChange={set("location")} placeholder="City" />
          </label>
          <label className="field">
            <span className="sr-only">Job type</span>
            <select value={form.job_type} onChange={set("job_type")}>
              <option value="">Any job type</option>
              {JOB_TYPES.map((type) => (
                <option key={type}>{type}</option>
              ))}
            </select>
          </label>
          <label className="field">
            <span className="sr-only">Work mode</span>
            <select value={form.work_mode} onChange={set("work_mode")}>
              <option value="">Any work mode</option>
              {WORK_MODES.map((mode) => (
                <option key={mode}>{mode}</option>
              ))}
            </select>
          </label>
          <button className="btn">
            <Search size={17} aria-hidden="true" />
            Search jobs
          </button>
          {filtered && (
            <button type="button" className="btn btn-ghost" onClick={() => setParams({})}>
              Clear filters
            </button>
          )}
        </form>

        <ErrorNote>{error}</ErrorNote>
        {jobs === null && !error && <SkeletonList />}
        {jobs?.length === 0 && (
          <p className="card empty">
            {filtered
              ? "No open job matches these filters. Try fewer words or clear the city."
              : "No jobs have been posted yet. Run the seed script, or log in as a recruiter and post one."}
          </p>
        )}
        {jobs?.length > 0 && (
          <ul className="job-list">
            {jobs.map((job) => (
              <JobRow key={job.id} job={job} match={matches.byJob.get(job.id)} />
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
