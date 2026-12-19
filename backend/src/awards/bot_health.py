from datetime import timedelta

from .database import SessionFactory, as_utc, now
from .models_telegram import TelegramPollState


def healthy() -> bool:
    with SessionFactory() as db:
        cursor = db.get(TelegramPollState, 1)
        return bool(cursor and cursor.checked_at and
                    now(db) - as_utc(cursor.checked_at) < timedelta(seconds=120))


if __name__ == "__main__":
    raise SystemExit(0 if healthy() else 1)
