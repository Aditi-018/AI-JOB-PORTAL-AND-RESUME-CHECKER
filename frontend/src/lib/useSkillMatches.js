import { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";

/**
 * For a logged-in candidate: which open jobs share skills with their resume.
 * Computed by the backend without an LLM call, so it is safe to load on every page.
 * `byJob.get(jobId)` -> { overlap, matched_skills, missing_skills } or undefined.
 */
export function useSkillMatches() {
  const { user } = useAuth();
  const [list, setList] = useState([]);

  useEffect(() => {
    if (user?.role !== "candidate") {
      setList([]);
      return;
    }
    let live = true;
    api
      .recommendedJobs()
      .then((result) => live && setList(result))
      .catch(() => live && setList([]));
    return () => {
      live = false;
    };
  }, [user]);

  const byJob = useMemo(() => new Map(list.map((r) => [r.job.id, r])), [list]);
  return { list, byJob };
}
