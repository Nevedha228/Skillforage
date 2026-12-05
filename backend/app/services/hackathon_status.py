"""Decide whether a hackathon is genuinely active, from dates and verification evidence only.

Principles
  * An event that has ended is never active.
  * Registration is "open" only when a parseable deadline exists and has not passed. If only the event
    date is known, registration status is "unknown", never assumed open.
  * "Verified" requires a non-demo record, a source URL, and a recent last-verified date. Anything else is
    shown (only on request) as unverified.
  * Dates are compared as calendar dates in UTC; ``today`` is injectable for tests.
"""
import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, Optional, Tuple

VERIFICATION_MAX_AGE_DAYS = 14
_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def _parse_one(text: str) -> Optional[date]:
    m = _ISO.search(text or "")
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def parse_event_dates(text: str) -> Tuple[Optional[date], Optional[date]]:
    """'2026-11-15 to 2026-11-17' -> (start, end); a single date -> (d, d); unparseable -> (None, None)."""
    found = [date(int(a), int(b), int(c)) for a, b, c in _safe_all(text)]
    if not found:
        return None, None
    return found[0], found[-1]


def _safe_all(text: str):
    for a, b, c in _ISO.findall(text or ""):
        try:
            date(int(a), int(b), int(c))
        except ValueError:
            continue
        yield a, b, c


def parse_deadline(text: str) -> Optional[date]:
    return _parse_one(text)


def classify(
    event_date: str,
    deadline: str,
    last_verified: str,
    is_demo: bool,
    official_link: str,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    today = today or datetime.utcnow().date()
    start, end = parse_event_dates(event_date)
    deadline_d = parse_deadline(deadline)
    verified_on = _parse_one(last_verified)

    verified = bool(
        not is_demo
        and (official_link or "").startswith(("http://", "https://"))
        and verified_on is not None
        and today - verified_on <= timedelta(days=VERIFICATION_MAX_AGE_DAYS)
        and verified_on <= today
    )

    if end is None:
        status, label, active = "dates_unknown", "Dates could not be determined", False
    elif end < today:
        status, label, active = "ended", "Ended", False
    elif deadline_d is None:
        status, label, active = "registration_unknown", "Registration status not confirmed", True
    elif deadline_d < today:
        status, label, active = "registration_closed", "Registration closed", False
    else:
        status, label, active = "registration_open", "Registration open", True

    return {
        "status": status,
        "status_label": label,
        "is_active": active,
        "registration_open": status == "registration_open" and verified,
        "is_verified": verified,
        "days_until_deadline": (deadline_d - today).days if deadline_d and deadline_d >= today else None,
        "verification_note": (
            "Verified from a non-demo source within the last "
            f"{VERIFICATION_MAX_AGE_DAYS} days."
            if verified
            else "Not verified: demo/curated entry, missing source link, or verification is out of date. "
            "Confirm dates on the organiser's website."
        ),
    }
