from fastapi import APIRouter

from .database import Database, now
from .errors import Problem
from .identities import Admin
from .season import lock_season, phase, season_view

router = APIRouter(prefix="/api/admin")


@router.post("/season/close")
def close(_: Admin, db: Database):
    event = lock_season(db)
    timestamp = now(db)
    if phase(event, timestamp) in {"closed", "published"}:
        return season_view(db, event)
    if phase(event, timestamp) != "voting":
        raise Problem(409, "voting_closed")
    event.closed_at = timestamp
    db.commit()
    return season_view(db, event)
