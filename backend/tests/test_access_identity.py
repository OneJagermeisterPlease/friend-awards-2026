from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import make_client
from pydantic import SecretStr
from widget_helpers import TOKEN, register, signed_identity

from awards.settings import settings


@pytest.fixture(autouse=True)
def configure(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(TOKEN))
    monkeypatch.setattr(settings, "telegram_bot_username", "test_bot")


def login(client, subject=1234567890123, **changes):
    return client.post("/api/auth/telegram/widget", json={"identity": signed_identity(subject, **changes)})


def test_binding_survives_rename_and_blocks_username_reuse(visitor, organizer):
    register()
    assert login(visitor, username="@ALYONADO").status_code == 200
    other = make_client()
    register(321)
    assert login(other, 321, username="alyonado").status_code == 403
    assert other.get("/api/session").json()["user"] is None
    assert login(visitor, username="brand_new_name", first_name="Новое имя").status_code == 200
    assert login(visitor, username=None, first_name="Без юзернейма").status_code == 200
    entry = next(e for e in organizer.get("/api/admin/access").json() if e["display_username"] == "alyonado")
    assert entry["telegram_id"] == "1234567890123"
    assert organizer.delete(f"/api/admin/access/{entry['id']}").status_code == 204
    assert visitor.get("/api/session").json()["user"] is None
    assert login(visitor, username="alyonado").status_code == 403


@pytest.mark.parametrize("username", ["ISSSSSSSSSSA", "ilikeeatmeet", "OneJagermeisterPlease"])
def test_telegram_admin_and_live_demotion(visitor, organizer, username):
    register()
    assert login(visitor, username=username.swapcase()).json()["user"]["admin"]
    assert visitor.get("/api/admin/overview").status_code == 200
    entry = next(e for e in organizer.get("/api/admin/access").json() if e["display_username"] == username)
    assert organizer.patch(f"/api/admin/access/{entry['id']}", json={"is_admin": False}).status_code == 200
    assert visitor.get("/api/admin/overview").status_code == 403
    assert visitor.get("/api/session").json()["user"]["can_vote"]
    assert organizer.get("/api/admin/overview").status_code == 200


def test_unknown_and_missing_username_never_get_session(visitor):
    register()
    for username in (None, "outsider", "ISSSA"):
        response = login(visitor, username=username)
        assert response.status_code == 403 and response.json()["detail"] == "access_denied"
        assert "set-cookie" not in response.headers


def test_concurrent_first_binding_has_one_winner(organizer):
    register(111)
    register(222)
    def enter(subject):
        return login(make_client(), subject, username="lyasper").status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(enter, (111, 222))) == [200, 403]


def test_site_denial_queues_exact_bot_text_after_private_start(visitor):
    from sqlalchemy import select

    from awards.access import DENIAL
    from awards.database import SessionFactory
    from awards.models_access import BotMessage

    register()
    response = login(visitor, username="stranger")
    assert response.status_code == 403
    with SessionFactory() as db:
        messages = list(db.scalars(select(BotMessage)))
        assert len(messages) == 1 and messages[0].text == DENIAL
        assert messages[0].chat_id == "1234567890123"
