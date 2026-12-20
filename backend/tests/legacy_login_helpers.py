from urllib.parse import parse_qs, urlsplit

from pydantic import SecretStr


def make_telegram_login(monkeypatch):
    from awards import routes_login
    from awards.settings import settings

    monkeypatch.setattr(settings, "telegram_client_id", "123")
    monkeypatch.setattr(settings, "telegram_client_secret", SecretStr("mock"))

    def login(client, subject, destination="/nominations"):
        from awards.database import SessionFactory, now
        from awards.models_telegram import TelegramContact

        with SessionFactory.begin() as db:
            if db.get(TelegramContact, subject) is None:
                db.add(TelegramContact(telegram_id=subject, started_at=now(db)))
        from access_helpers import allow

        username = allow(subject)
        monkeypatch.setattr(routes_login, "exchange_identity", lambda *_: (subject, "Участник", username))
        start = client.get("/api/auth/telegram", params={"next": destination})
        assert start.status_code == 303
        state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
        callback = client.get(
            "/api/auth/telegram/callback", params={"code": "test-code", "state": state}
        )
        return callback.headers["location"]

    return login
