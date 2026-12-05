"""Regression tests for the Resume Analyzer upload workflow.

Covers the original "Not Found" defect: the frontend posted to /analyze-resume, a route that never
existed. The supported contract is POST /api/v1/resumes/upload with multipart field "file".
"""
import uuid

import pytest

from app.models import UserResume
from tests.resume_fixtures import GOOD_LINES, blank_pdf, make_docx, make_pdf

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
def authed(client, create_test_user):
    uid = uuid.uuid4().hex[:12]  # unique per test, including parametrized cases
    _, token = create_test_user(f"ru_{uid}", f"ru_{uid}@college.edu")
    client.cookies.set("sf_session", token)
    return client


def upload(client, name, data, ctype):
    return client.post("/api/v1/resumes/upload", files={"file": (name, data, ctype)})


def test_legacy_frontend_path_does_not_exist(client):
    """Documents the root cause: this path has never been a backend route."""
    assert client.post("/analyze-resume", files={"file": ("r.pdf", b"x", PDF)}).status_code == 404


def test_upload_requires_authentication(client):
    client.cookies.clear()
    assert upload(client, "r.pdf", make_pdf(GOOD_LINES), PDF).status_code == 401


def test_valid_pdf_returns_real_analysis(authed):
    res = upload(authed, "resume.pdf", make_pdf(GOOD_LINES), PDF)
    assert res.status_code == 200
    body = res.json()
    skills = body["insights"]["detected_skills"]
    # Boundary-safe matching: C++ and CI/CD used to be impossible to match.
    for expected in ("Python", "C++", "CI/CD", "FastAPI", "Docker"):
        assert expected in skills
    assert 0 < body["ats_score_estimate"] <= 98
    assert body["ats_feedback"]["methodology"]["components"]
    assert body["insights"]["role_suggestions"], "role suggestions must come from CareerRole data"
    assert "synthetic_demo" in body["insights"]["market_data_note"] or "No stored" in body["insights"]["market_data_note"]
    assert body["extraction_status"] == "ok"


def test_valid_docx_is_supported(authed):
    res = upload(authed, "resume.docx", make_docx(GOOD_LINES), DOCX)
    assert res.status_code == 200
    assert "Python" in res.json()["insights"]["detected_skills"]


def test_analysis_is_persisted_and_restorable(authed, db_session):
    upload(authed, "resume.pdf", make_pdf(GOOD_LINES), PDF)
    prof = authed.get("/api/v1/resumes/profile").json()
    assert prof["has_resume"] is True
    assert prof["file_name"] == "resume.pdf"
    assert prof["insights"]["detected_skills"]


def test_different_content_gives_different_results(authed):
    a = upload(authed, "a.pdf", make_pdf(GOOD_LINES), PDF).json()
    other = ["Ravi", "ravi@example.com", "Skills", "Excel, Power BI, Statistics, Pandas and Tableau for analytics dashboards",
             "Education", "B.Sc Statistics", "Projects", "Sales dashboard built in Power BI and Excel"]
    b = upload(authed, "b.pdf", make_pdf(other), PDF).json()
    assert a["insights"]["detected_skills"] != b["insights"]["detected_skills"]
    assert "Power BI" in b["insights"]["detected_skills"]


@pytest.mark.parametrize("name,data,ctype,status", [
    ("notes.txt", b"plain text resume", "text/plain", 400),
    ("empty.pdf", b"", PDF, 400),
    ("fake.pdf", b"MZ\x90\x00 an exe renamed to pdf", PDF, 400),
    ("big.pdf", b"%PDF-1.4\n" + b"A" * (5 * 1024 * 1024 + 10), PDF, 400),
])
def test_invalid_uploads_are_rejected_with_400(authed, name, data, ctype, status):
    res = upload(authed, name, data, ctype)
    assert res.status_code == status
    assert isinstance(res.json()["detail"], str) and res.json()["detail"]


@pytest.mark.parametrize("name,data,ctype", [
    ("blank.pdf", blank_pdf(), PDF),
    ("corrupt.pdf", b"%PDF-1.4\n garbage \x00\x01", PDF),
    ("corrupt.docx", b"PK\x03\x04 not a real docx", DOCX),
    ("short.docx", make_docx(["Hi"]), DOCX),
])
def test_unreadable_files_get_422_and_no_invented_data(authed, db_session, name, data, ctype):
    res = upload(authed, name, data, ctype)
    assert res.status_code == 422
    # Nothing must have been stored for the user from a failed extraction.
    assert authed.get("/api/v1/resumes/profile").json()["has_resume"] is False


def test_empty_profile_has_no_fabricated_skills(authed):
    prof = authed.get("/api/v1/resumes/profile").json()
    assert prof["has_resume"] is False
    assert prof["structured_data"]["skills"] == []
    assert prof["ats_score_estimate"] == 0


def test_export_without_resume_is_404_not_fake_resume(authed):
    assert authed.get("/api/v1/resumes/export-html").status_code == 404


def test_export_html_escapes_stored_content(authed):
    payload = {"structured_data": {"summary": "<script>alert(1)</script>", "skills": ["<img src=x onerror=1>"],
                                   "education": [], "projects": [], "experience": [], "achievements": []}}
    assert authed.put("/api/v1/resumes/profile", json=payload).status_code == 200
    html_out = authed.get("/api/v1/resumes/export-html").text
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;" in html_out
    assert "<img src=x" not in html_out


def test_password_protected_pdf_message(authed):
    from pypdf import PdfWriter
    import io
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.encrypt("secret")
    buf = io.BytesIO()
    w.write(buf)
    res = upload(authed, "locked.pdf", buf.getvalue(), PDF)
    assert res.status_code == 422
    assert "password" in res.json()["detail"].lower()
