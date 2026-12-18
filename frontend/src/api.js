import { parseSSE } from "./lib/sse.js";

// In development Vite proxies /api to FastAPI (see vite.config.js).
// For a deployed build, set VITE_API_URL=https://your-backend.example.com/api
const BASE = import.meta.env.VITE_API_URL || "/api";

let token = null;
export function setToken(value) {
  token = value;
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function messageFrom(data, status) {
  const detail = data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // FastAPI validation errors: [{ loc: ["body", "password"], msg: "..." }]
    return detail.map((d) => `${d.loc?.at(-1) ?? "input"}: ${d.msg}`).join(". ");
  }
  return `Request failed (${status}).`;
}

function authHeaders(extra = {}) {
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

async function send(path, options) {
  try {
    return await fetch(BASE + path, options);
  } catch {
    throw new ApiError(0, "Cannot reach the server. Check that the backend is running on port 8000.");
  }
}

async function request(path, { method = "GET", body, form } = {}) {
  const res = await send(path, {
    method,
    headers: authHeaders(body !== undefined ? { "Content-Type": "application/json" } : {}),
    body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, messageFrom(data, res.status));
  return data;
}

const query = (params) => {
  const filled = Object.entries(params).filter(([, v]) => v !== "" && v != null);
  return filled.length ? `?${new URLSearchParams(filled)}` : "";
};

export const api = {
  health: () => request("/health"),

  register: (body) => request("/auth/register", { method: "POST", body }),
  login: (body) => request("/auth/login", { method: "POST", body }),
  me: () => request("/auth/me"),

  jobs: (filters = {}) => request(`/jobs${query(filters)}`),
  job: (id) => request(`/jobs/${id}`),
  recommendedJobs: () => request("/jobs/recommended"),
  myJobs: () => request("/jobs/mine"),
  createJob: (body) => request("/jobs", { method: "POST", body }),
  updateJob: (id, body) => request(`/jobs/${id}`, { method: "PUT", body }),
  deleteJob: (id) => request(`/jobs/${id}`, { method: "DELETE" }),

  latestResume: () => request("/resumes/latest"),
  uploadResume: (file, targetRole) => {
    const form = new FormData();
    form.append("file", file);
    if (targetRole) form.append("target_role", targetRole);
    return request("/resumes", { method: "POST", form });
  },

  checkFit: (jobId) => request(`/jobs/${jobId}/match`, { method: "POST" }),
  apply: (jobId) => request(`/jobs/${jobId}/apply`, { method: "POST" }),
  myApplications: () => request("/applications/mine"),
  applicants: (jobId) => request(`/jobs/${jobId}/applicants`),
  setStatus: (applicationId, status) =>
    request(`/applications/${applicationId}`, { method: "PATCH", body: { status } }),

  chatHistory: (sessionId) => request(`/chat/history${query({ session_id: sessionId })}`),
  clearChat: (sessionId) => request(`/chat/history${query({ session_id: sessionId })}`, { method: "DELETE" }),
};

/** Async generator of chat events: {type: "token" | "tool" | "error" | "done", ...}. */
export async function* streamChat(message, sessionId) {
  const res = await send("/chat/stream", {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new ApiError(res.status, messageFrom(data, res.status));
  }
  yield* parseSSE(res.body);
}
