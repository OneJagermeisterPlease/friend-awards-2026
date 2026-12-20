from fastapi import APIRouter, Request, Response, UploadFile

from .bonus import bonus_view, progress
from .bonus_upload import prepare_bonus
from .database import Database
from .errors import Problem
from .identities import Admin, Authenticated
from .models_bonus import BonusVideo
from .season import SEASON_ID, lock_season
from .settings import settings
from .storage import storage

router = APIRouter(prefix="/api")


@router.get("/bonus")
def status(user: Authenticated, db: Database, response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    return bonus_view(db, user)


@router.get("/bonus/video")
def play(user: Authenticated, db: Database, request: Request, v: str | None = None):
    if not progress(db, user)["eligible"]:
        raise Problem(403, "bonus_locked")
    video = db.get(BonusVideo, SEASON_ID)
    if video is None or (v is not None and v != video.key):
        raise Problem(404, "not_found")
    return storage.serve(video.key, request.headers.get("range"))


@router.get("/admin/bonus")
def admin_status(_: Admin, db: Database):
    video = db.get(BonusVideo, SEASON_ID)
    return {"uploaded": video is not None, "size": video.size if video else 0,
            "limit": settings.upload_limit}


@router.put("/admin/bonus")
def upload(_: Admin, db: Database, file: UploadFile):
    content, extension = prepare_bonus(file)
    lock_season(db)
    video = db.get(BonusVideo, SEASON_ID)
    old = video.key if video else None
    key = storage.save(content, extension)
    try:
        if video:
            video.key, video.size = key, len(content)
        else:
            db.add(BonusVideo(season_id=SEASON_ID, key=key, size=len(content)))
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(key)
        raise
    if old:
        storage.delete(old)
    return {"uploaded": True, "size": len(content), "limit": settings.upload_limit}


@router.delete("/admin/bonus", status_code=204)
def remove(_: Admin, db: Database):
    lock_season(db)
    video = db.get(BonusVideo, SEASON_ID)
    if video:
        key = video.key
        db.delete(video)
        db.commit()
        storage.delete(key)
