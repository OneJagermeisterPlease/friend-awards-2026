import pytest
from test_round import create_nomination, create_nominee

from awards.database import SessionFactory
from awards.models_event import Nominee
from awards.settings import settings


@pytest.mark.parametrize("scheduled", [False, True])
def test_guest_sees_only_nomination_metadata(organizer, participant, visitor, scheduled):
    category = create_nomination(organizer, "Ёж года")
    first = create_nominee(organizer, category, "Секретное имя")
    create_nominee(organizer, category, "Другой претендент")
    if scheduled:
        assert organizer.post("/api/admin/season/schedule").status_code == 200
    public = visitor.get("/api/nominations")
    entry = public.json()[0]
    assert entry["title"] == "Ёж года" and entry["frame"]["style"] == "aqua"
    assert entry["nominees"] == [] and entry["ballot"] == []
    assert "Секретное имя" not in public.text and first["media_url"] not in public.text
    assert len(participant.get("/api/nominations").json()[0]["nominees"]) == 2
    assert visitor.get("/api/results").status_code == 401
    for prefix in ("/api/media/", "/api/media-access/"):
        key = first["media_url"].rsplit("/", 1)[1]
        response = visitor.get(prefix + key, headers={"Range": "bytes=0-31"})
        assert response.status_code == 401 and "x-accel-redirect" not in response.headers
        assert response.headers["cache-control"] == "private, no-store"
        assert participant.get(prefix + key).is_success


def test_video_and_poster_require_session_even_with_accel(organizer, participant, visitor, monkeypatch):
    category = create_nomination(organizer, "Видео")
    item = create_nominee(organizer, category, "Ролик")
    key, poster = "a" * 32 + ".mp4", "b" * 32 + ".webp"
    with SessionFactory.begin() as db:
        nominee = db.get(Nominee, item["id"])
        nominee.kind, nominee.media_key, nominee.poster_key = "video", key, poster
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    for value in (key, poster):
        (settings.storage_dir / value).write_bytes(b"fixture")
    monkeypatch.setattr(settings, "media_accel_redirect", True)
    for value in (key, poster):
        assert visitor.get("/api/media/" + value).status_code == 401
        assert visitor.get("/api/media-access/" + value).status_code == 401
        response = participant.get("/api/media/" + value)
        assert response.status_code == 200 and response.headers["x-accel-redirect"]
