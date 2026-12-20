from sqlalchemy import func, select
from widget_helpers import start_update

from awards.bot_updates import record_updates
from awards.database import SessionFactory
from awards.models_telegram import TelegramContact, TelegramPollState


def test_bot_records_private_start_idempotently_and_persists_cursor():
    updates = [start_update(1), start_update(2, text="/start awards"),
               start_update(3, user_id=321, text="hello"),
               start_update(4, user_id=654, chat={"id": -123, "type": "group"}),
               start_update(5, user_id=987, **{"from": {"id": 987, "is_bot": True}})]
    with SessionFactory.begin() as db:
        record_updates(db, updates)
    with SessionFactory.begin() as db:
        record_updates(db, updates)
        assert db.scalar(select(func.count()).select_from(TelegramContact)) == 2
        assert db.get(TelegramContact, "1234567890123") is not None
        assert db.get(TelegramPollState, 1).next_update == 6
        assert db.get(TelegramPollState, 1).checked_at is not None


def test_bot_does_not_advance_cursor_on_rollback():
    with SessionFactory() as db:
        record_updates(db, [start_update(10)])
        db.rollback()
    with SessionFactory() as db:
        assert db.get(TelegramPollState, 1) is None
        assert db.get(TelegramContact, "1234567890123") is None


def test_health_tracks_successful_polls_and_rejects_stale_state():
    from datetime import timedelta

    import pytest

    from awards.bot_health import healthy
    from awards.database import now, sqlite

    if sqlite:
        pytest.skip("Проверка production healthcheck требует Postgres")
    assert not healthy()
    with SessionFactory.begin() as db:
        record_updates(db, [])
    assert healthy()
    with SessionFactory.begin() as db:
        db.get(TelegramPollState, 1).checked_at = now(db) - timedelta(seconds=121)
    assert not healthy()
