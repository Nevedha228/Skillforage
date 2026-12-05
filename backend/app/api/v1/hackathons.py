from datetime import datetime
from typing import List, Optional
import json
import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy.orm import Session

from app.core.deps import require_admin
from app.database.database import get_db
from app.models import HackathonEvent, User
from app.schemas.hackathon import HackathonEventItem, HackathonPopupResponse
from app.services.hackathon_status import classify, parse_event_dates

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/hackathons", tags=["Hackathons Directory"])

HACKATHON_DISCLAIMER = (
    "Only events whose dates have not passed are listed as active. 'Verified' means the record came from an "
    "administrator-imported source with a link and was checked in the last 14 days. Always confirm deadlines "
    "and eligibility on the organiser's official website."
)
MAX_IMPORT_BYTES = 1_000_000


def _to_item(event: HackathonEvent) -> HackathonEventItem:
    info = classify(event.date, event.deadline, event.last_verified, bool(event.is_demo), event.official_link)
    base = HackathonEventItem.model_validate(event)
    return base.model_copy(update=info)


def _sort_key(item: HackathonEventItem):
    start, _ = parse_event_dates(item.date)
    return (start is None, start)


@router.get("", response_model=List[HackathonEventItem])
def list_hackathons(
    mode: Optional[str] = None,  # online, offline, hybrid
    location: Optional[str] = None,
    search: Optional[str] = None,
    include_unverified: bool = False,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
):
    """Active, verified events by default. Ended events / closed registrations / unverified entries are
    returned only when explicitly requested, and are always labelled."""
    query = db.query(HackathonEvent)
    if mode:
        query = query.filter(HackathonEvent.mode == mode.lower())
    if location:
        query = query.filter(HackathonEvent.location.ilike(f"%{location}%"))
    if search:
        query = query.filter(
            (HackathonEvent.name.ilike(f"%{search}%")) | (HackathonEvent.description.ilike(f"%{search}%"))
        )
    items = [_to_item(e) for e in query.all()]
    if not include_inactive:
        items = [i for i in items if i.is_active]
    if not include_unverified:
        items = [i for i in items if i.is_verified]
    return sorted(items, key=_sort_key)


@router.get("/popup", response_model=HackathonPopupResponse)
def get_landing_hackathon_popup(db: Session = Depends(get_db)):
    """Soonest verified, still-active event, or no popup at all (never an expired or unverified one)."""
    items = [i for i in (_to_item(e) for e in db.query(HackathonEvent).all()) if i.is_active and i.is_verified]
    items.sort(key=_sort_key)
    today = datetime.utcnow().strftime("%Y-%m-%d")
    if not items:
        return HackathonPopupResponse(show_popup=False, event=None, data_last_updated=today, disclaimer=HACKATHON_DISCLAIMER)
    event = items[0]
    return HackathonPopupResponse(show_popup=True, event=event, data_last_updated=event.last_verified or today,
                                  disclaimer=HACKATHON_DISCLAIMER)


class HackathonImportItem(BaseModel):
    name: str = Field(min_length=3, max_length=200)
    organizer: str = Field(min_length=2, max_length=200)
    date: str = Field(min_length=8, max_length=100)
    deadline: str = Field(default="", max_length=100)
    mode: str = "online"
    location: str = Field(default="Global / Virtual", max_length=100)
    eligibility: str = Field(default="College Students", max_length=200)
    description: str = Field(min_length=10, max_length=2000)
    official_link: str = Field(max_length=500)
    source: str = Field(min_length=3, max_length=100)  # where the administrator verified it

    @field_validator("official_link")
    @classmethod
    def _https(cls, v: str) -> str:
        if not v.startswith(("https://", "http://")) or " " in v:
            raise ValueError("official_link must be an http(s) URL")
        return v

    @field_validator("mode")
    @classmethod
    def _mode(cls, v: str) -> str:
        v = v.lower()
        if v not in ("online", "offline", "hybrid"):
            raise ValueError("mode must be online, offline or hybrid")
        return v

    @field_validator("date")
    @classmethod
    def _date(cls, v: str) -> str:
        if parse_event_dates(v) == (None, None):
            raise ValueError("date must contain an ISO date, e.g. 2026-11-15 or '2026-11-15 to 2026-11-17'")
        return v


@router.post("/import")
async def import_hackathons(
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Administrator-only. Validates every record, de-duplicates (same link, or same name+date) and updates
    changed dates/deadlines on existing events. Imported records are stamped with today's date as last-verified,
    which is the administrator's attestation that they were checked against the source."""
    raw = await file.read(MAX_IMPORT_BYTES + 1)
    if len(raw) > MAX_IMPORT_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Import file is too large (1 MB max).")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File must be UTF-8 JSON (an object or a list of objects).")
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File must contain a non-empty list of events.")

    today = datetime.utcnow().strftime("%Y-%m-%d")
    created = updated = 0
    errors = []
    try:
        for idx, item in enumerate(data):
            try:
                rec = HackathonImportItem.model_validate(item)
            except ValidationError as exc:
                errors.append({"index": idx, "errors": [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]})
                continue
            existing = (
                db.query(HackathonEvent).filter(HackathonEvent.official_link == rec.official_link).first()
                or db.query(HackathonEvent).filter(HackathonEvent.name == rec.name, HackathonEvent.date == rec.date).first()
            )
            fields = dict(name=rec.name, organizer=rec.organizer, mode=rec.mode, location=rec.location, date=rec.date,
                          deadline=rec.deadline, eligibility=rec.eligibility, description=rec.description,
                          official_link=rec.official_link, source=rec.source, last_verified=today, is_demo=False)
            if existing:
                for k, v in fields.items():
                    setattr(existing, k, v)
                updated += 1
            else:
                db.add(HackathonEvent(**fields))
                created += 1
        db.commit()
    except Exception:  # noqa: BLE001 - never leak internals to the client
        db.rollback()
        logger.exception("Hackathon import failed")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Import failed due to a server error; nothing was saved.")
    return {"success": not errors or created + updated > 0, "created": created, "updated": updated,
            "rejected": len(errors), "errors": errors[:20]}
