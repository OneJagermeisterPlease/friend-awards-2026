from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO

from PIL import Image
from pydantic import SecretStr
from sqlalchemy import func, select

from awards import season
from awards.database import SessionFactory, now
from awards.models_event import Season, Vote
from awards.settings import settings


def create_nomination(client, title: str):
    result = client.post("/api/admin/nominations", json={"title": title})
    assert result.status_code == 201, result.text
    return result.json()["id"]


def create_nominee(client, nomination: int, title: str):
    file = BytesIO()
    Image.new("RGB", (48, 48), "skyblue").save(file, format="PNG")
    result = client.post(
        f"/api/admin/nominations/{nomination}/nominees",
        data={"title": title},
        files={"file": ("sample.png", file.getvalue(), "image/png")},
    )
    assert result.status_code == 201, result.text
    return result.json()


def test_voting_from_draft_to_final_results(organizer, participant, visitor, monkeypatch):
    assert visitor.get("/api/nominations").status_code == 200
    assert organizer.post("/api/admin/season/schedule").status_code == 409
    nomination = create_nomination(organizer, "Поездка года")
    assets = [create_nominee(organizer, nomination, title) for title in ("К морю", "В лес")]
    other_nomination = create_nomination(organizer, "Мем года")
    other = create_nominee(organizer, other_nomination, "Ёж")
    create_nominee(organizer, other_nomination, "Кот")
    assert visitor.get(assets[0]["media_url"]).status_code == 401
    assert organizer.post("/api/admin/season/schedule").json()["state"] == "voting"
    public = visitor.get("/api/nominations").json()
    assert public[0]["nominees"] == []
    assert participant.get("/api/nominations").json()[0]["nominees"] == assets
    assert visitor.get(assets[0]["media_url"]).status_code == 401
    assert participant.get(assets[0]["media_url"]).headers["content-type"] == "image/webp"
    assert organizer.delete(f"/api/admin/nominations/{nomination}").status_code == 409
    vote_url = f"/api/nominations/{nomination}/vote"
    choice = {"choices": [{"place": 1, "nominee_id": assets[0]["id"]}]}
    assert visitor.put(vote_url, json=choice).status_code == 401
    assert organizer.put(vote_url, json=choice).json() == {"detail": "telegram_required"}
    assert participant.put(vote_url, json={"choices": [{"place": 1, "nominee_id": other["id"]}]}).status_code == 422
    with ThreadPoolExecutor(max_workers=2) as pool:
        votes = pool.map(
            lambda asset: participant.put(vote_url, json={"choices": [{"place": 1, "nominee_id": asset["id"]}]}), assets
        )
        assert [response.status_code for response in votes] == [200, 200]
    assert participant.put(vote_url, json={"choices": [{"place": 1, "nominee_id": assets[1]["id"]}]}).status_code == 200
    assert participant.get("/api/nominations").json()[0]["vote"] == assets[1]["id"]
    assert visitor.get("/api/nominations").json()[0]["vote"] is None
    assert participant.get("/api/results").status_code == 409
    current = organizer.get("/api/admin/results").json()[0]
    assert [(row["id"], row["votes"]) for row in current["totals"]] == [
        (assets[1]["id"], 1),
        (assets[0]["id"], 0),
    ]
    with SessionFactory.begin() as db:
        assert db.scalar(select(func.count()).select_from(Vote)) == 1
        closed_at = now(db) - timedelta(seconds=1)
        db.get(Season, 1).closes_at = closed_at
    monkeypatch.setattr(season, "RESULTS_AVAILABLE_FROM", closed_at)
    assert participant.put(vote_url, json={"choices": [{"place": 1, "nominee_id": assets[0]["id"]}]}).status_code == 409
    assert organizer.post("/api/admin/season/publish").json()["state"] == "published"
    finalized = organizer.get("/api/results").json()
    assert finalized[0]["winners"][0]["id"] == assets[1]["id"]
    assert finalized[1]["winners"] == []


def test_same_origin_and_signout(organizer):
    bad = organizer.post(
        "/api/admin/nominations",
        json={"title": "Чужая"},
        headers={"Origin": "https://example.org"},
    )
    assert bad.status_code == 403
    assert organizer.post("/api/auth/logout").status_code == 204
    assert organizer.get("/api/admin/overview").status_code == 401


def test_admin_requires_current_token(organizer, visitor, telegram_login, monkeypatch):
    assert visitor.get("/api/admin/overview").status_code == 401
    rejected = visitor.post("/api/auth/admin", json={"token": "wrong"})
    assert rejected.json() == {"detail": "admin_token_invalid"}
    assert rejected.status_code == 401 and "set-cookie" not in rejected.headers
    assert visitor.post("/api/auth/demo", json={"role": "admin"}).status_code == 404
    assert telegram_login(visitor, "former-admin", "/admin") == "/nominations"
    assert visitor.get("/api/admin/overview").status_code == 403
    assert not organizer.get("/api/session").json()["user"]["can_vote"]
    monkeypatch.setattr(settings, "admin_token", SecretStr("rotated"))
    assert organizer.get("/api/session").json() == {"user": None}
    assert organizer.get("/api/admin/overview").status_code == 401
