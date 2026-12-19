import os
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

workspace = TemporaryDirectory(prefix="awards-tests-")
TEST_ADMIN_TOKEN = "organizer-test-token"
ORIGIN = "http://127.0.0.1:5173"


def pytest_configure():
    test_url = os.environ.get("AWARDS_TEST_DATABASE_URL")
    if test_url and not test_url.endswith("/awards_tests"):
        raise RuntimeError("Tests require a separate database named awards_tests")

    os.environ["AWARDS_DATABASE_URL"] = test_url or f"sqlite:///{workspace.name}/test.db"
    os.environ["AWARDS_STORAGE_DIR"] = str(Path(workspace.name) / "media")
    os.environ["AWARDS_STORAGE_BUCKET"] = ""
    os.environ["AWARDS_SITE_URL"] = "http://127.0.0.1:5173"
    os.environ["AWARDS_RUN_ICON_WORKER"] = "false"
    os.environ["AWARDS_OPENROUTER_API_KEY"] = ""
    os.environ["AWARDS_TELEGRAM_BOT_TOKEN"] = ""
    os.environ["AWARDS_TELEGRAM_BOT_USERNAME"] = ""
    os.environ["AWARDS_TELEGRAM_CLIENT_ID"] = ""
    os.environ["AWARDS_TELEGRAM_CLIENT_SECRET"] = ""
    os.environ["AWARDS_ADMIN_TOKEN"] = TEST_ADMIN_TOKEN


@pytest.fixture(autouse=True)
def reset_database() -> Iterator[None]:
    from awards.database import Base, SessionFactory, engine, now
    from awards.models_event import Season

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionFactory.begin() as db:
        timestamp = now(db)
        db.add(
            Season(
                id=1,
                title="Проверка премии",
                timezone="Europe/Moscow",
                opens_at=timestamp - timedelta(seconds=5),
                closes_at=timestamp + timedelta(hours=1),
                scheduled=False,
            )
        )
    yield


def make_client() -> TestClient:
    from awards.main import app

    return TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}, follow_redirects=False)


@pytest.fixture()
def visitor():
    return make_client()


@pytest.fixture()
def organizer():
    client = make_client()
    assert client.post("/api/auth/admin", json={"token": TEST_ADMIN_TOKEN}).is_success
    return client


@pytest.fixture()
def icon_provider(monkeypatch) -> None:
    from awards import worker
    from awards.settings import PROJECT

    icon = (PROJECT / "frontend" / "src" / "assets" / "hedgehog-orb.webp").read_bytes()
    monkeypatch.setattr(worker, "make_icon", lambda _: icon)


@pytest.fixture()
def telegram_login(monkeypatch):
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
        monkeypatch.setattr(routes_login, "exchange_identity", lambda *_: (subject, "Участник"))
        start = client.get("/api/auth/telegram", params={"next": destination})
        assert start.status_code == 303
        state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
        callback = client.get(
            "/api/auth/telegram/callback", params={"code": "test-code", "state": state}
        )
        return callback.headers["location"]

    return login


@pytest.fixture()
def participant(telegram_login):
    client = make_client()
    assert telegram_login(client, "participant") == "/nominations"
    return client
