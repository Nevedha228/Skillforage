# SkillForge AI

**From Zero to Interview-Ready** — a role-aware career preparation platform built with React + Vite, FastAPI, and SQLite.

## Run locally (Windows / PowerShell)

### 1. Backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your own API credentials when needed
python -m scripts.seed_db
uvicorn app.main:app --reload --port 8000
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again. Keep the backend terminal open.

### 2. Frontend (second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`). The Vite proxy forwards `/api` requests to FastAPI. API documentation is available at `http://localhost:8000/docs`.

## Main capabilities

- Email OTP registration/login and user-owned data.
- Career Discovery with role details and explicit target-role confirmation.
- Skill assessments, assessment history, skill evidence, and adaptive roadmap.
- Learning Hub with quiz-gated lesson completion and idempotent XP.
- Role-filtered project planner and coding practice with real execution where a supported sandbox/Judge0 is configured.
- Market Intelligence with clearly labelled demo/imported/collected records and provider-supplied application links.
- Resume parsing and ATS-style heuristic feedback; mock interviews and AI Recruiter fallback.
- Active hackathon filtering, Emergency Mode, streaks, XP, and rewards.
- **Career Journey & Motivation Engine:** the selected role and shared progress strip are visible across signed-in pages; readiness uses evidence from assessments, roadmap, role-matched projects, and completed interviews. It includes level progress, XP, milestones, and daily mission shortcuts. Switching target roles preserves a separate journey record for each role.

Career readiness is an internal preparation indicator, **not** a job guarantee. Missing skill evidence contributes zero rather than assumed proficiency. XP is awarded by verified backend actions and duplicate grants are guarded where supported; mission cards are recommendations, not fake completion claims.

## Configuration (`backend/.env`; template: `backend/.env.example`)

| Variable | Purpose |
|---|---|
| `SMTP_*` | Email OTP delivery. Without SMTP, development OTP is printed in the backend console; configure SMTP for real email delivery. |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Optional live job search/sync. Restart the backend after changing values. Credentials being present does not guarantee provider availability. |
| `LLM_API_KEY` | Optional Gemini/OpenAI-compatible AI Recruiter responses. Without it, the built-in fallback is used. |
| `YOUTUBE_API_KEY` | Optional richer video search; fallback resources may use search links. |
| `CODE_RUNNER_MODE` | `auto` by default. Local sandbox support is Linux-dependent; Windows users can use WSL2 or configure Judge0. |
| `JUDGE0_URL`, `JUDGE0_API_KEY` | Optional remote code execution provider. |
| `ADMIN_EMAILS` | Comma-separated accounts allowed to curate/import shared hackathon data. Empty means nobody has admin import access. |
| `CORS_ORIGINS` | Allowed web origins; local Vite origins are the default. |

Do not commit `.env` or database files. A clean database is created on startup and populated with bundled starter content by `python -m scripts.seed_db`.

## Tests and validation

```powershell
cd backend
python -m pytest -q

# From frontend/
npm test
npm run build
npx oxlint src
```

The backend suite and new Career Journey tests are included in the project. The frontend build should be run after `npm install` in your environment.

## Known limitations (not hidden)

- Resume ATS scoring is a heuristic estimate, not a commercial employer ATS result.
- Interview evaluation is educational rubric feedback and does not prove technical correctness or predict hiring outcomes.
- Live job results depend on valid provider credentials, network access, provider terms, and the provider's current listings. Demo examples are explicitly labelled.
- Hackathon feeds are not automatically refreshed from every event site; only eligible curated/verified records should be presented as active.
- Browser code cannot monitor activity inside a separate local VS Code window. Project progress is recorded in the app, not inferred from external editor activity.
- Code execution availability depends on a supported Linux sandbox or configured remote runner. A skipped test is not a live provider verification.
