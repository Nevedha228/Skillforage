"""NOT EXECUTED in the authoring sandbox (FastAPI/SQLAlchemy/pytest were not installable offline)."""
import io
import json
import uuid
from datetime import datetime, timedelta

import pytest

from app.core.config import settings
from app.models import HackathonEvent

TODAY = datetime.utcnow().date()


def d(days):
    return (TODAY + timedelta(days=days)).isoformat()


@pytest.fixture(autouse=True)
def clean_events(db_session):
    db_session.query(HackathonEvent).delete()
    db_session.commit()
    yield


def add(db, name, date, deadline, demo=False, verified_days_ago=1, link=None):
    db.add(HackathonEvent(
        name=name, organizer="Org", mode="online", location="Virtual", date=date, deadline=deadline,
        eligibility="Students", description="A hackathon for students.", official_link=link or f"https://ex.org/{uuid.uuid4().hex[:6]}",
        source="Organiser site", last_verified=d(-verified_days_ago), is_demo=demo))
    db.commit()


def test_expired_and_closed_events_are_not_listed_as_active(client, db_session):
    add(db_session, "Ended Fest", f"{d(-10)} to {d(-9)}", d(-20))
    add(db_session, "Closed Reg", d(10), d(-1))
    add(db_session, "Open Now", f"{d(20)} to {d(21)}", d(5))
    names = [e["name"] for e in client.get("/api/v1/hackathons").json()]
    assert names == ["Open Now"]


def test_unverified_hidden_by_default_shown_when_requested_and_labelled(client, db_session):
    add(db_session, "Demo Hack", d(15), d(5), demo=True)
    add(db_session, "Stale Hack", d(15), d(5), verified_days_ago=60)
    assert client.get("/api/v1/hackathons").json() == []
    shown = client.get("/api/v1/hackathons?include_unverified=true").json()
    assert {e["name"] for e in shown} == {"Demo Hack", "Stale Hack"}
    assert all(not e["is_verified"] and not e["registration_open"] for e in shown)


def test_popup_never_shows_expired_or_unverified(client, db_session):
    add(db_session, "Old", d(-5), d(-10))
    add(db_session, "Demo", d(15), d(5), demo=True)
    assert client.get("/api/v1/hackathons/popup").json()["show_popup"] is False
    add(db_session, "Good", d(30), d(10))
    pop = client.get("/api/v1/hackathons/popup").json()
    assert pop["show_popup"] and pop["event"]["name"] == "Good"


def _upload(client, payload):
    return client.post("/api/v1/hackathons/import", files={"file": ("e.json", io.BytesIO(json.dumps(payload).encode()), "application/json")})


def test_import_requires_admin(client, create_test_user, monkeypatch):
    unauth = _upload(client, [])
    assert unauth.status_code == 401
    uid = uuid.uuid4().hex[:8]
    user, token = create_test_user(f"ha_{uid}", f"ha_{uid}@college.edu")
    client.cookies.set("sf_session", token)
    monkeypatch.setattr(settings, "ADMIN_EMAILS_RAW", "")
    assert _upload(client, [{}]).status_code == 403
    monkeypatch.setattr(settings, "ADMIN_EMAILS_RAW", user.email)
    good = {"name": "Test Hack", "organizer": "Org", "date": d(30), "deadline": d(10), "description": "A student hackathon.",
            "official_link": "https://ex.org/th", "source": "Organiser page"}
    r = _upload(client, [good, {"name": "x"}]).json()
    assert r["created"] == 1 and r["rejected"] == 1
    # re-import = update, not duplicate; changed deadline is applied
    r2 = _upload(client, [{**good, "deadline": d(12)}]).json()
    assert r2["created"] == 0 and r2["updated"] == 1
    events = client.get("/api/v1/hackathons").json()
    assert len(events) == 1 and events[0]["deadline"] == d(12) and events[0]["is_verified"]
