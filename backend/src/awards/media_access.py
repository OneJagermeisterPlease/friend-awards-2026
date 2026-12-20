from sqlalchemy import and_, or_, select

from .bonus import progress
from .errors import Problem
from .identities import is_admin
from .models_bonus import BonusVideo
from .models_event import BonusTrack, Nomination, Nominee
from .season import SEASON_ID
from .storage import MEDIA_KEY


def authorize_media(db, key, user):
    if not MEDIA_KEY.fullmatch(key):
        raise Problem(404, "not_found")
    bonus = db.scalar(select(BonusVideo).where(
        BonusVideo.season_id == SEASON_ID, BonusVideo.key == key,
    ))
    if bonus is not None:
        if user is None:
            raise Problem(401, "sign_in_required")
        if not progress(db, user)["eligible"]:
            raise Problem(403, "bonus_locked")
        return
    nominee_id = db.scalar(select(Nominee.id).join(Nomination).where(
        Nomination.season_id == SEASON_ID,
        or_(Nominee.media_key == key, Nominee.poster_key == key),
    ).limit(1))
    if nominee_id is not None and user is None:
        raise Problem(401, "sign_in_required")
    generated = Nomination.generated_icon_key == key
    if not is_admin(user):
        generated = and_(Nomination.icon_key.is_(None), generated)
    icon_id = db.scalar(select(Nomination.id).where(
        Nomination.season_id == SEASON_ID,
        or_(Nomination.icon_key == key, generated),
    ).limit(1))
    music_id = db.scalar(select(BonusTrack.id).where(
        BonusTrack.season_id == SEASON_ID, BonusTrack.key == key,
    ).limit(1))
    if icon_id is None and nominee_id is None and music_id is None:
        raise Problem(404, "not_found")
