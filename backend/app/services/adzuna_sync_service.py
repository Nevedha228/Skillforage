
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import JobPosting
from market_engine.adzuna_collector import fetch_adzuna_jobs
from market_engine.processor import process_jobs
from market_engine.skill_extractor import extract_skills_from_jobs


def sync_adzuna_jobs(
    db: Session,
    role: str = "Data Analyst",
    country: str = "in",
    pages: int = 1,
    results_per_page: int = 20,
    location: str = "",
) -> dict[str, Any]:
    """
    Fetch live Adzuna jobs and save them to the application's
    JobPosting table.

    Existing records and synthetic demo data are preserved.
    Duplicate Adzuna postings are skipped using source_job_id.
    """

    raw_jobs = fetch_adzuna_jobs(
        role=role,
        country=country,
        pages=pages,
        results_per_page=results_per_page,
        location=location,
    )

    processed_jobs = process_jobs(raw_jobs)
    jobs_with_skills = extract_skills_from_jobs(processed_jobs)

    created = 0
    skipped = 0
    now = datetime.now(timezone.utc)

    try:
        for job in jobs_with_skills:
            source_job_id = job.get("source_job_id")

            # Prevent importing the same Adzuna posting twice.
            existing = None

            if source_job_id:
                existing = (
                    db.query(JobPosting)
                    .filter(
                        JobPosting.source == "adzuna",
                        JobPosting.source_job_id == str(source_job_id),
                    )
                    .first()
                )

            if existing:
                skipped += 1
                continue

            posted_date = None
            created_at = job.get("created_at")

            if created_at:
                try:
                    posted_date = datetime.fromisoformat(
                        created_at.replace("Z", "+00:00")
                    )
                except (ValueError, AttributeError):
                    posted_date = None

            description = (job.get("description") or "")[:10000]
            title = (job.get("title") or "Unknown Job")[:200]
            company = (job.get("company") or "Not specified")[:200]
            location_value = (job.get("location") or "Not specified")[:100]
            category = (job.get("normalized_role") or job.get("category") or "Other")[:100]

            db.add(
                JobPosting(
                    source="adzuna",
                    source_job_id=str(source_job_id)[:100]
                    if source_job_id else None,
                    title=title,
                    company=company,
                    location=location_value,
                    description=description,
                    url=(job.get("url") or "")[:500] or None,
                    category=category,
                    salary_min=job.get("salary_min"),
                    salary_max=job.get("salary_max"),
                    experience_level="entry",
                    skills_extracted=job.get("skills") or [],
                    is_demo=False,
                    data_origin="collected",
                    posted_date=posted_date,
                )
            )
            created += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "success": True,
        "source": "adzuna",
        "data_origin": "collected",
        "query_role": role,
        "raw_jobs": len(raw_jobs),
        "processed_jobs": len(jobs_with_skills),
        "imported_jobs": created,
        "skipped_duplicates": skipped,
        "synced_at": now.isoformat(),
    }

