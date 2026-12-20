from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from .errors import Problem
from .models_event import Nomination, Nominee, Vote
from .season import SEASON_ID


def get_nomination(db: Session, nomination_id: int) -> Nomination:
    nomination = db.get(Nomination, nomination_id)
    if nomination is None or nomination.season_id != SEASON_ID:
        raise Problem(404, "nomination_missing")
    return nomination


def get_nominee(db: Session, nominee_id: int) -> Nominee:
    nominee = db.get(Nominee, nominee_id)
    if nominee is None:
        raise Problem(404, "nominee_missing")
    get_nomination(db, nominee.nomination_id)
    return nominee


def media_url(key: str | None) -> str | None:
    return f"/api/media/{key}" if key else None


def nominee_view(nominee: Nominee) -> dict:
    return {
        "id": nominee.id,
        "title": nominee.title,
        "description": nominee.description,
        "position": nominee.position,
        "kind": nominee.kind,
        "media_url": media_url(nominee.media_key),
        "poster_url": media_url(nominee.poster_key),
    }


def nomination_view(
    nomination: Nomination, nominees: list[dict], ballot: list[dict], admin: bool
) -> dict:
    result = {
        "id": nomination.id,
        "title": nomination.title,
        "description": nomination.description,
        "position": nomination.position,
        "icon_url": media_url(nomination.icon_key or nomination.generated_icon_key),
        "frame": {"style": nomination.frame_style, "follows_cursor": nomination.frame_motion},
        "nominees": nominees,
        "vote": next((c["nominee_id"] for c in ballot if c["place"] == 1), None),
        "ballot": ballot,
    }
    if admin:
        result.update(
            icon_status=nomination.icon_status,
            icon_subject=nomination.icon_subject,
            generated_icon_url=media_url(nomination.generated_icon_key),
        )
    return result


def catalog(
    db: Session, user_id: int | None, admin: bool = False, include_nominees: bool = True
) -> list[dict]:
    nominations = db.scalars(
        select(Nomination)
        .where(Nomination.season_id == SEASON_ID)
        .order_by(Nomination.position, Nomination.id)
    ).all()
    nominees: dict[int, list[dict]] = defaultdict(list)
    for nominee in db.scalars(
        select(Nominee)
        .join(Nomination)
        .where(Nomination.season_id == SEASON_ID)
        .order_by(Nominee.position, Nominee.id)
    ) if include_nominees else ():
        nominees[nominee.nomination_id].append(nominee_view(nominee))
    votes: dict[int, list[dict]] = defaultdict(list)
    if user_id is not None:
        for vote in db.scalars(select(Vote).where(Vote.user_id == user_id).order_by(Vote.place)):
            votes[vote.nomination_id].append({"place": vote.place, "nominee_id": vote.nominee_id})
    return [
        nomination_view(nomination, nominees[nomination.id], votes[nomination.id], admin)
        for nomination in nominations
    ]
