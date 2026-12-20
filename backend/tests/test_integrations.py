from urllib.parse import parse_qs, urlparse

from access_helpers import allow
from test_round import create_nominee
from video_fixture import make_test_clip

from awards.settings import PROJECT
from awards.worker import process


def test_telegram_invite_binds_after_confirmation(organizer, participant, visitor, monkeypatch):
    from login_helpers import configure, login

    configure(monkeypatch)
    invitation = organizer.post("/api/admin/invitations", json={"label": "Для друга"})
    assert invitation.status_code == 201
    token = parse_qs(urlparse(invitation.json()["url"]).query)["invite"][0]
    response = login(visitor, "first", username=allow("first"), invite=token)
    assert response.status_code == 200
    assert visitor.get("/api/session").json()["user"]["can_vote"]
    assert visitor.post("/api/auth/telegram/complete", json={}).status_code == 400
    denied = login(participant, "second", username=allow("second"), invite=token)
    assert denied.status_code == 403 and denied.json()["detail"] == "invite_invalid"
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
