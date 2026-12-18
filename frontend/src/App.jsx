import { LogOut, Moon, Sparkles, Sun, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api.js";
import { useAuth } from "./auth.jsx";
import { Avatar } from "./components/bits.jsx";
import ChatWidget from "./components/ChatWidget.jsx";
import { applyTheme, currentTheme } from "./lib/theme.js";
import Applications from "./pages/Applications.jsx";
import AuthPage from "./pages/AuthPage.jsx";
import JobDetail from "./pages/JobDetail.jsx";
import Jobs from "./pages/Jobs.jsx";
import Recruiter from "./pages/Recruiter.jsx";
import ResumePage from "./pages/ResumePage.jsx";

function ThemeToggle() {
  const [theme, setTheme] = useState(currentTheme);
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button
      className="btn btn-ghost btn-icon"
      aria-label={`Switch to ${next} theme`}
      title={`Switch to ${next} theme`}
      onClick={() => {
        applyTheme(next);
        setTheme(next);
      }}
    >
      {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}

function TopBar() {
  const { user, logout } = useAuth();
  return (
    <header className="topbar">
      <div className="wrap topbar-inner">
        <Link className="brand" to="/">
          <span className="brand-mark" aria-hidden="true">
            <Sparkles size={17} />
          </span>
          Kaamyab
        </Link>
        <nav aria-label="Main">
          <NavLink to="/" end>
            Jobs
          </NavLink>
          {user?.role === "candidate" && (
            <>
              <NavLink to="/resume">Resume review</NavLink>
              <NavLink to="/applications">Applications</NavLink>
            </>
          )}
          {user?.role === "recruiter" && <NavLink to="/recruiter">Your job posts</NavLink>}
        </nav>
        <div className="topbar-user">
          <ThemeToggle />
          {user ? (
            <>
              <span className="user-chip">
                <Avatar name={user.name} size={28} />
                {user.name}
              </span>
              <button className="btn btn-ghost" onClick={logout}>
                <LogOut size={16} aria-hidden="true" />
                Log out
              </button>
            </>
          ) : (
            <>
              <Link className="btn btn-ghost" to="/login">
                Log in
              </Link>
              <Link className="btn" to="/register">
                Sign up
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

/** Shown when the backend has no working LLM, so AI buttons do not fail silently. */
function AiNotice() {
  const [health, setHealth] = useState(null);
  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ unreachable: true }));
  }, []);

  if (!health || health.llm_ready) return null;
  return (
    <p className="notice" role="status">
      <TriangleAlert size={18} aria-hidden="true" />
      <span>
        {health.unreachable
          ? "The backend is not reachable. Start it with: uvicorn app.main:app --reload --port 8000"
          : `AI features are off. ${health.llm_error ?? ""} Job search and posting still work.`}
      </span>
    </p>
  );
}

function Only({ role, children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (user.role !== role) {
    return (
      <p className="wrap section">
        This page is for {role} accounts. <Link to="/">Back to jobs</Link>
      </p>
    );
  }
  return children;
}

export default function App() {
  const { loading } = useAuth();
  return (
    <>
      <TopBar />
      <AiNotice />
      <main>
        {!loading && (
          <Routes>
            <Route path="/" element={<Jobs />} />
            <Route path="/jobs/:id" element={<JobDetail />} />
            <Route path="/login" element={<AuthPage mode="login" />} />
            <Route path="/register" element={<AuthPage mode="register" />} />
            <Route path="/resume" element={<Only role="candidate"><ResumePage /></Only>} />
            <Route path="/applications" element={<Only role="candidate"><Applications /></Only>} />
            <Route path="/recruiter" element={<Only role="recruiter"><Recruiter /></Only>} />
            <Route
              path="*"
              element={
                <p className="wrap section">
                  This page does not exist. <Link to="/">Back to jobs</Link>
                </p>
              }
            />
          </Routes>
        )}
      </main>
      <footer className="footer wrap">Kaamyab is a demo project built with React, FastAPI and LangChain.</footer>
      <ChatWidget />
    </>
  );
}
