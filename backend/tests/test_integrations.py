from urllib.parse import parse_qs, urlparse

from access_helpers import allow
from pydantic import SecretStr
from sqlalchemy import select
from test_round import create_nominee
from video_fixture import make_test_clip

from awards import routes_login
from awards.crypto import pkce_challenge
from awards.database import SessionFactory, now
from awards.models_auth import LoginAttempt
from awards.models_telegram import TelegramContact
from awards.settings import PROJECT, settings
from awards.worker import process


def test_telegram_invite_binds_after_callback(organizer, participant, visitor, monkeypatch):
    monkeypatch.setattr(settings, "telegram_client_id", "123")
    monkeypatch.setattr(settings, "telegram_client_secret", SecretStr("mock"))
    first, second = allow("first"), allow("second")
    monkeypatch.setattr(routes_login, "exchange_identity", lambda *_: ("first", "Друг", first))
    with SessionFactory.begin() as db:
        for subject in ("first", "second"):
            db.add(TelegramContact(telegram_id=subject, started_at=now(db)))
    invitation = organizer.post("/api/admin/invitations", json={"label": "Для друга"})
    assert invitation.status_code == 201
    token = parse_qs(urlparse(invitation.json()["url"]).query)["invite"][0]
    start = visitor.get("/api/auth/telegram", params={"invite": token, "next": "/nominations/42"})
    assert start.is_redirect
    fields = parse_qs(urlparse(start.headers["location"]).query)
    with SessionFactory() as db:
        verifier = db.scalar(select(LoginAttempt.verifier))
    assert fields["code_challenge"] == [pkce_challenge(verifier)]
    assert fields["code_challenge_method"] == ["S256"]
    callback = visitor.get(
        "/api/auth/telegram/callback", params={"code": "fake", "state": fields["state"][0]}
    )
    assert callback.headers["location"] == "/nominations/42"
    assert visitor.get("/api/session").json()["user"]["can_vote"]
    replay = visitor.get(
        "/api/auth/telegram/callback", params={"code": "fake", "state": fields["state"][0]}
    )
    assert replay.headers["location"] == "/login?error=login_expired"
    monkeypatch.setattr(routes_login, "exchange_identity", lambda *_: ("second", "Другой", second))
    start = participant.get("/api/auth/telegram", params={"invite": token})
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]
    denied = participant.get("/api/auth/telegram/callback", params={"code": "fake", "state": state})
    assert denied.headers["location"] == "/login?error=invite_invalid"
    assert organizer.delete(f"/api/admin/invitations/{invitation.json()['id']}").status_code == 204
    assert visitor.get("/api/session").json()["user"]["can_vote"]


def test_icon_worker_and_video(organizer, participant, visitor, icon_provider):
    assets = PROJECT / "frontend" / "src" / "assets"
    created = organizer.post("/api/admin/nominations", json={"title": "Ёж года"}).json()
    assert created["icon_status"] == "queued"
    assert process()
    overview = organizer.get("/api/admin/overview").json()["nominations"][0]
    url = overview["icon_url"]
    assert overview["generated_icon_url"] is None
    assert organizer.get(url).headers["content-type"] == "image/webp"
    assert (
        organizer.post(f"/api/admin/nominations/{created['id']}/icon/generate").status_code == 204
    )
    assert process()
    overview = organizer.get("/api/admin/overview").json()["nominations"][0]
    assert overview["icon_url"] == url
    assert overview["generated_icon_url"] != url
    assert visitor.get(overview["generated_icon_url"]).status_code == 404
    assert organizer.post(f"/api/admin/nominations/{created['id']}/icon/approve").status_code == 204
    clip = make_test_clip(assets / "winter-aero.webp")
    response = organizer.post(
        f"/api/admin/nominations/{created['id']}/nominees",
        data={"title": "Ролик"},
        files={"file": ("clip.mp4", clip, "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    nominee = response.json()
    assert nominee["kind"] == "video"
    assert organizer.get(nominee["poster_url"]).headers["content-type"] == "image/webp"
    partial = organizer.get(nominee["media_url"], headers={"Range": "bytes=0-63"})
    assert partial.status_code == 206 and len(partial.content) == 64
    create_nominee(organizer, created["id"], "Фото")
    assert organizer.post("/api/admin/season/schedule").status_code == 200
    assert visitor.get(nominee["poster_url"]).status_code == 401
    assert participant.get(nominee["poster_url"]).headers["content-type"] == "image/webp"
    assert visitor.get(nominee["media_url"], headers={"Range": "bytes=0-63"}).status_code == 401
    assert participant.get(nominee["media_url"], headers={"Range": "bytes=0-63"}).status_code == 206
