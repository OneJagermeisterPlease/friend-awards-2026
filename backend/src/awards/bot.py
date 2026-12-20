import logging
import signal
from threading import Event

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .bot_delivery import deliver
from .bot_updates import record_updates
from .database import SessionFactory, engine
from .models_telegram import TelegramPollState
from .telegram_bot import BotUnavailable, TelegramBot

logger = logging.getLogger(__name__)


def run():
    stop = Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: stop.set())
    bot = TelegramBot()
    # Один читатель на БД. Позиция подтверждается Telegram только после commit.
    with engine.connect() as leader:
        if engine.dialect.name == "postgresql":
            if not leader.scalar(text("SELECT pg_try_advisory_lock(20261220)")):
                raise RuntimeError("Читатель Telegram уже запущен")
            leader.commit()
        try:
            while not stop.is_set():
                try:
                    with SessionFactory() as db:
                        cursor = db.get(TelegramPollState, 1)
                        offset = cursor.next_update if cursor else 0
                    updates = bot.call("getUpdates", offset=offset, timeout=25,
                                       allowed_updates=["message"])
                    with SessionFactory.begin() as db:
                        record_updates(db, updates)
                    deliver(bot)
                except (BotUnavailable, SQLAlchemyError, KeyError, TypeError):
                    logger.warning("Не удалось обновить список участников Telegram, повтор через 5 с")
                    stop.wait(5)
        finally:
            bot.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    run()
