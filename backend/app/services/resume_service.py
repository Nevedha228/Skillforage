import io
import re
from typing import Any, Dict, List, Optional, Tuple

from pypdf import PdfReader

from app.schemas.resume import ATSAnalysisResponse

ATS_DISCLAIMER = (
    "Estimated ATS-style compatibility score based on documented heuristics "
    "(section completeness, keyword alignment, achievement quality, and readability). "
    "This is not the exact score produced by any commercial applicant tracking system."
)

ATS_METHODOLOGY = {
    "max_score": 98,
    "components": {
        "section_completeness": "up to 30 pts: contact, summary, education, skills, projects, experience sections detected",
        "skill_keyword_alignment": "up to 30 pts: 3 pts per recognised skill keyword found (10 keywords = full marks)",
        "experience_and_projects": "20 pts if projects or experience present, otherwise 8",
        "achievement_quality": "10 pts if quantified/impact wording found (%, numbers, reduced/increased/improved), otherwise 4",
        "readability_formatting": "10 pts if extracted text length is 200-12000 characters, otherwise 5",
    },
    "note": "Heuristic educational estimate. It is NOT the score of any employer's or vendor's ATS.",
}

STANDARD_KEYWORDS = [
    "python", "java", "sql", "javascript", "react", "html", "css", "c++", "git", "github",
    "fastapi", "spring boot", "rest api", "mysql", "postgresql", "mongodb", "docker", "aws",
    "linux", "data structures", "algorithms", "oop", "dbms", "machine learning", "statistics",
    "pandas", "numpy", "power bi", "excel", "unit testing", "ci/cd", "agile", "problem solving",
]

SKILL_ALIASES = {
    "js": "javascript",
    "node": "javascript",
    "postgres": "postgresql",
    "ml": "machine learning",
    "dsa": "data structures",
    "c plus plus": "c++",
}


def has_term(text_lower: str, term: str) -> bool:
    """Boundary-safe match. Plain \\b fails for terms ending in symbols (c++, c#, ci/cd)."""
    return re.search(rf"(?<![\w+#]){re.escape(term.lower())}(?![\w+#])", text_lower) is not None


def display_skill(term: str) -> str:
    special = {"sql": "SQL", "html": "HTML", "css": "CSS", "aws": "AWS", "oop": "OOP", "dbms": "DBMS",
               "ci/cd": "CI/CD", "c++": "C++", "c#": "C#", "rest api": "REST API", "mysql": "MySQL",
               "postgresql": "PostgreSQL", "mongodb": "MongoDB", "javascript": "JavaScript",
               "fastapi": "FastAPI", "github": "GitHub", "power bi": "Power BI"}
    low = term.lower()
    return special.get(low, term if any(c.isupper() for c in term) else term.title())


def detect_skills(text: str, vocabulary: Optional[List[str]] = None) -> List[str]:
    """Detect skills present in text from the standard list plus any extra vocabulary (e.g. role skills)."""
    low = (text or "").lower()
    candidates: Dict[str, str] = {}
    for kw in STANDARD_KEYWORDS + list(vocabulary or []):
        candidates.setdefault(kw.lower(), display_skill(kw))
    found = {disp for key, disp in candidates.items() if has_term(low, key)}
    for alias, canonical in SKILL_ALIASES.items():
        if has_term(low, alias) and canonical in candidates:
            found.add(candidates[canonical])
    return sorted(found)


def extract_text_from_pdf_stream(stream: io.BytesIO) -> str:
    try:
        reader = PdfReader(stream)
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n".join(text_parts).strip()
    except Exception:
        return ""


def extract_text_from_docx_stream(stream: io.BytesIO) -> str:
    try:
        from docx import Document
    except ImportError:
        return ""
    try:
        document = Document(stream)
        parts = [p.text for p in document.paragraphs if p.text]
        for table in document.tables:
            for row in table.rows:
                parts.append(" ".join(cell.text for cell in row.cells))
        return "\n".join(parts).strip()
    except Exception:
        return ""


def extract_resume_text(filename: str, content: bytes) -> Tuple[str, str, str]:
    """Returns (text, status, notes). status: ok, empty, unsupported, parse_error, image_only."""
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(content))
            if reader.is_encrypted:
                return "", "parse_error", "This PDF is password-protected. Remove the password and upload it again."
            len(reader.pages)
        except Exception:
            return "", "parse_error", "The file could not be read as a PDF. It may be corrupted; re-export it and try again."
        text = extract_text_from_pdf_stream(io.BytesIO(content))
        if text and len(text.strip()) >= 40:
            return text, "ok", "Extracted selectable text from PDF."
        if text:
            return text, "weak_text", "Very little text was extracted. The PDF may be image-based."
        return "", "image_only", (
            "No selectable text was found. This is often a scanned or image-only PDF. "
            "Export a text-based PDF or enable OCR locally; analysis was not invented from missing content."
        )
    if name.endswith(".docx"):
        text = extract_text_from_docx_stream(io.BytesIO(content))
        if text and len(text.strip()) >= 40:
            return text, "ok", "Extracted text from DOCX."
        return text, "parse_error", "DOCX parsing produced too little text. The file may be empty or corrupted."
    return "", "unsupported", "Only PDF and DOCX resumes are supported."


def parse_resume_sections(text: str, vocabulary: Optional[List[str]] = None) -> Dict[str, Any]:
    text_lower = text.lower()

    def extract_between(headings: List[str], next_headings: List[str]) -> str:
        for h in headings:
            pattern = rf"(?:^|\n)\s*{re.escape(h)}\s*:?\s*\n(.*?)(?=\n\s*(?:{'|'.join(re.escape(nh) for nh in next_headings)})\s*:?|\Z)"
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()
        return ""

    all_heads = [
        "education", "academic background", "technical skills", "skills", "projects",
        "experience", "internships", "certifications", "achievements", "summary",
    ]
    education_text = extract_between(["education", "academic background"], ["technical skills", "skills", "projects", "experience"])
    skills_text = extract_between(["technical skills", "skills", "technologies"], ["projects", "experience", "internships", "achievements"])
    projects_text = extract_between(["projects", "key projects", "academic projects"], ["experience", "internships", "certifications", "achievements"])
    experience_text = extract_between(["experience", "work experience", "internships"], ["projects", "certifications", "achievements", "education"])
    summary_text = extract_between(["summary", "professional summary", "about me"], ["education", "skills", "technical skills", "projects"])
    certs_text = extract_between(["certifications", "certificates"], all_heads)

    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    phone_match = re.search(r"(\+?\d[\d\s\-]{8,}\d)", text)

    skills_list = detect_skills(text, vocabulary)

    quantified = bool(re.search(r"\b\d+%|\b\d+\+|reduced|increased|improved\b", text_lower))

    return {
        "full_name": None,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
        "summary": summary_text or None,
        "education": [{"degree": "Extracted education", "details": education_text[:400]}] if education_text else [],
        "skills": skills_list,
        "projects": [{"title": "Extracted projects", "description": projects_text[:600]}] if projects_text else [],
        "experience": [{"role": "Extracted experience", "description": experience_text[:600]}] if experience_text else [],
        "certifications": [certs_text[:400]] if certs_text else [],
        "achievements": [],
        "quantified_accomplishments": quantified,
        "extraction_notes": {
            "missing_vs_unextracted": (
                "Empty sections mean the parser did not find those headings in the extracted text. "
                "They may still exist as images or unconventional headings."
            )
        },
    }


def analyze_ats_heuristics(text: str, job_desc: Optional[str] = None, structured: Optional[Dict[str, Any]] = None) -> ATSAnalysisResponse:
    text_lower = (text or "").lower()
    structured = structured or {}

    sections = {
        "Contact Information": bool(re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text_lower) or structured.get("email")),
        "Summary": any(h in text_lower for h in ["summary", "profile", "objective", "about"]) or bool(structured.get("summary")),
        "Education": any(h in text_lower for h in ["education", "b.tech", "b.e.", "degree", "university", "college"]) or bool(structured.get("education")),
        "Technical Skills": any(h in text_lower for h in ["skills", "technologies"]) or bool(structured.get("skills")),
        "Projects": any(h in text_lower for h in ["project"]) or bool(structured.get("projects")),
        "Experience / Internships": any(h in text_lower for h in ["experience", "internship", "intern"]) or bool(structured.get("experience")),
    }

    found_keywords, missing_keywords = [], []
    for kw in STANDARD_KEYWORDS:
        (found_keywords if has_term(text_lower, kw) else missing_keywords).append(display_skill(kw))

    section_score = (sum(1 for v in sections.values() if v) / len(sections)) * 30
    keyword_score = min(30.0, (len(found_keywords) / 10.0) * 30)
    experience_score = 20.0 if sections["Projects"] or sections["Experience / Internships"] else 8.0
    achievement_score = 10.0 if re.search(r"\b\d+%|\b\d+\+|reduced|increased|improved\b", text_lower) else 4.0
    readability = 10.0 if 200 <= len(text or "") <= 12000 else 5.0
    total_ats = int(round(section_score + keyword_score + experience_score + achievement_score + readability))
    total_ats = max(0, min(98, total_ats))

    suggestions = []
    if not sections["Summary"]:
        suggestions.append("Add a short professional summary using skills you actually have.")
    if not sections["Projects"]:
        suggestions.append("Add projects with problem, stack, and your contribution. Do not invent experience.")
    if not sections["Contact Information"]:
        suggestions.append("Include a reachable email so parsers can detect contact information.")
    if len(found_keywords) < 6:
        suggestions.append("Name the tools you used (Python, SQL, Git) if they are genuinely part of your work.")

    job_match_score = None
    missing_jd_keywords = None
    if job_desc and job_desc.strip():
        jd_lower = job_desc.lower()
        jd_keywords = [kw for kw in STANDARD_KEYWORDS if has_term(jd_lower, kw)]
        if jd_keywords:
            matched_jd = [kw for kw in jd_keywords if has_term(text_lower, kw)]
            missing_jd = [kw for kw in jd_keywords if kw not in matched_jd]
            job_match_score = int(round((len(matched_jd) / len(jd_keywords)) * 100))
            missing_jd_keywords = [display_skill(kw) for kw in missing_jd]
            suggestions.append(f"Against this job description, {len(matched_jd)} of {len(jd_keywords)} detected keywords appear in the resume.")

    components = {
        "section_completeness": round(section_score, 1),
        "skill_keyword_alignment": round(keyword_score, 1),
        "experience_and_projects": round(experience_score, 1),
        "achievement_quality": round(achievement_score, 1),
        "readability_formatting": round(readability, 1),
    }

    return ATSAnalysisResponse(
        ats_score_estimate=total_ats,
        disclaimer=ATS_DISCLAIMER,
        section_presence=sections,
        found_keywords=found_keywords[:20],
        missing_keywords=missing_keywords[:12],
        suggestions=suggestions,
        job_match_score=job_match_score,
        missing_job_keywords=missing_jd_keywords,
        score_components=components,
        methodology=ATS_METHODOLOGY,
    )
