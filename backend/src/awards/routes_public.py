from fastapi import APIRouter, Request, Response
from sqlalchemy import delete

from .bonus import progress
from .catalog import catalog, get_nomination, get_nominee
from .database import Database, now
from .errors import Problem
from .identities import Authenticated, OptionalUser, TelegramUser
from .media_access import authorize_media
from .models_event import Vote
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
    return catalog(db, user.id if user else None, include_nominees=user is not None)


@router.put("/nominations/{nomination_id}/vote")
def save_vote(nomination_id: int, choice: VoteChoice, user: TelegramUser, db: Database,
              response: Response):
    event = lock_season(db)
    timestamp = now(db)
    if phase(event, timestamp) != "voting":
        raise Problem(409, "voting_closed")
    nomination = get_nomination(db, nomination_id)
    for entry in choice.choices:
        if get_nominee(db, entry.nominee_id).nomination_id != nomination.id:
            raise Problem(422, "wrong_nominee")
    was_complete = progress(db, user)["eligible"]
    db.execute(delete(Vote).where(Vote.user_id == user.id, Vote.nomination_id == nomination_id))
    for entry in choice.choices:
        db.add(Vote(user_id=user.id, nomination_id=nomination_id,
                    place=entry.place, nominee_id=entry.nominee_id, updated_at=timestamp))
    db.flush()
    complete = progress(db, user)["eligible"]
    db.commit()
    response.headers["X-Awards-Bonus-Earned"] = str(complete and not was_complete).lower()
    return {"choices": [c.model_dump() for c in sorted(choice.choices, key=lambda c: c.place)]}


@router.get("/results")
def published_results(_: Authenticated, db: Database):
    if not can_finalize_results(get_season(db), now(db)):
        raise Problem(409, "results_hidden")
    return results(db, final=True, include_counts=True, top_only=True)


@router.get("/media/{key}")
def media(key: str, request: Request, user: OptionalUser, db: Database):
    authorize_media(db, key, user)
    return storage.serve(key, request.headers.get("range"))


@router.get("/media-access/{key}", status_code=204)
def media_access(key: str, user: OptionalUser, db: Database):
    authorize_media(db, key, user)
