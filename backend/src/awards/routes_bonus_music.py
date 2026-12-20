from typing import Annotated

from fastapi import APIRouter, Form, Request, Response, UploadFile

from .audio import encode_audio
from .bonus_music import find_track, list_tracks, remove_track, save_track, track_view
from .database import Database
from .errors import Problem
from .identities import Admin
from .music_schemas import BonusTrackView
from .season import get_season
from .storage import storage
from .uploads import upload_bytes

router = APIRouter(prefix="/api")
Title = Annotated[str, Form(min_length=1, max_length=100)]


@router.get("/admin/music")
def read_track(_: Admin, db: Database) -> BonusTrackView | None:
    track = find_track(db, get_season(db).id, None)
    return track_view(track) if track else None


def store_upload(
    db: Database, title: str, file: UploadFile, *, replace: bool = False
) -> BonusTrackView:
    title = title.strip()
    if not title:
        raise Problem(422, "title_required")
    key = storage.save(encode_audio(upload_bytes(file)), "mp3")
    return save_track(db, key, title, replace=replace)


@router.put("/admin/music")
def upload_track(_: Admin, db: Database, title: Title, file: UploadFile) -> BonusTrackView:
    return store_upload(db, title, file, replace=True)


@router.delete("/admin/music", status_code=204)
def delete_track(_: Admin, db: Database):
    remove_track(db)
    return Response(status_code=204)


@router.get("/admin/music/tracks")
def read_tracks(_: Admin, db: Database) -> list[BonusTrackView]:
    return list_tracks(db)


@router.post("/admin/music/tracks", status_code=201)
def add_track(_: Admin, db: Database, title: Title, file: UploadFile) -> BonusTrackView:
    return store_upload(db, title, file)


@router.delete("/admin/music/tracks/{version}", status_code=204)
def delete_playlist_track(_: Admin, db: Database, version: str):
    remove_track(db, version)
    return Response(status_code=204)


@router.get("/music/bonus/playlist")
def read_playlist(db: Database, response: Response) -> list[BonusTrackView]:
    response.headers["Cache-Control"] = "private, no-store"
    return list_tracks(db)


@router.get("/music/bonus")
def play_track(request: Request, db: Database, v: str | None = None):
    track = find_track(db, get_season(db).id, v)
    if track is None:
        raise Problem(404, "not_found")
    return storage.serve(track.key, request.headers.get("range"))
