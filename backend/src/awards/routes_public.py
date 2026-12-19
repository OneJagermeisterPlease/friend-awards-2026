from fastapi import APIRouter
from sqlalchemy import delete, or_, select

from .catalog import catalog, get_nomination, get_nominee
from .database import Database, now
from .errors import Problem
from .identities import OptionalUser, TelegramUser, is_admin
from .models_event import Nomination, Nominee, Vote
from .results import results
from .schemas import VoteChoice
from .season import can_finalize_results, get_season, lock_season, phase, season_view
from .storage import storage

router = APIRouter(prefix="/api")


@router.get("/season")
def season(db: Database):
    return season_view(db, get_season(db))


@router.get("/nominations")
def nominations(user: OptionalUser, db: Database):
    if not get_season(db).scheduled and not is_admin(user):
        raise Problem(409, "event_draft")
    return catalog(db, user.id if user else None)


@router.put("/nominations/{nomination_id}/vote")
def save_vote(nomination_id: int, choice: VoteChoice, user: TelegramUser, db: Database):
    event = lock_season(db)
    timestamp = now(db)
    if phase(event, timestamp) != "voting":
        raise Problem(409, "voting_closed")
    nomination = get_nomination(db, nomination_id)
    for entry in choice.choices:
        if get_nominee(db, entry.nominee_id).nomination_id != nomination.id:
            raise Problem(422, "wrong_nominee")
    db.execute(delete(Vote).where(Vote.user_id == user.id, Vote.nomination_id == nomination_id))
    for entry in choice.choices:
        db.add(Vote(user_id=user.id, nomination_id=nomination_id,
                    place=entry.place, nominee_id=entry.nominee_id, updated_at=timestamp))
    db.commit()
    return {"choices": [c.model_dump() for c in sorted(choice.choices, key=lambda c: c.place)]}


@router.get("/results")
def published_results(db: Database):
    if not can_finalize_results(get_season(db), now(db)):
        raise Problem(409, "results_hidden")
    return results(db, final=True, include_counts=True, top_only=True)


@router.get("/media/{key}")
def media(key: str, user: OptionalUser, db: Database):
    event = get_season(db)
    admin = is_admin(user)
    if not (event.scheduled or admin):
        raise Problem(404, "not_found")
    icon = Nomination.icon_key == key
    if admin:
        icon = or_(icon, Nomination.generated_icon_key == key)
    icon_id = db.scalar(
        select(Nomination.id).where(Nomination.season_id == event.id, icon).limit(1)
    )
    nominee_id = db.scalar(
        select(Nominee.id)
        .join(Nomination)
        .where(
            Nomination.season_id == event.id,
            or_(Nominee.media_key == key, Nominee.poster_key == key),
        )
        .limit(1)
    )
    if icon_id is None and nominee_id is None:
        raise Problem(404, "not_found")
    return storage.serve(key)
