from datetime import timedelta

from sqlalchemy import select

from awards.bot_delivery import deliver
from awards.database import SessionFactory, as_utc, now
from awards.models_access import BotMessage
from awards.telegram_bot import BotUnavailable


def test_delivery_retries_without_blocking_other_chats():
    with SessionFactory.begin() as db:
        for chat in ("broken", "working"):
            db.add(BotMessage(chat_id=chat, text="Привет от Ежа", available_at=now(db)))
    calls = []
    class FakeBot:
        def call(self, method, **payload):
            calls.append((method, payload))
            if payload["chat_id"] == "broken":
                raise BotUnavailable()
    deliver(FakeBot())
    assert len(calls) == 2 and all(method == "sendMessage" for method, _ in calls)
    with SessionFactory.begin() as db:
        pending = list(db.scalars(select(BotMessage)))
        assert len(pending) == 1 and pending[0].attempts == 1
        assert as_utc(pending[0].available_at) > now(db)
        pending[0].available_at = now(db) - timedelta(seconds=1)
        pending[0].attempts = 4
    deliver(FakeBot())
    with SessionFactory() as db:
        assert not list(db.scalars(select(BotMessage)))


def test_offline_jokes_coalesce_and_delivery_extends_cooldown():
    from awards.bot_notices import violation
    from awards.models_access import BotNotice
    from awards.models_telegram import TelegramContact

    with SessionFactory.begin() as db:
        db.add(TelegramContact(telegram_id="123", started_at=now(db)))
        db.flush()
        violation(db, "123", "Друг", "admin_required")
    with SessionFactory.begin() as db:
        db.get(BotNotice, "123").next_at = now(db) - timedelta(seconds=1)
    with SessionFactory.begin() as db:
        violation(db, "123", "Друг", "rate_limited")
        assert len(list(db.scalars(select(BotMessage)))) == 1
        # Между созданием и отправкой прошла часть окна.
        db.get(BotNotice, "123").next_at = now(db) + timedelta(seconds=10)
    calls = []
    class FakeBot:
        def call(self, method, **payload):
            calls.append(payload)
    deliver(FakeBot())
    assert len(calls) == 1
    with SessionFactory() as db:
        assert as_utc(db.get(BotNotice, "123").next_at) > now(db) + timedelta(minutes=2)
