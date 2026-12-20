import pytest
from login_helpers import TOKEN, login
from pydantic import SecretStr
from sqlalchemy import select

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


def test_login_keeps_greeting_on_site_without_bot_messages(visitor, monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(TOKEN))
    monkeypatch.setattr(settings, "telegram_bot_username", "test_awards_bot")
    result = login(visitor).json()
    assert result["welcome"]["text"] in [t.format(name="Максим") for t in GREETINGS]
    assert visitor.get("/api/session").json()["welcome"] == result["welcome"]
    with SessionFactory() as db:
        messages = list(db.scalars(select(BotMessage).where(BotMessage.category == "welcome")))
        assert messages == []
    assert visitor.post("/api/auth/logout").status_code == 204
    second = login(visitor, first_name=None)
    assert second.status_code == 200
    assert "@alyonado" in second.json()["welcome"]["text"]
    assert second.json()["welcome"]["id"] != result["welcome"]["id"]
    with SessionFactory() as db:
        assert not list(db.scalars(select(BotMessage)))


def test_denied_login_does_not_greet(visitor, monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(TOKEN))
    monkeypatch.setattr(settings, "telegram_bot_username", "test_awards_bot")
    response = login(visitor, username="outsider")
    assert response.status_code == 403
    with SessionFactory() as db:
        assert db.scalar(select(BotMessage).where(BotMessage.category == "welcome")) is None


def test_login_greeting_uses_telegram_first_name(participant):
    greeting = participant.get("/api/session").json()["welcome"]["text"]
    assert "Участник" in greeting and "{name}" not in greeting
