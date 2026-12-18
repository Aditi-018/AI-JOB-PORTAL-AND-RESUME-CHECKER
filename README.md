# AI-Powered Job Portal and Resume Analyzer

A job portal where candidates get a scored, explained review of their resume, see how
they match each job, and talk to an assistant that can search the portal for them.
Recruiters post jobs and see applicants ranked by an AI match score.

- **Frontend:** React 19 + Vite, React Router, lucide icons, light and dark theme
- **Backend:** Python, FastAPI, SQLAlchemy (SQLite by default)
- **AI:** LangChain 1.x with any chat model that supports tool calling (Groq by default)

The app in this repo is called "Kaamyab". All companies, people and jobs in the demo
data are invented.

## What it does

| Who | Feature | How |
|---|---|---|
| Candidate | Resume review (PDF, DOCX, TXT) | LLM scores four criteria and writes feedback as structured output; the overall score is computed in code |
| Candidate | Jobs closest to the resume | Skill overlap, no LLM call |
| Candidate | "Check my fit" for one job, one-click apply | LLM compares resume and job description |
| Recruiter | Post, close, delete jobs | |
| Recruiter | Applicants sorted by AI match score, shortlist or reject | Score is stored when the candidate applies |
| Everyone | Chatbot | LangChain tool-calling agent, answers streamed token by token |

## Run it

You need Python 3.11+ and Node 20+.

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

Open `backend/.env` and add your Groq API key after `GROQ_API_KEY=`. Groq has a free
tier with no card: create a key at https://console.groq.com/keys. The default model is
`llama-3.3-70b-versatile`. Never commit `.env`; it is already in `.gitignore`. Then:

```bash
python -m app.seed                 # 12 demo jobs and two demo accounts
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend (second terminal)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

Demo accounts (password `demo1234`): `candidate@demo.dev` and `recruiter@demo.dev`.

Without an API key the app still starts: job search and posting work, and the page shows
a notice that AI features are off.

### Using another LLM

Change `LLM_MODEL` in `backend/.env` to `<provider>:<model>`. Nothing else changes.

| Provider | `LLM_MODEL` example | Key variable | Extra install |
|---|---|---|---|
| Groq (default) | `groq:llama-3.3-70b-versatile` | `GROQ_API_KEY` | included |
| Groq, reasoning model | `groq:openai/gpt-oss-120b` | `GROQ_API_KEY` | included |
| Google Gemini | `google_genai:gemini-3.8-flash` | `GOOGLE_API_KEY` | included |
| OpenAI | `openai:<model>` | `OPENAI_API_KEY` | `pip install langchain-openai` |
| Ollama (local) | `ollama:<model>` | none | `pip install langchain-ollama` |

Model names change often. If the provider answers "model not found", copy the current
name from its model list (Groq: https://console.groq.com/docs/models).

**Free-tier limits.** Groq caps requests and tokens per minute and per day, separately
for each model (https://console.groq.com/docs/rate-limits). One resume review uses a few
thousand tokens. When a limit is hit, the app says so and asks you to wait; it does not
retry on its own.

## How the AI parts work

**Resume review** (`backend/app/ai/analyzer.py`). The uploaded file is converted to text
(`resume_parser.py`) and sent to the model with a rubric. The model must answer in the
`ResumeAnalysis` schema (`model.with_structured_output(...)`), so the backend receives
typed fields, not prose to parse. The model gives four scores out of 10; the overall
score is their weighted sum, calculated in Python (impact 35%, skills fit 30%, ATS
readiness 20%, clarity 15%). The same four scores therefore always give the same total,
and the page can show how the number was built.

**Matching, in two tiers.** Browsing uses `matching.py`: plain skill overlap between the
job's listed skills and the resume. It is instant, free and repeatable. The LLM comparison
(`match_resume_to_job`) runs only when a candidate presses "Check my fit" or applies. If
the model is down when someone applies, the application is still saved, without a score.

**Chatbot** (`backend/app/ai/chatbot.py`). A `create_agent` agent with five tools:
`search_jobs`, `get_job_details`, `get_my_resume_review`, `recommend_jobs_for_me`,
`get_my_applications`. The tools run the same database queries as the REST API, and are
built per request so they can only read the current user's data. This is a tool-calling
agent and not RAG on purpose: jobs live in SQL, change constantly and are filtered by exact
fields, so a query is more accurate than a vector search and the model cannot "retrieve" a
job that does not exist. Replies are streamed as server-sent events
(`routers/chat.py` to `frontend/src/lib/sse.js`).

## Project layout

```
backend/
  app/
    main.py            FastAPI app, routers, 503 handler for AI failures
    config.py          settings from .env
    models.py          User, Job, Resume, Application, ChatMessage
    schemas.py         request/response shapes
    services.py        queries shared by the API and the chatbot tools
    matching.py        skill overlap (no LLM)
    routers/           auth, jobs, resumes, applications, chat
    ai/
      llm.py           the one place that creates the chat model
      schemas.py       what the LLM must return
      analyzer.py      resume review + job match
      chatbot.py       agent, tools, streaming
      resume_parser.py PDF/DOCX/TXT to text
    seed.py            demo data
  tests/               84 tests, no API key or network needed
frontend/
  src/
    api.js             all HTTP calls
    auth.jsx           login state
    styles.css         design tokens for both themes, then every component's styles
    lib/sse.js         stream parser (tested)
    lib/theme.js       light/dark theme, remembered per browser
    pages/             Jobs, JobDetail, ResumePage, Applications, Recruiter, AuthPage
    components/        ChatWidget, HeroPreview, shared bits (cards, score ring, chips)
```

## Tests

```bash
cd backend && pytest          # 84 tests
cd frontend && npm test       # stream parser
```

Backend tests replace the LLM with a scripted model (`tests/fakes.py`), so they check
everything around the model: prompts, tool wiring, streaming, permissions, error
handling. They cannot tell you whether a real model's feedback is any good.

## Read this before you demo or deploy

**Not yet run against a real LLM.** The project was built and tested without an API key.
The code paths are covered with a stand-in model, but your first run with a real key is
the first real one. If structured output fails with your provider, try another model
first; if the chatbot never calls tools, the model you picked probably does not support
tool calling. Open models on Groq sometimes produce a tool call that does not fit the
schema; a failed review is retried once automatically. If it keeps happening, switch
`LLM_MODEL` to `groq:openai/gpt-oss-120b`.

**The scores are opinions.** An LLM's 7/10 is not calibrated: the same resume can score
a little differently on another run or another model. The rubric, the fixed weights and
an optional low `LLM_TEMPERATURE` reduce the spread; they do not remove it. To claim the
score means something, you would need to compare it with human ratings on a set of
resumes. The recruiter page says the score is a reading aid for the same reason.

**Prompt injection is reduced, not solved.** Resume and job text are wrapped in tags,
the tags are stripped from user text, and the prompt tells the model to treat them as
data. A determined candidate can still try to talk the model into a higher score.

**Before putting it on the internet:**
- Add rate limiting. The chat endpoint is open to anonymous visitors and every message
  costs you tokens.
- Set a long random `SECRET_KEY`.
- Move from SQLite to PostgreSQL (`DATABASE_URL`) and add Alembic migrations; tables are
  currently created with `create_all`.
- The login token is kept in `localStorage`, which is simple but readable by any script
  on the page. An httpOnly cookie is safer.
- Resume text is stored in the database. It is personal data: decide how long you keep
  it and who can see it.

**Known gaps:** scanned (image-only) PDFs are rejected because there is no OCR; there is
no email verification or password reset; recruiters cannot edit a job's text after
posting (only close, reopen or delete); the frontend has no component tests.
