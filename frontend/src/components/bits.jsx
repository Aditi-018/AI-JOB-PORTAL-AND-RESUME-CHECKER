import { AlertCircle, Briefcase, Check, Clock, LoaderCircle, MapPin } from "lucide-react";
import { Link } from "react-router-dom";
import { experienceLabel, timeAgo } from "../lib/format.js";

/** Initials on a tile whose colour is derived from the name, so each company keeps its colour. */
export function Avatar({ name, size = 44 }) {
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join("");
  let hue = 0;
  for (const ch of name) hue = (hue * 31 + ch.charCodeAt(0)) % 360;
  return (
    <span className="avatar" style={{ "--h": hue, width: size, height: size, fontSize: size * 0.36 }} aria-hidden="true">
      {initials}
    </span>
  );
}

/** Skill chips. With `match` (a candidate's overlap for this job), skills the
 *  resume shows turn green and the rest are outlined as gaps. */
export function Skills({ skills, match, gapTone = "lacks" }) {
  if (!skills?.length) return null;
  const has = match ? new Set(match.matched_skills) : null;
  return (
    <ul className="skills">
      {skills.map((skill) => {
        const found = has?.has(skill);
        return (
          <li key={skill} className={has ? (found ? "skill has" : `skill ${gapTone}`) : "skill"}>
            {found && <Check size={13} strokeWidth={3} aria-hidden="true" />}
            {skill}
            {has && <span className="sr-only">{found ? " (on your resume)" : " (not on your resume)"}</span>}
          </li>
        );
      })}
    </ul>
  );
}

export function JobFacts({ job }) {
  return (
    <ul className="facts">
      <li>
        <MapPin size={15} aria-hidden="true" />
        {job.location} ({job.work_mode})
      </li>
      <li>
        <Briefcase size={15} aria-hidden="true" />
        {job.job_type}
      </li>
      <li>
        <Clock size={15} aria-hidden="true" />
        {experienceLabel(job.experience_min)}
      </li>
    </ul>
  );
}

export function JobRow({ job, match }) {
  return (
    <li className="job-row is-link card card-hover">
      <Avatar name={job.company} />
      <div className="job-main">
        <h3 className="job-title">
          <Link to={`/jobs/${job.id}`}>{job.title}</Link>
        </h3>
        <p className="job-company">{job.company}</p>
        <JobFacts job={job} />
        <Skills skills={job.skills} match={match} />
      </div>
      <div className="job-side">
        {job.salary && <span className="salary">{job.salary}</span>}
        {match && (
          <span className={match.overlap >= 75 ? "match match-good" : "match"}>{match.overlap}% skill match</span>
        )}
        <span className="job-posted">Posted {timeAgo(job.created_at)}</span>
      </div>
    </li>
  );
}

const STATUS_TEXT = { applied: "Applied", shortlisted: "Shortlisted", rejected: "Not selected" };

export function Stamp({ status }) {
  return <span className={`stamp stamp-${status}`}>{STATUS_TEXT[status] ?? status}</span>;
}

const RADIUS = 44;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

/** Circular score. Green from 75%, blue from 50%, red below. */
export function ScoreRing({ value, outOf = 100, size = 128, label }) {
  const share = Math.max(0, Math.min(1, value / outOf));
  const tone = share >= 0.75 ? "good" : share >= 0.5 ? "mid" : "low";
  return (
    <div
      className={`ring ring-${tone}`}
      style={{ width: size, height: size, "--size": `${size}px` }}
      role="img"
      aria-label={`${label}: ${value} out of ${outOf}`}
    >
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle className="ring-track" cx="50" cy="50" r={RADIUS} />
        <circle
          className="ring-value"
          cx="50"
          cy="50"
          r={RADIUS}
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={CIRCUMFERENCE * (1 - share)}
          style={{ "--from": CIRCUMFERENCE }}
        />
      </svg>
      <span className="ring-text" aria-hidden="true">
        <strong>{value}</strong>
        <small>of {outOf}</small>
      </span>
    </div>
  );
}

export function ErrorNote({ children }) {
  if (!children) return null;
  return (
    <p className="error" role="alert">
      <AlertCircle size={17} aria-hidden="true" />
      <span>{children}</span>
    </p>
  );
}

export function Spinner({ size = 18 }) {
  return <LoaderCircle className="spin" size={size} aria-hidden="true" />;
}

export function SkeletonList({ rows = 3 }) {
  return (
    <div className="job-list" aria-label="Loading" role="status">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="skeleton" />
      ))}
    </div>
  );
}
