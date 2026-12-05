"""Derive role matches, skills-to-learn and recommendations from a parsed resume.

Everything here is computed from (a) skills detected in the resume text, (b) the CareerRole
table and (c) stored JobPosting rows. Nothing is invented: when the database has no market
data the demand fields are None and the response says so.
"""
from collections import Counter
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import CareerRole, JobPosting
from app.services.resume_service import has_term


def role_vocabulary(db: Session) -> List[str]:
    vocab = set()
    for role in db.query(CareerRole).all():
        vocab.update((role.required_skills or {}).keys())
    return sorted(vocab)


def _market_demand(db: Session) -> Dict[str, Any]:
    postings = db.query(JobPosting.skills_extracted, JobPosting.data_origin).all()
    total = len(postings)
    counts: Counter = Counter()
    origins: Counter = Counter()
    for skills, origin in postings:
        origins[origin or "unknown"] += 1
        for s in set(skills or []):
            counts[s.lower()] += 1
    return {"total": total, "counts": counts, "origins": dict(origins)}


def build_resume_insights(db: Session, text: str, detected_skills: List[str], ats: Any) -> Dict[str, Any]:
    detected_lower = {s.lower() for s in detected_skills}
    text_lower = (text or "").lower()

    # --- role matching (weighted by each role's own required-skill weights)
    matches = []
    for role in db.query(CareerRole).all():
        req = role.required_skills or {}
        total_w = sum(req.values()) or 1
        have = [k for k in req if k.lower() in detected_lower or has_term(text_lower, k)]
        missing = sorted((k for k in req if k not in have), key=lambda k: -req[k])
        matches.append({
            "role_id": role.id,
            "title": role.title,
            "category": role.category,
            "match_percent": round(sum(req[k] for k in have) / total_w * 100),
            "matched_skills": have,
            "missing_skills": missing,
        })
    matches.sort(key=lambda m: -m["match_percent"])
    top_roles = matches[:3]

    # --- skills to learn, annotated with stored market demand
    demand = _market_demand(db)
    to_learn, seen = [], set()
    for m in top_roles:
        for skill in m["missing_skills"][:5]:
            if skill.lower() in seen:
                continue
            seen.add(skill.lower())
            cnt = demand["counts"].get(skill.lower(), 0)
            to_learn.append({
                "skill": skill,
                "needed_for": m["title"],
                "market_postings": cnt if demand["total"] else None,
                "market_percent": round(cnt / demand["total"] * 100, 1) if demand["total"] else None,
            })
    to_learn.sort(key=lambda x: -(x["market_postings"] or 0))
    market_note = (
        f"Demand figures come from {demand['total']} stored job postings (origin: "
        + ", ".join(f"{k}={v}" for k, v in demand["origins"].items())
        + "). Postings marked synthetic_demo are sample data, not live market data."
        if demand["total"] else "No stored job postings available, so market demand is not shown."
    )

    # --- strengths and recommendations, from what was actually found
    sections = ats.section_presence
    strengths = []
    if len(detected_skills) >= 8:
        strengths.append(f"{len(detected_skills)} recognisable technical skills are listed.")
    if sections.get("Projects"):
        strengths.append("Projects section detected.")
    if sections.get("Experience / Internships"):
        strengths.append("Experience or internship content detected.")
    if (ats.score_components or {}).get("achievement_quality", 0) >= 10:
        strengths.append("Quantified or impact-oriented wording detected.")
    if sections.get("Contact Information"):
        strengths.append("Contact email is machine-readable.")
    if top_roles and top_roles[0]["match_percent"] >= 50:
        strengths.append(f"Skills align with {top_roles[0]['title']} ({top_roles[0]['match_percent']}% of weighted role skills).")

    recs = list(ats.suggestions)
    for s in to_learn[:3]:
        recs.append(f"Learn {s['skill']} (required for {s['needed_for']}) and add it only once you can demonstrate it.")
    missing_sections = [k for k, v in sections.items() if not v]
    if missing_sections:
        recs.append("Add missing sections: " + ", ".join(missing_sections) + ".")

    return {
        "detected_skills": detected_skills,
        "strengths": strengths,
        "missing_skills": [s["skill"] for s in to_learn],
        "role_suggestions": top_roles,
        "skills_to_learn": to_learn,
        "market_data_note": market_note,
        "recommendations": recs,
    }
