from urllib.parse import parse_qs, urlsplit

from pydantic import SecretStr

from awards.bot_confirm import confirm, edit_replies
from awards.bot_login import start
from awards.settings import settings

TOKEN = "123456789:fictional-token-only-for-unit-tests"


class FakeBot:
    def __init__(self):
        self.calls = []

    def call(self, method, **payload):
        self.calls.append((method, payload))
        return {"message_id": 101} if method == "sendMessage" else True


def configure(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(TOKEN))
    monkeypatch.setattr(settings, "telegram_bot_username", "test_awards_bot")


def create(client, invite=""):
    response = client.post("/api/auth/telegram/code", json={"invite": invite})
    assert response.status_code == 200, response.text
    return parse_qs(urlsplit(response.json()["url"]).query)["start"][0]


def sender(subject=1234567890123, username="alyonado", first_name="Максим"):
    return {"id": subject, "is_bot": False, "username": username, "first_name": first_name}


def start_message(raw, actor=None):
    actor = actor or sender()
    return {"from": actor, "chat": {"id": actor["id"], "type": "private"}, "text": "/start " + raw}


def callback(raw, actor=None, message_id=101):
    actor = actor or sender()
    return {"id": "query-test", "from": actor, "data": "login:" + raw,
            "message": {"message_id": message_id, "chat": {"id": actor["id"], "type": "private"}}}


def login(client, subject=1234567890123, username="alyonado", first_name="Максим", invite="", **_):
    raw, bot = create(client, invite), FakeBot()
    actor = sender(subject, username, first_name)
    start(bot, start_message(raw, actor))
    confirm(bot, callback(raw, actor))
    edit_replies(bot)
    return client.post("/api/auth/telegram/complete", json={})
