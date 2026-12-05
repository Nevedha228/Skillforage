# SkillForge AI 🚀

**From Zero to Interview-Ready** — An AI-powered career preparation platform built with React.js, FastAPI, and SQLite.

## 📌 About the Project

SkillForge AI is a career development platform designed to help students prepare for their careers and become interview-ready.

It helps students identify skill gaps, explore career opportunities, analyze resumes, follow personalized learning roadmaps, and improve their interview preparation.

## ✨ Key Features

- **Resume Analysis:** Upload resumes and receive ATS-style feedback and improvement suggestions.
- **Career Discovery:** Explore career opportunities and understand role requirements.
- **Skill Gap Analysis:** Identify missing skills based on career goals.
- **Personalized Learning Roadmaps:** Follow structured learning paths to improve technical skills.
- **Learning Hub:** Access learning resources and track learning progress.
- **Mock Interviews:** Practise interview questions and evaluate readiness.
- **Gamification:** Track progress through XP, milestones, streaks, and rewards.
- **Market Intelligence:** Explore job opportunities and career-related information.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| React.js | Frontend development |
| JavaScript | Application functionality |
| HTML5 | Webpage structure |
| CSS3 | Styling and layout |
| Vite | Frontend development and build tool |
| Python | Backend programming |
| FastAPI | Backend API development |
| SQLite | Database |
| SQLAlchemy | Database interaction |
| React Router | Frontend navigation |
| Recharts | Data visualization |

## 🏗️ Project Architecture

The application follows a client-server architecture.

1. React.js handles the frontend and user interactions.
2. FastAPI handles backend requests and application logic.
3. SQLite stores application data.
4. REST APIs enable communication between the frontend and backend.

## 📂 Project Structure

```text
SkillForge-AI/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── context/
│   │   ├── hooks/
│   │   └── api/
│   └── package.json
│
├── backend/
│   ├── app/
│   ├── scripts/
│   ├── requirements.txt
│   └── .env.example
│
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

- Python
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Nevedha228/Skillforage.git
cd Skillforage
```

### 2. Backend Setup

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m scripts.seed_db
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL provided by Vite, normally:

```text
http://localhost:5173
```

Backend API documentation:

```text
http://localhost:8000/docs
```

## 🔐 Environment Configuration

Configure the required environment variables in `backend/.env`.

Optional integrations include:

- SMTP configuration for email OTP delivery.
- Adzuna credentials for live job search.
- AI API credentials for AI Recruiter responses.
- YouTube API credentials for learning resources.
- Judge0 configuration for remote code execution.

**Important:** Never upload API keys, passwords, or private credentials to GitHub.

## 🚀 Future Enhancements

- Improve AI-based career recommendations.
- Enhance resume analysis and feedback.
- Integrate additional job search providers.
- Expand interview preparation features.
- Improve personalized learning recommendations.

## ⚠️ Limitations

- Resume ATS scoring is an estimated heuristic score, not an actual employer ATS result.
- AI interview feedback is intended for educational practice.
- Live job results depend on external provider availability and valid credentials.
- Code execution depends on the configured execution environment.

## 👩‍💻 Project Information

**Project Name:** SkillForge AI

**Category:** AI-Powered Career Development Platform

**Frontend:** React.js

**Backend:** Python FastAPI

**Database:** SQLite

**GitHub:** https://github.com/Nevedha228/Skillforage

---

*SkillForge AI – From Zero to Interview-Ready.*