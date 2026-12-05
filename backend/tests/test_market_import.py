"""Market import must be authenticated, bounded, and must never double-count duplicates."""
import json
import uuid

import pytest

from app.models import JobPosting


@pytest.fixture
def authed(client, create_test_user):
    uid = uuid.uuid4().hex[:10]
    _, token = create_test_user(f"mi_{uid}", f"mi_{uid}@college.edu")
    client.cookies.set("sf_session", token)
    return client


def post(client, name, payload: bytes):
    return client.post("/api/v1/market/import", files={"file": (name, payload, "application/octet-stream")})


def jobs(tag, n=3):
    return [{"id": f"{tag}-{i}", "title": f"Backend Dev {tag}", "company": f"Co{i}", "location": "Remote",
             "description": "Python and SQL with Docker"} for i in range(n)]


def test_import_requires_login(client):
    client.cookies.clear()
    assert post(client, "j.json", b"[]").status_code == 401


def test_reimporting_same_file_does_not_double_count(authed, db_session):
    tag = uuid.uuid4().hex[:6]
    data = json.dumps(jobs(tag)).encode()
    first = post(authed, "j.json", data).json()
    second = post(authed, "j.json", data).json()
    assert first["imported_count"] == 3 and first["skipped_duplicates"] == 0
    assert second["imported_count"] == 0 and second["skipped_duplicates"] == 3
    assert db_session.query(JobPosting).filter(JobPosting.source_job_id.like(f"{tag}-%")).count() == 3


def test_duplicates_inside_one_file_are_skipped(authed):
    tag = uuid.uuid4().hex[:6]
    rows = jobs(tag, 1) * 3
    res = post(authed, "j.json", json.dumps(rows).encode()).json()
    assert res["imported_count"] == 1 and res["skipped_duplicates"] == 2


def test_imported_rows_are_labelled_and_extract_skills(authed, db_session):
    tag = uuid.uuid4().hex[:6]
    post(authed, "j.json", json.dumps(jobs(tag, 1)).encode())
    row = db_session.query(JobPosting).filter(JobPosting.source_job_id == f"{tag}-0").one()
    assert row.data_origin == "imported" and row.is_demo is False
    assert any(s.lower() == "python" for s in row.skills_extracted)


@pytest.mark.parametrize("name,payload", [
    ("x.txt", b"hello"),
    ("bad.json", b"{not json"),
    ("scalar.json", b"[1, 2, 3]"),
])
def test_invalid_files_rejected_without_leaking_internals(authed, name, payload):
    res = post(authed, name, payload)
    assert res.status_code == 400
    assert "Traceback" not in res.text and "Expecting" not in res.text


def test_oversized_file_rejected(authed):
    assert post(authed, "big.json", b"[" + b" " * (2 * 1024 * 1024 + 5) + b"]").status_code == 400
