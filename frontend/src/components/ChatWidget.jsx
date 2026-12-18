import { Bot, Eraser, Send, Sparkles, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { Link } from "react-router-dom";
import { api, streamChat } from "../api.js";
import { useAuth } from "../auth.jsx";

const SESSION_KEY = "kaamyab_chat_session";

const TOOL_STATUS = {
  search_jobs: "Searching jobs",
  get_job_details: "Reading the job description",
  get_my_resume_review: "Opening your resume review",
  recommend_jobs_for_me: "Comparing jobs with your resume",
  get_my_applications: "Checking your applications",
};

const STARTERS = [
  "Show me remote jobs",
  "What should I fix in my resume first?",
  "How do I prepare for a backend interview?",
];

function newId() {
  return crypto.randomUUID?.() ?? `s${Date.now().toString(36)}${Math.random().toString(36).slice(2, 12)}`;
}

let memoryId; // used when localStorage is unavailable
function sessionId() {
  try {
    let id = localStorage.getItem(SESSION_KEY);
    if (!id) {
      id = newId();
      localStorage.setItem(SESSION_KEY, id);
    }
    return id;
  } catch {
    memoryId ??= newId();
    return memoryId;
  }
}

// The assistant links jobs as /jobs/12; route those inside the app.
const markdownParts = {
  a: ({ href, children }) =>
    href?.startsWith("/") ? (
      <Link to={href}>{children}</Link>
    ) : (
      <a href={href} target="_blank" rel="noreferrer">
        {children}
      </a>
    ),
};

export default function ChatWidget() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const logRef = useRef(null);
  const inputRef = useRef(null);

  // History is stored per account on the server; reload it when the account changes.
  useEffect(() => {
    if (!open) return;
    let live = true;
    api
      .chatHistory(sessionId())
      .then((history) => live && setMessages(history.map(({ role, content }) => ({ role, content }))))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [open, user?.id]);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  useEffect(() => {
    logRef.current?.scrollTo({ top: logRef.current.scrollHeight });
  }, [messages, status]);

  async function send(text) {
    text = text.trim();
    if (!text || busy) return;
    setInput("");
    setError("");
    setBusy(true);
    setStatus("Thinking");
    setMessages((m) => [...m, { role: "user", content: text }, { role: "assistant", content: "" }]);

    const appendToReply = (piece) =>
      setMessages((m) => {
        const last = m[m.length - 1];
        return [...m.slice(0, -1), { ...last, content: last.content + piece }];
      });

    try {
      for await (const event of streamChat(text, sessionId())) {
        if (event.type === "token") {
          setStatus("");
          appendToReply(event.content);
        } else if (event.type === "tool") {
          setStatus(TOOL_STATUS[event.name] ?? "Working");
        } else if (event.type === "error") {
          throw new Error(event.message);
        }
      }
    } catch (err) {
      // The server saved nothing for a failed turn, so drop the half-written reply too.
      setMessages((m) => m.slice(0, -1));
      setError(err.message);
    } finally {
      setBusy(false);
      setStatus("");
    }
  }

  async function clear() {
    await api.clearChat(sessionId()).catch(() => {});
    setMessages([]);
    setError("");
  }

  if (!open) {
    return (
      <button className="chat-launch" onClick={() => setOpen(true)}>
        <Sparkles size={18} aria-hidden="true" />
        Ask the assistant
      </button>
    );
  }

  return (
    <section
      className="chat"
      role="dialog"
      aria-label="Job search assistant"
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
    >
      <header className="chat-head">
        <span className="chat-avatar" aria-hidden="true">
          <Bot size={19} />
        </span>
        <div className="chat-title">
          <h2>Assistant</h2>
          <p>Searches this portal for you</p>
        </div>
        <button className="chat-head-btn" onClick={clear} disabled={busy || messages.length === 0} aria-label="Clear chat" title="Clear chat">
          <Eraser size={17} />
        </button>
        <button className="chat-head-btn" onClick={() => setOpen(false)} aria-label="Close assistant" title="Close">
          <X size={19} />
        </button>
      </header>

      <div className="chat-log" ref={logRef}>
        {messages.length === 0 && (
          <div className="chat-empty">
            <p>
              Ask about jobs on this portal, your resume review, or your applications.
              {!user && " Log in to ask about your own resume."}
            </p>
            {STARTERS.map((starter) => (
              <button key={starter} className="chat-starter" onClick={() => send(starter)}>
                {starter}
              </button>
            ))}
          </div>
        )}
        {messages.map((message, index) =>
          message.role === "user" ? (
            <p key={index} className="msg msg-user">
              {message.content}
            </p>
          ) : (
            message.content && (
              <div key={index} className="msg msg-bot">
                <Markdown components={markdownParts}>{message.content}</Markdown>
              </div>
            )
          ),
        )}
        <p className="chat-status" aria-live="polite">
          {status && (
            <>
              <span className="dots" aria-hidden="true">
                <i />
                <i />
                <i />
              </span>
              {status}…
            </>
          )}
        </p>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </div>

      <form
        className="chat-form"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <label className="sr-only" htmlFor="chat-input">
          Message
        </label>
        <input
          id="chat-input"
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type your question"
          maxLength={2000}
          autoComplete="off"
        />
        <button className="btn btn-icon" disabled={busy || !input.trim()} aria-label="Send message">
          <Send size={18} />
        </button>
      </form>
    </section>
  );
}
