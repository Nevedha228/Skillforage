import html
import io
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Response
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.core.deps import get_current_user
from app.models import User, UserResume
from app.schemas.resume import (
    ResumeProfileResponse,
    ATSAnalysisResponse,
    CompareJobDescriptionRequest,
    UpdateResumeRequest
)
from app.services.resume_service import (
    extract_resume_text,
    parse_resume_sections,
    analyze_ats_heuristics,
    ATS_DISCLAIMER
)
from app.services.resume_insights import build_resume_insights, role_vocabulary

router = APIRouter(prefix="/resumes", tags=["Resume Analyzer & Builder"])

MAX_RESUME_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_EXTENSIONS = (".pdf", ".docx")


@router.post("/upload")
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    keep_raw_file: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    filename = (file.filename or "").strip()
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Unsupported file type. Please upload a PDF (.pdf) or Word (.docx) resume.")

    content = await file.read(MAX_RESUME_SIZE_BYTES + 1)
    if len(content) > MAX_RESUME_SIZE_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="File size exceeds the 5MB maximum upload limit.")
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The uploaded file is empty.")

    # Verify the content really is what the extension claims (not just the filename).
    is_pdf = filename.lower().endswith(".pdf")
    if (is_pdf and not content.lstrip()[:5] == b"%PDF-") or (not is_pdf and not content.startswith(b"PK")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="The file content does not match its extension. It may be corrupted or renamed.")

    text, extraction_status, notes = extract_resume_text(filename, content)
    if extraction_status != "ok":
        # Never fabricate analysis from missing content.
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=notes)

    parsed_data = parse_resume_sections(text, role_vocabulary(db))
    ats_result = analyze_ats_heuristics(text, structured=parsed_data)
    insights = build_resume_insights(db, text, parsed_data["skills"], ats_result)

    resume_record = db.query(UserResume).filter(UserResume.user_id == current_user.id).first()
    if not resume_record:
        resume_record = UserResume(user_id=current_user.id)
        db.add(resume_record)
    resume_record.raw_text = text[:20000] if keep_raw_file else None
    resume_record.file_name = filename[:255]
    resume_record.structured_data = parsed_data
    resume_record.ats_score_estimate = ats_result.ats_score_estimate
    resume_record.ats_feedback = {**ats_result.model_dump(), "insights": insights}
    resume_record.score_components = ats_result.score_components
    resume_record.extraction_status = extraction_status
    resume_record.extraction_notes = notes[:2000]
    resume_record.keep_raw_file = keep_raw_file
    resume_record.updated_at = datetime.utcnow()
    db.commit()

    return {
        "success": True,
        "message": "Resume parsed and analyzed successfully.",
        "file_name": filename,
        "extraction_status": extraction_status,
        "extraction_notes": notes,
        "extracted_text_preview": text[:1500],
        "extracted_characters": len(text),
        "ats_score_estimate": ats_result.ats_score_estimate,
        "disclaimer": ATS_DISCLAIMER,
        "structured_data": parsed_data,
        "ats_feedback": ats_result.model_dump(),
        "insights": insights,
    }


@router.get("/profile")
def get_resume_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_record = db.query(UserResume).filter(UserResume.user_id == current_user.id).first()
    if not resume_record:
        return {
            "has_resume": False,
            "structured_data": {"summary": None, "education": [], "skills": [], "projects": [], "experience": [], "achievements": []},
            "ats_score_estimate": 0,
            "ats_feedback": {
                "disclaimer": ATS_DISCLAIMER,
                "suggestions": ["Upload your PDF or DOCX resume, or enter your details, to generate an ATS compatibility estimate."]
            }
        }

    return {
        "has_resume": True,
        "id": resume_record.id,
        "structured_data": resume_record.structured_data,
        "ats_score_estimate": resume_record.ats_score_estimate,
        "ats_feedback": resume_record.ats_feedback,
        "keep_raw_file": resume_record.keep_raw_file,
        "file_name": resume_record.file_name,
        "extraction_status": resume_record.extraction_status,
        "insights": (resume_record.ats_feedback or {}).get("insights"),
        "updated_at": resume_record.updated_at.isoformat()
    }


@router.put("/profile")
def update_resume_profile(
    req: UpdateResumeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_record = db.query(UserResume).filter(UserResume.user_id == current_user.id).first()

    # Re-evaluate ATS heuristics based on structured text
    structured_dict = req.structured_data.model_dump()
    synthetic_text = (
        f"{structured_dict.get('summary', '')} "
        f"{' '.join(structured_dict.get('skills', []))} "
        f"{' '.join(str(p) for p in structured_dict.get('projects', []))} "
        f"{' '.join(str(e) for e in structured_dict.get('education', []))}"
    )
    ats_result = analyze_ats_heuristics(synthetic_text)

    if not resume_record:
        resume_record = UserResume(
            user_id=current_user.id,
            structured_data=structured_dict,
            ats_score_estimate=ats_result.ats_score_estimate,
            ats_feedback=ats_result.model_dump(),
            keep_raw_file=req.keep_raw_file or False,
            updated_at=datetime.utcnow()
        )
        db.add(resume_record)
    else:
        resume_record.structured_data = structured_dict
        resume_record.ats_score_estimate = ats_result.ats_score_estimate
        resume_record.ats_feedback = ats_result.model_dump()
        if req.keep_raw_file is not None:
            resume_record.keep_raw_file = req.keep_raw_file
        resume_record.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(resume_record)

    return {
        "success": True,
        "message": "Resume profile updated successfully.",
        "ats_score_estimate": ats_result.ats_score_estimate,
        "structured_data": resume_record.structured_data,
        "ats_feedback": ats_result.model_dump()
    }


@router.post("/compare-job", response_model=ATSAnalysisResponse)
def compare_against_job_description(
    req: CompareJobDescriptionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_record = db.query(UserResume).filter(UserResume.user_id == current_user.id).first()
    if not resume_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Please upload or save your resume before comparing against a job description."
        )

    structured_dict = resume_record.structured_data or {}
    combined_text = (
        f"{resume_record.raw_text or ''} "
        f"{structured_dict.get('summary', '')} "
        f"{' '.join(structured_dict.get('skills', []))}"
    )

    return analyze_ats_heuristics(combined_text, job_desc=req.job_description)


@router.get("/export-html")
def export_resume_html(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Renders structured resume in a clean printable HTML format.
    Students can print/save directly as PDF via browser print dialog.
    """
    resume_record = db.query(UserResume).filter(UserResume.user_id == current_user.id).first()
    if not resume_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="No resume saved yet. Upload or enter your resume before exporting.")
    data = resume_record.structured_data or {}
    esc = lambda v: html.escape(str(v if v is not None else ""))

    skills_html = "".join(f"<span style='background:#f1f5f9;padding:4px 8px;margin:3px;border-radius:4px;display:inline-block;font-size:13px;'>{esc(s)}</span>" for s in data.get("skills", []))
    edu_html = "".join(f"<div style='margin-bottom:8px;'><strong>{esc(e.get('degree', ''))}</strong> — {esc(e.get('details', e.get('year', '')))}</div>" for e in data.get("education", []))
    proj_html = "".join(f"<div style='margin-bottom:12px;'><strong>{esc(p.get('title', ''))}</strong><p style='margin:4px 0 0 0;'>{esc(p.get('description', ''))}</p></div>" for p in data.get("projects", []))

    page = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{esc(current_user.username)} — Resume</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #1e293b; line-height: 1.5; padding: 40px; max-width: 800px; margin: 0 auto; }}
        h1 {{ margin: 0 0 4px 0; font-size: 26px; color: #0f172a; }}
        .contact {{ color: #64748b; font-size: 14px; margin-bottom: 24px; }}
        h2 {{ border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; font-size: 16px; text-transform: uppercase; letter-spacing: 0.5px; color: #4338ca; margin-top: 24px; }}
        @media print {{ body {{ padding: 0; }} }}
    </style>
</head>
<body>
    <h1>{esc(current_user.username)}</h1>
    <div class="contact">{esc(current_user.email)} | {esc(current_user.branch)} | Year {esc(current_user.year)} | {esc(current_user.degree)}</div>

    <h2>Professional Summary</h2>
    <p>{esc(data.get('summary', ''))}</p>

    <h2>Technical Skills</h2>
    <div>{skills_html}</div>

    <h2>Education</h2>
    <div>{edu_html}</div>

    <h2>Projects</h2>
    <div>{proj_html or '<p>No projects listed yet.</p>'}</div>
</body>
</html>"""

    return Response(content=page, media_type="text/html")


@router.delete("/profile")
def delete_resume_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_record = db.query(UserResume).filter(UserResume.user_id == current_user.id).first()
    if resume_record:
        db.delete(resume_record)
        db.commit()

    return {"success": True, "message": "All saved resume data has been deleted."}
