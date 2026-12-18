import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Avatar, ErrorNote, SkeletonList, Stamp } from "../components/bits.jsx";
import { timeAgo } from "../lib/format.js";

export default function Applications() {
  const [applications, setApplications] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.myApplications().then(setApplications).catch((err) => setError(err.message));
  }, []);

  return (
    <div className="wrap section">
      <h1 className="page-title">Your applications</h1>
      <ErrorNote>{error}</ErrorNote>
      {applications === null && !error && <SkeletonList rows={2} />}
      {applications?.length === 0 && (
        <p className="card empty">
          You have not applied to any job yet. <Link to="/">Browse open jobs</Link>
        </p>
      )}
      {applications?.length > 0 && (
        <ul className="job-list">
          {applications.map((a) => (
            <li key={a.id} className="job-row is-link card card-hover">
              <Avatar name={a.job.company} />
              <div className="job-main">
                <h3 className="job-title">
                  <Link to={`/jobs/${a.job.id}`}>{a.job.title}</Link>
                </h3>
                <p className="job-company">{a.job.company}</p>
                {a.match_summary && <p className="muted summary">{a.match_summary}</p>}
              </div>
              <div className="job-side">
                <Stamp status={a.status} />
                {a.match_score != null && <span className="match">AI match {a.match_score} of 100</span>}
                <span className="job-posted">Applied {timeAgo(a.created_at)}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
