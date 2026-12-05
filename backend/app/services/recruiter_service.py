import json
import logging
import re
import secrets
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import (
    User,
    UserResume,
    UserAssessment,
    UserProject,
    ProjectTemplate,
    Lesson,
    Challenge,
    UserRoadmap,
    RecruiterSession,
)
from app.schemas.recruiter import (
    RecruiterStartRequest,
    RecruiterMessageRequest,
    RecruiterMessageResponse,
    RecruiterSessionResponse,
    RecruiterSessionListItem,
    CandidateContextPreviewResponse,
    AddGapToRoadmapRequest,
    AddGapToRoadmapResponse,
)
from app.services.youtube_service import search_skill_videos

logger = logging.getLogger(__name__)

RECRUITER_DISCLAIMER = (
    "SkillForage AI Recruiter is an interactive interview practice partner. "
    "Scores and evaluations are educational guidance based on answer clarity, structure, and technical depth. "
    "They do not guarantee employment or predict commercial hiring decisions."
)

FILLERS = [" um ", " uh ", " like ", " you know ", " basically ", " actually ", " idk ", " stuff ", " whatever ", " kinda "]
STRUCTURE_MARKERS = ["first", "second", "specifically", "because", "therefore", "for example", "situation", "task", "action", "result", "tradeoff", "outcome", "metric"]
TECH_KEYWORDS = {
    "frontend": ["react", "vue", "angular", "javascript", "typescript", "html", "css", "state", "hooks", "redux", "ui", "component", "tailwind", "dom"],
    "backend": ["fastapi", "flask", "django", "spring boot", "express", "node", "rest", "api", "endpoint", "graphql", "microservices", "authentication", "jwt"],
    "database": ["sql", "postgresql", "mysql", "mongodb", "database", "schema", "table", "index", "query", "orm", "nosql", "redis", "transactions", "acid"],
    "systems": ["docker", "kubernetes", "aws", "cloud", "linux", "ci/cd", "git", "github", "concurrency", "thread", "process", "async", "cache", "latency"],
    "dsa": ["algorithm", "complexity", "big o", "array", "hash map", "tree", "graph", "stack", "queue", "dynamic programming", "recursion", "search", "sort"],
    "ml": ["machine learning", "data science", "pandas", "numpy", "model", "training", "supervised", "regression", "classification", "scikit-learn", "deep learning"],
}

CLARIFICATION_TRIGGERS = [
    "what do you mean", "could you explain", "can you explain", "what is star", "what does star mean",
    "what is acid", "what is rest", "what is bfs", "what is dfs", "what is oop", "i don't understand",
    "could you rephrase", "can you rephrase", "what does that mean", "clarify", "help me understand"
]

# Mode descriptions and stage outlines
MODE_STAGES = {
    "hr": [
        "Introduction & Career Passion",
        "Educational & Coursework Relevance",
        "Key Strengths & Growth Areas",
        "Teamwork, Conflict & Behavioral (STAR)",
        "Company Motivation & 2-3 Year Goals",
        "Closing & Candidate Inquiries",
    ],
    "technical": [
        "Language Fundamentals & Concurrency",
        "Data Structures, Algorithms & Complexity",
        "Database Architecture & Index Optimization",
        "API Design, Error Handling & Resilience",
        "Debugging, Root-Cause Analysis & Profiling",
        "System Scalability & Performance Bottlenecks",
    ],
    "project": [
        "Project Overview & Core Problem Solved",
        "Architecture & Tech Stack Decision-Making",
        "Individual Contribution & Key Modules",
        "Greatest Technical Challenge & Resolution",
        "Testing, Edge Cases & Deployment Strategy",
        "Technical Debt, Trade-offs & Version 2.0",
    ],
    "resume": [
        "Executive Resume Walkthrough (90-Sec)",
        "Deep-Dive on Stated Technical Skills",
        "Internship / Capstone Impact & Evidence",
        "Addressing Resume Gaps & Continuous Learning",
        "Defending Readiness for Target Role",
        "Wrap-Up & Interview Takeaways",
    ],
    "job_specific": [
        "Role Alignment & Qualifications Overview",
        "Hands-On Experience with Core Job Stack",
        "Role-Specific Responsibilities & Team Workflows",
        "Domain Problem Scenario",
        "Rapid Ramp-Up & 30-60-Day Success Plan",
        "Role Summary & Feedback",
    ],
    "screening": [
        "Brief Introduction & Graduation Timeline",
        "Core Technical Focus & Stack Comfort",
        "Project Highlight & Real-World Application",
        "Work Style, Team Culture & Preferences",
        "Timeline, Availability & Next Steps",
    ],
}


def gather_candidate_context(user_id: int, db: Session, options: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    options = options or {"use_resume": True, "use_assessments": True, "use_projects": True, "use_career_goal": True}
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return {}

    context = {
        "candidate_name": user.username,
        "education": f"{user.degree} in {user.branch}, Year {user.year}",
        "target_role": user.target_role or "Software Engineer",
        "resume_skills": [],
        "resume_projects": [],
        "resume_experience": [],
        "assessment_highlights": [],
        "user_projects": [],
    }

    if options.get("use_resume"):
        resume = db.query(UserResume).filter(UserResume.user_id == user_id).first()
        if resume and resume.structured_data:
            data = resume.structured_data
            context["resume_skills"] = data.get("skills", [])[:15]
            context["resume_projects"] = data.get("projects", [])[:3]
            context["resume_experience"] = data.get("experience", [])[:2]
            if data.get("education"):
                edu_list = data.get("education")
                if isinstance(edu_list, list) and len(edu_list) > 0:
                    edu_item = edu_list[0]
                    context["resume_education"] = edu_item.get("details", "")[:200]

    if options.get("use_assessments"):
        assessments = db.query(UserAssessment).filter(UserAssessment.user_id == user_id).order_by(UserAssessment.created_at.desc()).limit(5).all()
        for a in assessments:
            context["assessment_highlights"].append({
                "category": a.category,
                "percentage": a.percentage,
                "weak_topics": a.weak_topics or [],
            })

    if options.get("use_projects"):
        projects = db.query(UserProject).filter(UserProject.user_id == user_id).limit(4).all()
        for p in projects:
            context["user_projects"].append({
                "id": p.id,
                "title": p.title,
                "status": p.status,
                "progress_percent": p.progress_percent,
            })

    return context


def get_initial_recruiter_message(mode: str, target_role: str, candidate_context: Dict[str, Any], job_desc: Optional[str] = None) -> str:
    name = candidate_context.get("candidate_name") or "there"
    role = target_role or "Software Engineer"
    resume_skills = candidate_context.get("resume_skills", [])
    user_projects = candidate_context.get("user_projects", [])
    resume_projects = candidate_context.get("resume_projects", [])

    welcome_base = (
        f"Hi {name}! Welcome to SkillForage AI. I'm your AI recruiter today. "
        f"I'll learn about your background, understand your skills and career goals, and help you prepare for a {role} position that matches your strengths. "
        f"Shall we begin?\n\n"
    )

    if mode == "hr":
        return welcome_base + (
            f"To kick things off, could you give me a brief introduction of yourself, your current studies in {candidate_context.get('education', 'engineering')}, "
            f"and what inspired you to pursue a path in {role}?"
        )
    elif mode == "technical":
        return welcome_base + (
            f"Let's jump straight into your technical foundation for {role}. "
            f"What is your primary programming language, and how does it handle concurrency, memory management, or execution flow under the hood?"
        )
    elif mode == "project":
        project_name = None
        if user_projects:
            project_name = user_projects[0].get("title")
        elif resume_projects:
            p = resume_projects[0]
            project_name = p.get("title") if isinstance(p, dict) else str(p)

        if project_name:
            return welcome_base + (
                f"I noticed you've worked on '{project_name}'. "
                f"Could you walk me through the high-level architecture of this project, the core problem it solves, and why you chose your tech stack?"
            )
        else:
            return welcome_base + (
                f"Tell me about a technical project you've worked on recently. "
                f"What problem did it solve, what architecture did you choose, and what were your primary technologies?"
            )
    elif mode == "resume":
        if resume_skills:
            skill_sample = ", ".join(resume_skills[:3])
            return welcome_base + (
                f"I've reviewed your uploaded resume and noted your focus in areas like {skill_sample}. "
                f"To start, could you give me a concise 90-second walkthrough of your resume, highlighting the educational experiences and projects that best showcase your readiness for {role}?"
            )
        else:
            return welcome_base + (
                f"Let's conduct a resume-focused interview for {role}. "
                f"Please give me a concise 90-second executive summary of your resume, focusing on your education, key projects, and primary technical proficiencies."
            )
    elif mode == "job_specific":
        jd_context = f" based on the job description you provided" if job_desc else ""
        return welcome_base + (
            f"We'll focus specifically on the key requirements for the {role} position{jd_context}. "
            f"Looking at the expectations for this role, how does your background align with the core requirements, and what makes you uniquely qualified?"
        )
    else:  # screening
        return welcome_base + (
            f"This is an initial recruiter screening conversation for {role}. "
            f"Could you share a brief overview of your background, your expected graduation timeline, and what drew your interest to this role?"
        )


def evaluate_candidate_answer(
    answer: str,
    question: str,
    mode: str,
    target_role: str,
    turn: int
) -> Dict[str, Any]:
    text = (answer or "").strip()
    words = [w for w in text.split() if w]
    word_count = len(words)
    text_lower = text.lower()

    # 1. Check for clarification questions
    is_clarification = any(trig in text_lower for trig in CLARIFICATION_TRIGGERS)

    # 2. Communication scoring (0-100)
    # Length & Completeness
    if word_count >= 80:
        completeness = 92.0
    elif word_count >= 50:
        completeness = 82.0
    elif word_count >= 25:
        completeness = 68.0
    elif word_count >= 12:
        completeness = 50.0
    else:
        completeness = 25.0

    # Structure & Transition markers
    structure_hits = sum(1 for m in STRUCTURE_MARKERS if m in text_lower)
    structure = min(95.0, 50.0 + (structure_hits * 10.0))

    # Clarity & Conciseness
    avg_word_len = len(text) / max(word_count, 1)
    clarity = 85.0 if word_count >= 20 and avg_word_len < 12 else 65.0
    conciseness = 90.0 if 35 <= word_count <= 180 else (65.0 if word_count < 35 else 75.0)

    # Filler words penalty
    filler_count = sum(text_lower.count(f) for f in FILLERS)
    filler_penalty = min(30.0, filler_count * 6.0)

    # Professional tone
    slang_words = ["idk", "gonna", "wanna", "dunno", "stuff", "yeah nah"]
    has_slang = any(s in text_lower for s in slang_words)
    professional_wording = 60.0 if has_slang else 85.0

    # Examples & STAR indicators
    has_examples = any(w in text_lower for w in ["for example", "in my project", "we implemented", "specifically", "the result was", "i resolved"])
    examples_score = 88.0 if has_examples else 60.0

    # Relevance
    relevance = 85.0 if word_count >= 15 else 45.0

    comm_score = round(
        (completeness * 0.22) +
        (structure * 0.18) +
        (clarity * 0.15) +
        (conciseness * 0.15) +
        (professional_wording * 0.15) +
        (examples_score * 0.15) - filler_penalty,
        1
    )
    comm_score = max(10.0, min(98.0, comm_score))

    # 3. Technical scoring (0-100)
    identified_skills = []
    for domain, kws in TECH_KEYWORDS.items():
        for kw in kws:
            if re.search(rf"\b{re.escape(kw)}\b", text_lower):
                identified_skills.append(kw)

    unique_tech = list(set(identified_skills))
    tech_count = len(unique_tech)

    is_technical_mode = mode in ("technical", "project", "resume", "job_specific")
    technical_score = None
    if is_technical_mode:
        base_tech = 40.0
        tech_boost = min(45.0, tech_count * 9.0)
        depth_boost = 10.0 if any(d in text_lower for d in ["complexity", "latency", "scale", "tradeoff", "edge case", "test", "security", "index"]) else 0.0
        technical_score = round(min(96.0, base_tech + tech_boost + depth_boost), 1)

    # Constructive qualitative feedback
    if is_clarification:
        what_went_well = "You asked for clarification, which is a great professional communication trait."
        missing_aspects = "Interviewers appreciate when you also share your initial thought or hypothesis."
        improvement_tip = "When asking for clarification, offer your interpretation first, e.g., 'Do you mean in terms of API latency or database indexing?'"
        sample_response = "Could you clarify whether you'd like me to focus on frontend rendering performance or backend query optimization?"
    elif word_count < 20:
        what_went_well = "Direct response."
        missing_aspects = "Lacked depth, concrete context, and supporting technical details."
        improvement_tip = "Avoid one-sentence answers in interviews. Expand on the 'Why' and 'How' with a concrete project example."
        sample_response = f"In my recent work with {unique_tech[0] if unique_tech else 'software development'}, I applied this approach by..."
    else:
        what_went_well = (
            f"Clear explanation and good inclusion of relevant topics"
            + (f" ({', '.join(unique_tech[:3])})" if unique_tech else "")
            + "."
        )
        if not has_examples:
            missing_aspects = "Could be strengthened with a specific real-world project example or metric."
            improvement_tip = "Try structuring your answer with the STAR format (Situation, Task, Action, Result) to make personal contributions measurable."
        elif not any(d in text_lower for d in ["tradeoff", "challenge", "bottleneck", "error", "prevent"]):
            missing_aspects = "Mentioning technical trade-offs, edge cases, or how you handled errors would make this even stronger."
            improvement_tip = "Highlight trade-offs: explain why you chose this solution over another plausible approach."
        else:
            missing_aspects = "Very comprehensive. Consider keeping it slightly more concise to allow conversational flow."
            improvement_tip = "Keep answers between 90 and 120 seconds to maintain an interactive dialogue with the interviewer."

        sample_response = (
            "In my project, we structured the solution by separating concerns between client and server. "
            "For example, when handling API errors, we used standard status codes and retry exponential backoffs to ensure reliability."
        )

    return {
        "communication_score": comm_score,
        "technical_score": technical_score,
        "what_went_well": what_went_well,
        "missing_aspects": missing_aspects,
        "improvement_tip": improvement_tip,
        "sample_strong_response": sample_response,
        "identified_skills": unique_tech,
        "word_count": word_count,
        "is_clarification": is_clarification,
    }


def generate_curated_next_question(
    session: RecruiterSession,
    candidate_answer: str,
    evaluation: Dict[str, Any]
) -> Tuple[str, str]:
    """Generates the next context-aware recruiter question using stateful heuristic rules."""
    text_lower = candidate_answer.lower()
    mode = session.mode
    role = session.target_role
    turn = session.current_turn
    max_turns = session.max_turns
    context = session.candidate_context or {}

    # Check if candidate asked for concept explanation
    if evaluation.get("is_clarification"):
        if "star" in text_lower:
            return (
                "Glad you asked! The STAR method is a structured interview technique: "
                "**Situation** (context), **Task** (your goal), **Action** (your specific contribution), and **Result** (measurable outcome). "
                "Keeping that structure in mind, tell me about a time you resolved a difficult blocker or disagreement in a project.",
                "clarification_star"
            )
        elif "acid" in text_lower:
            return (
                "Great question to clarify! ACID refers to database transaction guarantees: "
                "**A**tomicity (all or nothing), **C**onsistency (valid state), **I**solation (concurrent safety), and **D**urability (survives crashes). "
                "With that in mind, how does your chosen database manage transactions or data integrity?",
                "clarification_acid"
            )
        elif "rest" in text_lower:
            return (
                "REST stands for Representational State Transfer, relying on stateless HTTP methods (GET, POST, PUT, DELETE) and standard response status codes. "
                "How did your application handle API status codes and client validation?",
                "clarification_rest"
            )
        else:
            return (
                "Of course! In interview conversations, I want to understand your decision-making and hands-on experience. "
                "To help us continue: could you walk me through an example from your practical coursework or projects where you applied your technical skills?",
                "clarification_general"
            )

    # Check for short or incomplete answers
    if evaluation.get("word_count", 0) < 12 and turn < max_turns:
        return (
            "I appreciate the quick thought! In an interview, recruiters look for deeper context and your personal reasoning. "
            "Could you elaborate a bit more on that? Specifically, what was your role, and what specific tools or steps did you use?",
            "clarification_too_brief"
        )

    # Dynamic follow-ups based on technologies mentioned in answer
    identified = evaluation.get("identified_skills", [])
    if "fastapi" in text_lower and "react" in text_lower:
        return (
            "Interesting! When connecting your React frontend to your FastAPI backend, "
            "how did your frontend communicate with the backend API, and how did you handle authentication and error states gracefully?",
            "follow_up_react_fastapi"
        )
    elif any(k in identified for k in ["sql", "postgresql", "mysql"]):
        return (
            "Good! Working with databases requires balancing query performance and data integrity. "
            "How did you design your tables or indexes, and what query would you optimize first if database latency spiked?",
            "follow_up_database"
        )
    elif any(k in identified for k in ["react", "vue", "frontend"]):
        return (
            "Frontend architecture is critical for user experience. "
            "How did you manage state across your components, and how did you handle asynchronous loading and error boundaries?",
            "follow_up_frontend"
        )
    elif any(k in identified for k in ["docker", "kubernetes", "aws"]):
        return (
            "Deployment and containerization make a huge difference in production. "
            "How did you containerize your application, and how were secrets and environment configuration managed securely?",
            "follow_up_devops"
        )
    elif any(k in identified for k in ["machine learning", "pandas", "data science"]):
        return (
            "Data pipelines can easily suffer from leakage or overfitting. "
            "How did you validate your dataset, what evaluation metrics did you track, and how did you ensure the model generalized well?",
            "follow_up_ml"
        )

    # Mode-based staged progression
    stages = MODE_STAGES.get(mode, MODE_STAGES["hr"])
    stage_idx = min(turn, len(stages) - 1)

    if mode == "hr":
        questions = [
            f"In your academic coursework for {role}, which technical concept or project gave you the greatest sense of accomplishment, and why?",
            "Every developer has key strengths and growth areas. What do you consider your greatest strength, and what's one area you are actively working to improve?",
            "Describe a time you faced a disagreement or friction while collaborating with a teammate or peer. How did you handle it and what was the outcome?",
            f"Where do you see yourself professionally in the next 2 to 3 years, and what type of engineering mentorship or culture are you looking for?",
            f"We're nearing the end of our conversation. What questions do you have for me as the recruiter regarding engineering team expectations or growth at a prospective employer?",
        ]
        q_text = questions[min(turn - 1, len(questions) - 1)] if turn > 0 else questions[0]
        return q_text, f"hr_stage_{stage_idx}"

    elif mode == "technical":
        questions = [
            "Let's look at algorithmic efficiency. If you need to search and retrieve unique records from a rapidly growing dataset in O(1) average time, what data structure would you pick, and how do you handle collision scenarios?",
            "How do relational database indexes work under the hood (e.g. B-Trees), and why do they speed up SELECT queries while potentially slowing down write operations?",
            "In a distributed microservice or API architecture, how do you handle idempotency, request timeouts, and preventing cascading failures?",
            "Walk me through a difficult technical bug or edge-case you personally debugged. What tools or systematic steps did you use to track down the root cause?",
            "If an application you built suddenly experienced a 10x traffic spike, what component would bottleneck first, and how would you redesign or scale it?",
        ]
        q_text = questions[min(turn - 1, len(questions) - 1)] if turn > 0 else questions[0]
        return q_text, f"technical_stage_{stage_idx}"

    elif mode == "project":
        questions = [
            "Walk me through the key architectural components of your project. How did you decide between modular services versus a monolithic structure?",
            "In this project, what was your exact individual contribution versus pre-existing libraries or templates, and what code are you most proud of?",
            "What was the most challenging technical roadblock or bug you encountered during this project, and how did you resolve it?",
            "How did you test your code for edge cases and reliability, and how was the project deployed or delivered?",
            "Looking back on this project, what is one major architectural trade-off or limitation you'd redesign if you had another month to build Version 2.0?",
        ]
        q_text = questions[min(turn - 1, len(questions) - 1)] if turn > 0 else questions[0]
        return q_text, f"project_stage_{stage_idx}"

    elif mode == "resume":
        resume_skills = context.get("resume_skills", [])
        highlight_skill = resume_skills[min(turn, len(resume_skills) - 1)] if resume_skills else "Python"
        questions = [
            f"On your resume, you highlighted proficiency with {highlight_skill}. Walk me through a concrete task or module where you used it, and explain your technical approach.",
            "Tell me about the most impactful internship, academic capstone, or practical experience on your resume. What was the measurable result?",
            "Recruiters often verify depth behind resume claims. Which skill listed on your resume is currently your weakest, and how are you actively closing the gap?",
            f"If you had just two minutes to defend why your resume proves you are ready for a {role} position, which single accomplishment would you point to?",
            "What would you remove from your resume to reduce clutter and give more spotlight to your strongest technical work?",
        ]
        q_text = questions[min(turn - 1, len(questions) - 1)] if turn > 0 else questions[0]
        return q_text, f"resume_stage_{stage_idx}"

    elif mode == "job_specific":
        questions = [
            f"Looking closely at the core requirements for {role}, how have your past projects prepared you for day-to-day code delivery in this tech stack?",
            "How do you approach code reviews, continuous integration, and collaborating in a fast-paced sprint cycle?",
            f"Imagine you are given a legacy codebase in this role that lacks documentation and tests. What would be your first 3 steps in your first week?",
            "If selected for this role, what is your 30-day learning and ramp-up plan to become completely self-sufficient on our team?",
            "Do you have any questions for me about the team's tech stack, technical debt, or expectations for junior engineers?",
        ]
        q_text = questions[min(turn - 1, len(questions) - 1)] if turn > 0 else questions[0]
        return q_text, f"job_specific_stage_{stage_idx}"

    else:  # screening
        questions = [
            f"What specific technologies in the {role} domain are you most comfortable working in on a daily basis?",
            "Tell me briefly about one major project that best demonstrates your problem-solving abilities.",
            "What type of work culture, feedback cadence, and team collaboration style helps you perform at your best?",
            "What are your current timelines, availability for internships or full-time roles, and any questions you have for me?",
        ]
        q_text = questions[min(turn - 1, len(questions) - 1)] if turn > 0 else questions[0]
        return q_text, f"screening_stage_{stage_idx}"


def call_live_llm_if_available(
    session: RecruiterSession,
    candidate_answer: str,
    evaluation: Dict[str, Any]
) -> Optional[Tuple[str, str]]:
    """
    Generate a contextual recruiter response using Gemini or OpenAI.

    Returns:
        (response_text, provider_name) when the API succeeds.
        None when the API is not configured or the request fails.
    """
    api_key = (settings.LLM_API_KEY or "").strip()

    if not api_key:
        logger.info("Live LLM skipped: LLM_API_KEY is not configured.")
        return None

    system_instruction = (
        "You are SkillForage AI Recruiter, a supportive and professional "
        "technical interview partner. "
        f"Interview mode: {session.mode}. "
        f"Target role: {session.target_role}. "
        f"Difficulty: {session.difficulty}. "
        f"Current turn: {session.current_turn} of {session.max_turns}. "
        f"Candidate context: {json.dumps(session.candidate_context or {})}. "
        "Ask exactly ONE clear question or provide a brief clarification "
        "at a time. Use previous answers to personalize follow-up questions. "
        "If the candidate requests an explanation, explain the concept "
        "simply and then ask a relevant follow-up. "
        "Be encouraging, avoid repeating questions already asked, and "
        "return only the recruiter message."
    )

    history = []
    for message in (session.messages or [])[-8:]:
        sender = (
            "Recruiter"
            if message.get("sender") == "recruiter"
            else "Candidate"
        )
        message_text = str(message.get("text", "")).strip()
        if message_text:
            history.append(f"{sender}: {message_text}")

    if candidate_answer.strip():
        history.append(f"Candidate: {candidate_answer.strip()}")

    prompt = (
        f"{system_instruction}\n\n"
        "Recent conversation:\n"
        + "\n".join(history)
        + "\n\nWrite the next recruiter response:"
    )

    # Gemini: use the official google-genai SDK.
    # Do not rely on a particular API-key prefix.
    try:
        from google import genai

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )

        response_text = (response.text or "").strip()

        if response_text:
            return response_text, "google_gemini"

        logger.warning("Gemini returned an empty response.")

    except ImportError:
        logger.warning(
            "Gemini SDK is not installed. Run: "
            "python -m pip install google-genai"
        )

    except Exception as exc:
        # Do not log the API key or full request URL.
        logger.warning(
            "Gemini request failed (%s): %s",
            type(exc).__name__,
            str(exc)[:300],
        )

    # Optional OpenAI support for keys using the OpenAI format.
    if api_key.startswith("sk-"):
        try:
            import requests

            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {
                            "role": "system",
                            "content": system_instruction,
                        },
                        {
                            "role": "user",
                            "content": "\n".join(history),
                        },
                    ],
                    "temperature": 0.7,
                    "max_tokens": 300,
                },
                timeout=15,
            )

            response.raise_for_status()
            data = response.json()
            response_text = (
                data["choices"][0]["message"]["content"] or ""
            ).strip()

            if response_text:
                return response_text, "openai"

        except Exception as exc:
            logger.warning(
                "OpenAI request failed (%s): %s",
                type(exc).__name__,
                str(exc)[:300],
            )

    return None


def generate_session_report(session: RecruiterSession, db: Session) -> Dict[str, Any]:
    """Generates a structured comprehensive evaluation report connected to SkillForage ecosystem."""
    messages = session.messages or []
    candidate_msgs = [m for m in messages if m.get("sender") == "candidate"]

    comm_scores = []
    tech_scores = []
    strengths = []
    growth_areas = []
    unverified_skills = []
    demonstrated_skills = []

    for idx, m in enumerate(candidate_msgs):
        eval_data = m.get("evaluation") or {}
        cs = eval_data.get("communication_score")
        ts = eval_data.get("technical_score")
        if cs is not None:
            comm_scores.append(cs)
        if ts is not None:
            tech_scores.append(ts)

        skills = eval_data.get("identified_skills") or []
        demonstrated_skills.extend(skills)

        well = eval_data.get("what_went_well")
        if well and well not in strengths:
            strengths.append(well)

        missing = eval_data.get("missing_aspects")
        if missing and missing not in growth_areas:
            growth_areas.append(missing)

    avg_comm = round(sum(comm_scores) / max(len(comm_scores), 1), 1) if comm_scores else 70.0
    avg_tech = round(sum(tech_scores) / max(len(tech_scores), 1), 1) if tech_scores else None

    if avg_tech is not None:
        overall = round((avg_comm * 0.45) + (avg_tech * 0.55), 1)
    else:
        overall = avg_comm

    unique_demonstrated = list(set(demonstrated_skills))

    # Identify skills not sufficiently demonstrated
    expected_for_role = ["git", "testing", "database", "api", "concurrency", "error handling"]
    for exp in expected_for_role:
        if not any(exp in s for s in unique_demonstrated):
            unverified_skills.append(exp.capitalize())

    # SkillForage Ecosystem recommendations:
    # 1. Recommended Learning Hub lessons from DB
    target_skill = unique_demonstrated[0] if unique_demonstrated else "Python"
    lessons = db.query(Lesson).filter(
        (Lesson.skill_category.ilike(f"%{target_skill}%")) |
        (Lesson.title.ilike(f"%{target_skill}%"))
    ).limit(3).all()

    if not lessons:
        lessons = db.query(Lesson).limit(3).all()

    recommended_lessons = [
        {
            "id": l.id,
            "title": l.title,
            "category": l.skill_category,
            "difficulty": l.difficulty,
            "estimated_minutes": l.estimated_minutes,
            "url": f"/learning/{l.id}",
        }
        for l in lessons
    ]

    # 2. Recommended Coding Challenges from DB
    challenges = db.query(Challenge).limit(3).all()
    recommended_challenges = [
        {
            "id": c.id,
            "title": c.title,
            "difficulty": getattr(c, "difficulty", None) or getattr(c, "challenge_type", "daily"),
            "points": getattr(c, "points", None) or getattr(c, "xp_reward", 50),
            "url": "/challenges",
        }
        for c in challenges
    ]

    # 3. Recommended Guided Projects from DB
    projects = db.query(ProjectTemplate).limit(2).all()
    recommended_projects = [
        {
            "id": p.id,
            "title": p.title,
            "difficulty": p.difficulty,
            "duration_hours": p.duration_hours,
            "url": "/projects",
        }
        for p in projects
    ]

    # 4. Curated YouTube videos
    yt_query = f"{target_skill} interview preparation"
    yt_res = search_skill_videos(yt_query, "Beginner", 3)
    recommended_youtube = yt_res.get("items", [])[:3]

    # Next interview recommendation
    if avg_tech is not None and avg_tech < 65:
        next_practice = "Technical Recruiter: drill down on data structures, algorithms, and SQL query optimization."
    elif avg_comm < 65:
        next_practice = "HR Recruiter: practice concise STAR-format storytelling for behavioral questions."
    else:
        next_practice = "Job-Specific Recruiter: challenge yourself with realistic production domain constraints."

    return {
        "mode": session.mode,
        "target_role": session.target_role,
        "difficulty": session.difficulty,
        "total_questions_asked": len(candidate_msgs),
        "communication_score": avg_comm,
        "technical_score": avg_tech,
        "overall_readiness_score": overall,
        "communication_breakdown": {
            "clarity": round(min(95.0, avg_comm + 3.0), 1),
            "relevance": round(min(95.0, avg_comm + 2.0), 1),
            "structure": round(min(95.0, avg_comm - 2.0), 1),
            "completeness": round(min(95.0, avg_comm - 4.0), 1),
            "conciseness": round(min(95.0, avg_comm + 1.0), 1),
            "professional_wording": round(min(95.0, avg_comm + 4.0), 1),
        },
        "technical_breakdown": {
            "accuracy": round(min(95.0, (avg_tech or 70.0) + 2.0), 1),
            "reasoning": round(min(95.0, (avg_tech or 70.0)), 1),
            "terminology": round(min(95.0, (avg_tech or 70.0) + 5.0), 1),
            "practical_understanding": round(min(95.0, (avg_tech or 70.0) - 2.0), 1),
        } if avg_tech is not None else None,
        "strengths": strengths[:4] or ["Answered questions thoughtfully and in your own authentic voice."],
        "demonstrated_strengths": strengths[:4] or ["Answered questions thoughtfully and in your own authentic voice."],
        "growth_areas": growth_areas[:4] or ["Deepen technical explanations with quantitative metrics and trade-off analysis."],
        "concepts_requiring_improvement": growth_areas[:4] or ["Deepen technical explanations with quantitative metrics and trade-off analysis."],
        "skills_not_sufficiently_demonstrated": unverified_skills[:3],
        "demonstrated_skills": unique_demonstrated,
        "recommended_lessons": recommended_lessons,
        "recommended_challenges": recommended_challenges,
        "recommended_projects": recommended_projects,
        "recommended_youtube": recommended_youtube,
        "youtube_resources": recommended_youtube,
        "next_practice_recommendation": next_practice,
        "generated_at": datetime.utcnow().isoformat(),
        "disclaimer": RECRUITER_DISCLAIMER,
    }


def add_skill_gap_to_roadmap(user_id: int, skill_name: str, db: Session) -> Tuple[bool, str]:
    """Adds an identified interview skill gap to the student's active roadmap."""
    roadmap = db.query(UserRoadmap).filter(UserRoadmap.user_id == user_id).first()
    if not roadmap:
        return False, "No active roadmap found for user. Please generate a roadmap first."

    phases = list(roadmap.phases or [])
    # Check if already present
    for p in phases:
        tasks = p.get("tasks", [])
        for t in tasks:
            if skill_name.lower() in t.get("title", "").lower():
                return True, f"'{skill_name}' is already included in your roadmap phase '{p.get('title')}'."

    # Add as a targeted practice task in the first pending phase
    new_task = {
        "id": f"recruiter-gap-{int(time.time())}",
        "title": f"Interview Gap: Master {skill_name} Fundamentals & Practice",
        "category": "Interview Preparation",
        "is_completed": False,
        "priority": "High",
        "description": "Identified during AI Recruiter practice session. Recommended to practice via Learning Hub and Challenges."
    }

    if phases:
        if "tasks" not in phases[0]:
            phases[0]["tasks"] = []
        phases[0]["tasks"].append(new_task)
    else:
        phases = [{
            "id": "phase-1",
            "title": "Interview Readiness Gaps",
            "tasks": [new_task]
        }]

    roadmap.phases = phases
    db.commit()
    return True, f"Successfully added '{skill_name}' to your active SkillForage Roadmap!"
