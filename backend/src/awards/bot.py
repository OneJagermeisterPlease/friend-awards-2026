import logging
import signal
from threading import Event

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .bot_updates import process_updates, record_updates
from .database import SessionFactory, engine
from .models_telegram import TelegramPollState
from .telegram_bot import BotUnavailable, TelegramBot

logger = logging.getLogger(__name__)
ALLOWED_UPDATES = ["message", "callback_query"]


def discard_backlog(bot):
    updates = bot.call("getUpdates", offset=-1, limit=1, timeout=0,
                       allowed_updates=ALLOWED_UPDATES)
    with SessionFactory.begin() as db:
        record_updates(db, updates)
        db.flush()
        db.get(TelegramPollState, 1).next_update = updates[-1]["update_id"] + 1 if updates else 0


def run():
    stop = Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: stop.set())
    bot = TelegramBot()
    try:
        with engine.connect() as leader:
            if engine.dialect.name != "postgresql":
                raise RuntimeError("Один процесс бота требует PostgreSQL")
            if not leader.scalar(text("SELECT pg_try_advisory_lock(20261220)")):
                raise RuntimeError("Читатель Telegram уже запущен")
            leader.commit()
            initialized = False
            while not stop.is_set():
                # Потеря соединения с lock завершает процесс без второго читателя.
                leader.execute(text("SELECT 1"))
                leader.commit()
                try:
                    if not initialized:
                        discard_backlog(bot)
                        initialized = True
                    with SessionFactory() as db:
                        offset = db.get(TelegramPollState, 1).next_update
                    updates = bot.call("getUpdates", offset=offset, timeout=1,
                                       allowed_updates=ALLOWED_UPDATES)
                    with SessionFactory.begin() as db:
                        record_updates(db, [])
                    process_updates(bot, updates)
                    if not updates:
                        stop.wait(0.5)
                except BotUnavailable as error:
                    if error.status == 409:
                        raise RuntimeError("Telegram сообщает о другом читателе") from None
                    logger.warning("Telegram недоступен, повтор опроса после паузы")
                    stop.wait(error.retry_after)
                except (SQLAlchemyError, KeyError, TypeError, ValueError):
                    logger.warning("Ошибка обработки Telegram, повтор через 5 с")
                    stop.wait(5)
    finally:
        bot.close()
        engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    run()
