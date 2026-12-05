
from typing import Optional
from datetime import datetime

import csv
import io
import json
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    UploadFile,
    File,
    status,
)
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.core.deps import get_current_user
from app.core.config import settings
from app.models import User, JobPosting

from app.services.market_service import (
    get_market_analytics_summary,
    compare_user_skill_gap,
)

from app.services.adzuna_sync_service import sync_adzuna_jobs
from market_engine.skill_extractor import extract_skills


router = APIRouter(
    prefix="/market",
    tags=["Market Intelligence & Skill Gap"],
)

logger = logging.getLogger(__name__)


# ============================================================
# MARKET ANALYTICS
# ============================================================

@router.get("/analytics")
def get_market_analytics(
    data_origin: str = Query(
        "synthetic_demo",
        description="synthetic_demo, collected, imported, or all",
    ),
    role: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Return market analytics for the requested data source.

    synthetic_demo = synthetic demonstration data
    collected      = live-collected job postings
    imported       = user-imported job postings
    all            = all available sources

    The source is explicitly labelled to avoid confusing
    demonstration data with real job-market observations.
    """

    allowed_origins = {
        "synthetic_demo",
        "collected",
        "imported",
        "all",
    }

    if data_origin not in allowed_origins:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Invalid data_origin. Choose synthetic_demo, "
                "collected, imported, or all."
            ),
        )

    return get_market_analytics_summary(
        data_origin=data_origin,
        role_filter=role,
        db=db,
    )



@router.get("/jobs")
def list_market_jobs(
    role: Optional[str] = None,
    data_origin: str = Query("all", description="all, collected, imported, synthetic_demo"),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Return job/internship cards and the source-provided application URL.

    Demo postings are clearly labelled and should not be treated as live vacancies.
    Only collected/imported records with a real source URL can be opened as applications.
    """
    allowed = {"all", "collected", "imported", "synthetic_demo"}
    if data_origin not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid data_origin. Choose one of: {', '.join(sorted(allowed))}.")
    query = db.query(JobPosting)
    if data_origin != "all":
        query = query.filter(JobPosting.data_origin == data_origin)
    if role:
        term = f"%{role.strip()}%"
        query = query.filter((JobPosting.title.ilike(term)) | (JobPosting.category.ilike(term)) | (JobPosting.description.ilike(term)))
    rows = query.order_by(JobPosting.posted_date.desc().nullslast(), JobPosting.created_at.desc()).limit(limit).all()
    return {"count": len(rows), "data_origin": data_origin, "jobs": [{
        "id": row.id, "title": row.title, "company": row.company, "location": row.location,
        "description": (row.description or "")[:700], "url": row.url, "category": row.category,
        "salary_min": row.salary_min, "salary_max": row.salary_max, "experience_level": row.experience_level,
        "skills": row.skills_extracted or [], "data_origin": row.data_origin,
        "posted_date": row.posted_date.isoformat() if row.posted_date else None,
        "is_demo": bool(row.is_demo or row.data_origin == "synthetic_demo"),
    } for row in rows]}

# ============================================================
# STUDENT SKILL GAP
# ============================================================

@router.get("/skill-gap")
def get_student_skill_gap(
    role_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Compare a student's verified skills against the target
    career's required skills and market demand.
    """

    target = role_id or current_user.target_role or "sde"

    return compare_user_skill_gap(
        current_user.id,
        target,
        db,
    )


# ============================================================
# ADZUNA LIVE MARKET DATA SYNCHRONIZATION
# ============================================================

@router.post("/sync-adzuna")
def sync_market_jobs(
    role: str = Query(
        "Data Analyst",
        min_length=2,
        max_length=100,
    ),
    country: str = Query(
        "in",
        min_length=2,
        max_length=2,
    ),
    pages: int = Query(
        1,
        ge=1,
        le=3,
    ),
    results_per_page: int = Query(
        20,
        ge=1,
        le=100,
    ),
    location: str = Query(
        "",
        max_length=100,
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Fetch live job postings from Adzuna and save them into
    the application's JobPosting database.

    Authentication is required.

    Duplicate Adzuna source IDs are skipped.
    Existing demonstration and imported data are preserved.
    """

    try:
        result = sync_adzuna_jobs(
            db=db,
            role=role,
            country=country.lower(),
            pages=pages,
            results_per_page=results_per_page,
            location=location,
        )

        return result

    except Exception as exc:
        logger.exception(
            "Adzuna market synchronization failed."
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Adzuna synchronization failed. "
                "Check the backend logs for details."
            ),
        ) from exc


# ============================================================
# JOB POSTING IMPORT
# ============================================================

MAX_IMPORT_BYTES = 2 * 1024 * 1024
MAX_IMPORT_ROWS = 2000


def _posting_key(
    source_job_id,
    title,
    company,
    location,
) -> tuple:
    """
    Create a normalized identity for duplicate detection.
    """

    if source_job_id:
        return (
            "id",
            str(source_job_id).strip().lower(),
        )

    return (
        "tcl",
        (title or "").strip().lower(),
        (company or "").strip().lower(),
        (location or "").strip().lower(),
    )


@router.post("/import")
async def import_job_postings(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Import job postings from a CSV or JSON file.

    Maximum file size: 2 MB.
    Maximum rows: 2000.

    Imported postings are labelled data_origin='imported'.
    Duplicate records are skipped.
    """

    content = await file.read(
        MAX_IMPORT_BYTES + 1
    )

    if len(content) > MAX_IMPORT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Import file exceeds the 2MB limit.",
        )

    filename = (
        file.filename or ""
    ).lower()

    try:
        if filename.endswith(".json"):

            data = json.loads(
                content.decode("utf-8")
            )

            rows = (
                data
                if isinstance(data, list)
                else [data]
            )

            if not all(
                isinstance(row, dict)
                for row in rows
            ):
                raise ValueError(
                    "JSON must contain an object or list of objects."
                )

            source = "imported_file"

        elif filename.endswith(".csv"):

            rows = list(
                csv.DictReader(
                    io.StringIO(
                        content.decode(
                            "utf-8",
                            errors="replace",
                        )
                    )
                )
            )

            source = "imported_csv"

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Unsupported file format. "
                    "Upload a CSV or JSON file."
                ),
            )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Could not parse the import file. "
                "Check that it contains valid CSV or JSON."
            ),
        ) from exc

    if len(rows) > MAX_IMPORT_ROWS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Too many rows ({len(rows)}). "
                f"The limit is {MAX_IMPORT_ROWS}."
            ),
        )

    seen = {
        _posting_key(
            source_job_id,
            title,
            company,
            location,
        )
        for (
            source_job_id,
            title,
            company,
            location,
        ) in db.query(
            JobPosting.source_job_id,
            JobPosting.title,
            JobPosting.company,
            JobPosting.location,
        ).all()
    }

    created = 0
    skipped = 0

    try:
        for item in rows:

            title = (
                str(item.get("title") or "Job Title")[:200]
            )

            company = (
                str(item.get("company") or "Company")[:200]
            )

            location = (
                str(item.get("location") or "Remote")[:100]
            )

            source_job_id = (
                item.get("id")
                or item.get("source_job_id")
                or item.get("job_id")
            )

            key = _posting_key(
                source_job_id,
                title,
                company,
                location,
            )

            if key in seen:
                skipped += 1
                continue

            seen.add(key)

            description = str(
                item.get("description") or ""
            )[:10000]

            skills = item.get("skills_extracted")

            if not isinstance(skills, list):
                skills = extract_skills(
                    description
                )

            salary_min = item.get("salary_min")
            salary_max = item.get("salary_max")

            db.add(
                JobPosting(
                    source=source,
                    source_job_id=(
                        str(source_job_id)[:100]
                        if source_job_id
                        else None
                    ),
                    title=title,
                    company=company,
                    location=location,
                    description=description,
                    url=(
                        str(item.get("url") or "")[:500]
                        or None
                    ),
                    category=str(
                        item.get("category")
                        or "Software Engineering"
                    )[:100],
                    salary_min=salary_min,
                    salary_max=salary_max,
                    experience_level=str(
                        item.get("experience_level")
                        or "entry"
                    )[:50],
                    skills_extracted=skills,
                    is_demo=False,
                    data_origin="imported",
                )
            )

            created += 1

        db.commit()

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Job posting import failed."
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "The import failed because a row contained "
                "invalid values. No imported rows were saved."
            ),
        ) from exc

    return {
        "success": True,
        "imported_count": created,
        "skipped_duplicates": skipped,
        "data_origin": "imported",
        "message": (
            f"Imported {created} new postings "
            f"({skipped} duplicates skipped)."
        ),
    }


# ============================================================
# EXTERNAL INTEGRATION STATUS
# ============================================================

@router.get("/status")
def get_external_adapters_status():
    """
    Report integration configuration.

    IMPORTANT:
    'configured' means credentials exist. It does not prove
    that the external service is reachable or authenticated.
    """

    has_adzuna = bool(
        settings.ADZUNA_APP_ID
        and settings.ADZUNA_APP_KEY
    )

    has_llm = bool(
        settings.LLM_API_KEY
    )

    has_smtp = bool(
        settings.SMTP_HOST
    )

    return {
        "integrations": {
            "adzuna_api": {
                "status": (
                    "configured"
                    if has_adzuna
                    else "not_configured"
                ),
                "description": (
                    "Adzuna job collection credentials."
                ),
                "credentials_configured": has_adzuna,
            },
            "llm_service": {
                "status": (
                    "configured"
                    if has_llm
                    else "not_configured"
                ),
                "description": (
                    "Language-model credentials for AI feedback."
                ),
                "credentials_configured": has_llm,
            },
            "email_smtp": {
                "status": (
                    "configured"
                    if has_smtp
                    else "development_console_fallback"
                ),
                "description": (
                    "Email delivery configuration for OTP messages."
                ),
                "credentials_configured": has_smtp,
            },
        }
    }

