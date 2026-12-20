from datetime import timedelta

from sqlalchemy import select

from awards.database import SessionFactory, now
from awards.models_access import BotMessage, RequestWindow


def test_member_rate_limit_and_cooldown(participant):
    for _ in range(240):
        assert participant.get("/api/session").status_code == 200
    response = participant.get("/api/session")
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    assert response.headers["cache-control"] == "private, no-store"
    participant.get("/api/session")
    with SessionFactory.begin() as db:
        assert len(list(db.scalars(select(BotMessage).where(BotMessage.category == "user")))) == 1
        for window in db.scalars(select(RequestWindow)):
            window.started_at = now(db) - timedelta(seconds=61)
    assert participant.get("/api/session").status_code == 200


def test_guest_throttle_only_logs_and_health_is_not_throttled(visitor, caplog):
    for _ in range(40):
        assert visitor.post("/api/auth/logout").status_code == 204
    assert visitor.post("/api/auth/logout").status_code == 429
    with SessionFactory() as db:
        assert not list(db.scalars(select(BotMessage)))
    assert "Гость: rate_limited" in caplog.text
    assert visitor.get("/api/health").status_code == 200


def test_guests_behind_trusted_proxy_have_separate_limits():
    from fastapi.testclient import TestClient

    from awards.main import app

    with TestClient(app, base_url="http://127.0.0.1:5173", client=("127.0.0.1", 5000),
                    headers={"Origin": "http://127.0.0.1:5173"}) as client:
        for _ in range(40):
            assert client.post("/api/auth/logout", headers={"X-Real-IP": "198.51.100.1"}).status_code == 204
        assert client.post("/api/auth/logout", headers={"X-Real-IP": "198.51.100.1"}).status_code == 429
        assert client.post("/api/auth/logout", headers={"X-Real-IP": "198.51.100.2"}).status_code == 204
