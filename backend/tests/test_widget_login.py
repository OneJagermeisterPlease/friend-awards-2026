from time import time

import pytest
from pydantic import SecretStr
from widget_helpers import TOKEN, register, signed_identity

from awards.settings import settings


@pytest.fixture(autouse=True)
def configure_widget(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(TOKEN))
    monkeypatch.setattr(settings, "telegram_bot_username", "test_awards_bot")


def test_widget_requires_start_then_issues_secure_session(visitor, monkeypatch):
    payload = {"identity": signed_identity()}
    denied = visitor.post("/api/auth/telegram/widget", json=payload)
    assert denied.status_code == 403
    assert denied.json()["detail"] == "telegram_start_required"
    assert "set-cookie" not in denied.headers
    register()
    monkeypatch.setattr(settings, "site_url", "https://awards.songoku.ru")
    response = visitor.post("/api/auth/telegram/widget", json=payload,
                           headers={"Origin": settings.site_url})
    assert response.status_code == 200
    assert response.json()["user"] == {"name": "Максим", "admin": False, "can_vote": True}
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie


def test_widget_replay_and_foreign_origin(visitor):
    register()
    payload = {"identity": signed_identity()}
    assert visitor.post("/api/auth/telegram/widget", json=payload,
                        headers={"Origin": "https://foreign.test"}).status_code == 403
    assert visitor.post("/api/auth/telegram/widget", json=payload).status_code == 200
    assert visitor.get("/api/session").json()["user"]["can_vote"]
    replay = visitor.post("/api/auth/telegram/widget", json=payload)
    assert replay.status_code == 400 and replay.json()["detail"] == "login_expired"


@pytest.mark.parametrize("age", [301, -31])
def test_widget_rejects_expired_and_future_identity(visitor, age):
    register()
    payload = {"identity": signed_identity(auth_date=int(time())-age)}
    assert visitor.post("/api/auth/telegram/widget", json=payload).status_code == 400


def test_widget_rejects_tampering_and_extra_fields(visitor):
    register()
    identity = signed_identity()
    identity["id"] += 1
    assert visitor.post("/api/auth/telegram/widget", json={"identity": identity}).status_code == 401
    identity = signed_identity() | {"admin": True}
    assert visitor.post("/api/auth/telegram/widget", json={"identity": identity}).status_code == 422


def test_widget_disabled_without_secret(visitor, monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(""))
    assert visitor.post("/api/auth/telegram/widget",
                        json={"identity": signed_identity()}).status_code == 503


def test_legacy_login_cannot_bypass_bot_membership(visitor, monkeypatch):
    from urllib.parse import parse_qs, urlsplit

    from awards import routes_login

    monkeypatch.setattr(settings, "telegram_bot_username", "")

    monkeypatch.setattr(settings, "telegram_client_id", "123")
    monkeypatch.setattr(settings, "telegram_client_secret", SecretStr("fake"))
    monkeypatch.setattr(routes_login, "exchange_identity", lambda *_: ("outsider", "Чужой", "stranger_not_in_list"))
    begin = visitor.get("/api/auth/telegram")
    state = parse_qs(urlsplit(begin.headers["location"]).query)["state"][0]
    response = visitor.get("/api/auth/telegram/callback", params={"code": "fake", "state": state})
    assert response.headers["location"] == "/login?error=access_denied"


def test_old_login_link_opens_widget(visitor):
    result = visitor.get("/api/auth/telegram", params={"next": "/nominations/42"})
    assert result.status_code == 303
    assert result.headers["location"] == "/login?next=%2Fnominations%2F42&invite="
