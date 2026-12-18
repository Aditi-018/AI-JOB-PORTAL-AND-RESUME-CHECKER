import { Building2, UserRound } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { ErrorNote, Spinner } from "../components/bits.jsx";

const ROLES = [
  { value: "candidate", label: "I am looking for a job", icon: UserRound },
  { value: "recruiter", label: "I am hiring", icon: Building2 },
];

export default function AuthPage({ mode }) {
  const registering = mode === "register";
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "candidate" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const user = registering ? await register(form) : await login(form.email, form.password);
      const home = user.role === "recruiter" ? "/recruiter" : registering ? "/resume" : "/";
      navigate(location.state?.from ?? home, { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="wrap section auth">
      <form className="card auth-form" onSubmit={submit}>
        <div>
          <h1 className="page-title">{registering ? "Create your account" : "Welcome back"}</h1>
          <p className="muted">
            {registering ? "It takes a minute. No email verification." : "Log in to continue your job search."}
          </p>
        </div>

        {registering && (
          <>
            <fieldset className="role-choice">
              <legend>What brings you here?</legend>
              {ROLES.map(({ value, label, icon: Icon }) => (
                <label key={value} className={form.role === value ? "role-tile is-on" : "role-tile"}>
                  <input
                    className="sr-only"
                    type="radio"
                    name="role"
                    value={value}
                    checked={form.role === value}
                    onChange={set("role")}
                  />
                  <Icon size={20} aria-hidden="true" />
                  {label}
                </label>
              ))}
            </fieldset>
            <label className="field">
              <span>Full name</span>
              <input value={form.name} onChange={set("name")} required maxLength={120} autoComplete="name" />
            </label>
          </>
        )}

        <label className="field">
          <span>Email</span>
          <input type="email" value={form.email} onChange={set("email")} required autoComplete="email" />
        </label>
        <label className="field">
          <span>Password{registering && " (at least 8 characters)"}</span>
          <input
            type="password"
            value={form.password}
            onChange={set("password")}
            required
            minLength={registering ? 8 : undefined}
            maxLength={72}
            autoComplete={registering ? "new-password" : "current-password"}
          />
        </label>

        <ErrorNote>{error}</ErrorNote>
        <button className="btn btn-lg btn-block" disabled={busy}>
          {busy && <Spinner />}
          {busy ? "One moment…" : registering ? "Create account" : "Log in"}
        </button>

        {registering ? (
          <p className="muted small">
            Already have an account? <Link to="/login">Log in</Link>
          </p>
        ) : (
          <>
            <p className="muted small">
              New here? <Link to="/register">Create an account</Link>
            </p>
            <p className="demo-hint small">
              Demo accounts (after running the seed script): candidate@demo.dev or recruiter@demo.dev, password demo1234.
            </p>
          </>
        )}
      </form>
    </div>
  );
}
