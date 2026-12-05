import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.hackathon_status import classify, parse_event_dates  # noqa: E402

TODAY = date(2026, 10, 25)
LINK = "https://example.org/event"


def c(event_date, deadline, verified="2026-10-20", demo=False, link=LINK):
    return classify(event_date, deadline, verified, demo, link, today=TODAY)


def test_expired_event_is_never_active():
    r = c("2026-10-01 to 2026-10-02", "2026-09-20")
    assert r["status"] == "ended" and not r["is_active"] and not r["registration_open"]


def test_event_over_yesterday_is_ended_but_event_ending_today_is_active():
    assert c("2026-10-24", "")["status"] == "ended"
    assert c("2026-10-23 to 2026-10-25", "")["is_active"]


def test_open_registration_requires_deadline_and_verification():
    r = c("2026-11-15 to 2026-11-17", "2026-10-31")
    assert r["status"] == "registration_open" and r["registration_open"] and r["days_until_deadline"] == 6


def test_deadline_today_is_still_open_deadline_yesterday_is_closed():
    assert c("2026-11-15", "2026-10-25")["status"] == "registration_open"
    r = c("2026-11-15", "2026-10-24")
    assert r["status"] == "registration_closed" and not r["is_active"]


def test_only_event_date_known_does_not_assume_registration_open():
    r = c("2026-11-15", "TBA")
    assert r["status"] == "registration_unknown" and not r["registration_open"] and r["is_active"]


def test_unverified_flags():
    assert not c("2026-11-15", "2026-10-31", demo=True)["is_verified"]
    assert not c("2026-11-15", "2026-10-31", link="")["is_verified"]
    assert not c("2026-11-15", "2026-10-31", verified="2026-09-01")["is_verified"]  # stale
    assert not c("2026-11-15", "2026-10-31", verified="2026-12-01")["is_verified"]  # future-dated claim
    r = c("2026-11-15", "2026-10-31", demo=True)
    assert r["status"] == "registration_open" and not r["registration_open"]  # open dates, but unverified => not claimed open


def test_garbage_dates_are_handled():
    assert c("soon", "")["status"] == "dates_unknown"
    assert c("2026-13-45", "")["status"] == "dates_unknown"
    assert parse_event_dates("2026-11-15 to 2026-11-17")[1] == date(2026, 11, 17)
