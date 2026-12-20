from sqlalchemy import func, select

from .identities import can_vote
from .models_bonus import BonusVideo
from .models_event import Nomination, Vote
from .season import SEASON_ID


def progress(db, user):
    total = db.scalar(select(func.count()).select_from(Nomination).where(
        Nomination.season_id == SEASON_ID,
    ))
    complete = 0
    if can_vote(user):
        full = select(Vote.nomination_id).join(Nomination, Nomination.id == Vote.nomination_id).where(
            Vote.user_id == user.id, Nomination.season_id == SEASON_ID,
        ).group_by(Vote.nomination_id).having(func.count() == 3).subquery()
        complete = db.scalar(select(func.count()).select_from(full))
    return {"eligible": bool(total and complete == total), "completed": complete, "total": total}


def bonus_view(db, user):
    result = progress(db, user)
    video = db.get(BonusVideo, SEASON_ID) if result["eligible"] else None
    return result | {"video_url": f"/api/bonus/video?v={video.key}" if video else None}
