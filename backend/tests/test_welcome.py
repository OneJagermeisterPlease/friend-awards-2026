import pytest
from pydantic import SecretStr
from sqlalchemy import select
from widget_helpers import TOKEN, register, signed_identity

from awards.database import SessionFactory
from awards.models_access import BotMessage
from awards.settings import settings
from awards.welcome import ADMIN_GREETINGS, GREETINGS, choose_greeting


@pytest.mark.parametrize("index", range(6))
def test_all_greetings_choose_exact_member_and_substitute_first_name(monkeypatch, index):
    monkeypatch.setattr("awards.welcome.random.choice", lambda pool: pool[index])
    assert choose_greeting("Максим", "another") == GREETINGS[index].format(name="Максим")
    assert choose_greeting("", "another") == GREETINGS[index].format(name="@another")


def test_admin_pool_is_separate(monkeypatch):
    def pick(pool):
        assert pool is ADMIN_GREETINGS
        return pool[0]
    monkeypatch.setattr("awards.welcome.random.choice", pick)
    assert choose_greeting(None, "admin", True) == ADMIN_GREETINGS[0].format(name="@admin")


def test_first_login_queues_same_greeting_only_once(visitor, monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(TOKEN))
    monkeypatch.setattr(settings, "telegram_bot_username", "test_awards_bot")
    register()
    identity = signed_identity(last_name="Фамилия")
    result = visitor.post("/api/auth/telegram/widget", json={"identity": identity}).json()
    assert result["welcome"]["text"] in [t.format(name="Максим") for t in GREETINGS]
    assert visitor.get("/api/session").json()["welcome"] == result["welcome"]
    with SessionFactory() as db:
        messages = list(db.scalars(select(BotMessage).where(BotMessage.category == "welcome")))
        assert len(messages) == 1 and messages[0].text == result["welcome"]["text"]
    assert visitor.post("/api/auth/logout").status_code == 204
    identity = signed_identity(auth_date=identity["auth_date"] + 1, first_name=None)
    second = visitor.post("/api/auth/telegram/widget", json={"identity": identity})
    assert second.status_code == 200
    assert "@alyonado" in second.json()["welcome"]["text"]
    assert second.json()["welcome"]["id"] != result["welcome"]["id"]
    with SessionFactory() as db:
        assert len(list(db.scalars(select(BotMessage).where(BotMessage.category == "welcome")))) == 1


def test_denied_login_does_not_greet(visitor, monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(TOKEN))
    monkeypatch.setattr(settings, "telegram_bot_username", "test_awards_bot")
    response = visitor.post("/api/auth/telegram/widget", json={
        "identity": signed_identity(username="outsider"),
    })
    assert response.status_code == 403
    with SessionFactory() as db:
        assert db.scalar(select(BotMessage).where(BotMessage.category == "welcome")) is None


def test_legacy_without_first_name_uses_bound_username(participant):
    greeting = participant.get("/api/session").json()["welcome"]["text"]
    assert "@fixture_participant" in greeting and "{name}" not in greeting
