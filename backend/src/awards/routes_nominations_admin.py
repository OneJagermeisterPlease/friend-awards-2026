from fastapi import APIRouter, Response, UploadFile
from sqlalchemy import delete

from .catalog import get_nomination, nomination_view
from .database import Database
from .errors import Problem
from .icon_jobs import enqueue
from .identities import Admin
from .images import webp
from .models_event import Nomination, Nominee
from .models_jobs import IconJob
from .openrouter_quotes import generate_description
from .schemas import NominationDetails, NominationQuote, NominationQuoteRequest
from .season import editable, get_season
from .storage import storage
from .uploads import upload_bytes

router = APIRouter(prefix="/api/admin/nominations")


@router.post("/quote")
def suggest_quote(payload: NominationQuoteRequest, _: Admin, db: Database) -> NominationQuote:
    if get_season(db).scheduled:
        raise Problem(409, "event_locked")
    db.rollback()
    return NominationQuote(description=generate_description(payload.title))


@router.post("", status_code=201)
def add_nomination(payload: NominationDetails, _: Admin, db: Database):
    season = editable(db)
    nomination = Nomination(season_id=season.id, **payload.model_dump())
    db.add(nomination)
    db.flush()
    enqueue(db, nomination)
    db.commit()
    return nomination_view(nomination, [], [], admin=True)


@router.put("/{nomination_id}", status_code=204)
def edit_nomination(nomination_id: int, payload: NominationDetails, _: Admin, db: Database):
    editable(db)
    nomination = get_nomination(db, nomination_id)
    for field, value in payload.model_dump().items():
        setattr(nomination, field, value)
    db.commit()
    return Response(status_code=204)


@router.delete("/{nomination_id}", status_code=204)
def delete_nomination(nomination_id: int, _: Admin, db: Database):
    editable(db)
    nomination = get_nomination(db, nomination_id)
    db.execute(delete(IconJob).where(IconJob.nomination_id == nomination_id))
    db.execute(delete(Nominee).where(Nominee.nomination_id == nomination_id))
    db.delete(nomination)
    db.commit()
    return Response(status_code=204)


@router.post("/{nomination_id}/icon/generate", status_code=204)
def regenerate(nomination_id: int, _: Admin, db: Database):
    editable(db)
    nomination = get_nomination(db, nomination_id)
    if nomination.icon_status in {"queued", "running"}:
        raise Problem(409, "icon_in_progress")
    enqueue(db, nomination)
    db.commit()
    return Response(status_code=204)


@router.post("/{nomination_id}/icon/approve", status_code=204)
def approve(nomination_id: int, _: Admin, db: Database):
    editable(db)
    nomination = get_nomination(db, nomination_id)
    if nomination.generated_icon_key is None:
        raise Problem(409, "icon_not_ready")
    nomination.icon_key = nomination.generated_icon_key
    nomination.generated_icon_key = None
    db.commit()
    return Response(status_code=204)


@router.put("/{nomination_id}/icon", status_code=204)
def upload_icon(nomination_id: int, file: UploadFile, _: Admin, db: Database):
    content = webp(upload_bytes(file), 640)
    editable(db)
    nomination = get_nomination(db, nomination_id)
    nomination.icon_key = storage.save(content, "webp")
    db.commit()
    return Response(status_code=204)
