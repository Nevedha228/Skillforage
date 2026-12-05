from typing import Any, Dict, List

PROJECT_XP = {
    "Beginner": 100,
    "Easy": 100,
    "Intermediate": 250,
    "Medium": 250,
    "Advanced": 500,
    "Hard": 500,
    "Expert": 1000,
    "Industry": 1000,
    "Industry-level": 1000,
}

TECH_REASONS = {
    "HTML": "Structure the user interface with semantic markup.",
    "CSS": "Control layout, spacing, and responsive presentation.",
    "JavaScript": "Handle client-side interaction and DOM updates.",
    "React": "Compose reusable UI and manage view state.",
    "Python": "Implement business logic, data processing, or APIs.",
    "FastAPI": "Expose validated HTTP endpoints quickly.",
    "Java": "Build typed backend services or Android/desktop tools.",
    "SQL": "Persist and query structured data with integrity.",
    "SQLAlchemy": "Map tables to objects and manage migrations.",
    "Git": "Version the work and collaborate through history.",
    "Docker": "Package a reproducible runtime for deployment.",
    "Pandas": "Clean, transform, and analyze tabular datasets.",
    "Redis": "Cache hot reads and coordinate rate limits.",
}


def project_xp_for_difficulty(difficulty: str) -> int:
    return PROJECT_XP.get((difficulty or "Beginner").title(), PROJECT_XP.get(difficulty or "Beginner", 100))


def _stack_from_skills(skills: List[str]) -> List[Dict[str, str]]:
    stack = []
    for skill in skills or []:
        stack.append({"technology": skill, "why": TECH_REASONS.get(skill, f"Use {skill} because it is required to implement this project.")})
    if not stack:
        stack = [{"technology": "Git", "why": TECH_REASONS["Git"]}]
    return stack


def _architecture_for(template: Any) -> Dict[str, Any]:
    skills = [s.lower() for s in (template.skills or [])]
    if any(s in skills for s in ["fastapi", "rest api", "sqlalchemy"]):
        layers = ["User Interface", "Backend API", "Business Logic", "Database", "External Services"]
        style = "layered-api"
    elif any(s in skills for s in ["html", "css", "javascript", "react"]):
        layers = ["Browser UI", "Client logic", "Static hosting", "Optional backend"]
        style = "static-or-spa"
    elif any(s in skills for s in ["pandas", "power bi", "statistics"]):
        layers = ["Data sources", "Cleaning / ETL", "Analytics store", "Dashboard"]
        style = "analytics-pipeline"
    else:
        layers = ["Interface", "Core logic", "Storage"]
        style = "modular"
    return {
        "style": style,
        "layers": layers,
        "diagram": " → ".join(layers),
        "narrative": template.architecture,
    }


def build_blueprint(template) -> Dict[str, Any]:
    skills = template.skills or []
    stack = _stack_from_skills(skills)
    architecture = _architecture_for(template)
    milestones = template.milestones or []
    detailed_milestones = []
    for idx, m in enumerate(milestones):
        title = m.get("title") if isinstance(m, dict) else str(m)
        detailed_milestones.append(
            {
                "id": m.get("id") if isinstance(m, dict) else f"m{idx+1}",
                "order": idx + 1,
                "title": title,
                "hours": m.get("hours") if isinstance(m, dict) else None,
                "what_you_build": title,
                "why_needed": f"This milestone is required to complete '{template.title}' in a verifiable sequence.",
                "skills_learned": skills[:3],
                "prerequisites": [f"Complete prior milestone {idx}"] if idx else ["Read the problem statement"],
                "steps": [
                    f"Review the expected outcome for: {title}",
                    "Implement the smallest working slice.",
                    "Write a check or screenshot that proves it works.",
                ],
                "practice_tasks": [f"Explain {title} in your README."],
                "validation": (template.evaluation_checklist or ["Manual demo of this milestone"])[:2],
                "completion_criteria": f"You can demonstrate {title} without skipping required files or tests.",
                "concept_lesson": _concept_for_milestone(title, skills),
            }
        )

    folder = {
        "README.md": "Problem, setup, architecture, and how to run tests.",
        "src/": "Application source.",
        "tests/": "Automated checks where applicable.",
        ".gitignore": "Ignore secrets, venv, node_modules, and build artifacts.",
    }
    return {
        "project_title": template.title,
        "problem_statement": template.problem_statement,
        "real_world_use_case": template.relevance,
        "objectives": [
            f"Deliver {d}" for d in (template.deliverables or ["a working prototype"])
        ],
        "expected_outcomes": template.deliverables or [],
        "target_users": ["Students", "Reviewers", "Internship recruiters"],
        "difficulty": template.difficulty,
        "xp_reward": project_xp_for_difficulty(template.difficulty),
        "prerequisites": [f"Year suitability: {template.year_suitability}", *(skills[:2] or ["Programming fundamentals"])],
        "skills_you_will_learn": skills,
        "recommended_stack": stack,
        "system_architecture": architecture,
        "component_architecture": detailed_milestones,
        "database_schema": _schema_hint(skills),
        "api_architecture": _api_hint(skills),
        "frontend_backend_responsibilities": {
            "frontend": "Capture input, display state, and call APIs or render static views.",
            "backend": "Validate input, apply rules, persist data, and return errors honestly.",
        },
        "folder_structure": folder,
        "required_software": ["Git", "A code editor", "Language runtime for the stack"],
        "environment_setup": [
            "Clone your repository.",
            "Create a virtualenv or install Node packages as required by the stack.",
            "Copy .env.example and never commit secrets.",
        ],
        "implementation_roadmap": detailed_milestones,
        "testing_and_debugging": template.evaluation_checklist or ["Write at least one automated or scripted check."],
        "security_and_validation": [
            "Validate all inputs.",
            "Do not store passwords in plaintext.",
            "Keep API keys out of the client.",
        ],
        "deployment": ["Document how a reviewer can run the project locally.", "Add a demo URL if you deploy."],
        "github_and_readme": [
            "Create an empty GitHub repository.",
            "Push with a README covering setup, architecture, and screenshots.",
            "Use https://github.com/<user>/<repo> format.",
        ],
        "future_enhancements": template.extensions or [],
        "interview_questions": [
            f"What problem does {template.title} solve?",
            "Which layer would you scale first and why?",
            "How did you test the riskiest component?",
        ],
        "datasets": template.datasets or [],
        "evaluation_checklist": template.evaluation_checklist or [],
    }


def _concept_for_milestone(title: str, skills: List[str]) -> Dict[str, str]:
    lower = (title or "").lower()
    if "api" in lower or "rest" in lower:
        return {
            "concept": "HTTP APIs",
            "what": "An API is a contract: a client sends a request and the server returns a structured response.",
            "why": "It lets a UI, CLI, or another service use your logic without copying the database.",
            "how": "Define routes, validate bodies, return status codes, and test with sample requests.",
        }
    if "database" in lower or "schema" in lower or "sql" in lower:
        return {
            "concept": "Relational modeling",
            "what": "Tables store entities; keys express relationships.",
            "why": "Projects need durable, queryable state instead of files alone.",
            "how": "Identify entities, add primary/foreign keys, and write the queries you will actually run.",
        }
    if "auth" in lower or "password" in lower:
        return {
            "concept": "Authentication",
            "what": "Prove who the user is before granting access.",
            "why": "Unprotected write endpoints are unsafe even in student projects.",
            "how": "Hash passwords, issue a session or token, and reject missing credentials.",
        }
    return {
        "concept": skills[0] if skills else "Implementation slice",
        "what": f"This step focuses on delivering: {title}.",
        "why": "Completing one verified slice keeps the project reviewable.",
        "how": "Build, run, and record evidence before moving on.",
    }


def _schema_hint(skills: List[str]) -> Dict[str, Any]:
    if any(s.lower() in {"sql", "sqlalchemy", "mysql", "postgresql"} for s in skills):
        return {
            "applicable": True,
            "tables": [
                {"name": "users", "fields": ["id", "email", "password_hash"]},
                {"name": "items", "fields": ["id", "user_id", "payload", "created_at"]},
            ],
            "relationships": ["items.user_id -> users.id"],
        }
    return {"applicable": False, "note": "This project does not require a relational database."}


def _api_hint(skills: List[str]) -> Dict[str, Any]:
    if any(s.lower() in {"fastapi", "rest api", "javascript", "react"} for s in skills):
        return {
            "applicable": True,
            "endpoints": [
                {"method": "GET", "path": "/health", "purpose": "Liveness check"},
                {"method": "POST", "path": "/items", "purpose": "Create a resource with validation"},
                {"method": "GET", "path": "/items", "purpose": "List resources for the current user"},
            ],
        }
    return {"applicable": False, "note": "This project can be completed without a public HTTP API."}


def enrich_milestone_with_videos(milestone: Dict[str, Any], skill: str) -> Dict[str, Any]:
    from app.services.youtube_service import search_skill_videos

    videos = search_skill_videos(skill or milestone.get("title", "programming"), "Beginner", max_results=3)
    return {**milestone, "youtube": videos}
