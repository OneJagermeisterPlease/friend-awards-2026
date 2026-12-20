import logging

from .bot_confirm import confirm, edit_replies
from .bot_login import start
from .database import SessionFactory, now
from .models_telegram import TelegramPollState
from .telegram_bot import BotUnavailable

logger = logging.getLogger(__name__)


def record_updates(db, updates):
    cursor = db.get(TelegramPollState, 1)
    if cursor is None:
        cursor = TelegramPollState(id=1, next_update=0)
        db.add(cursor)
    for update in updates:
        cursor.next_update = max(cursor.next_update, update["update_id"] + 1)
    cursor.checked_at = now(db)


def process_updates(bot, updates):
    for update in updates:
        with SessionFactory.begin() as db:
            cursor = db.get(TelegramPollState, 1)
            if cursor and update["update_id"] < cursor.next_update:
                continue
            # До сетевой отправки: после сбоя /start не отправится второй раз.
            record_updates(db, [update])
        try:
            if "message" in update:
                start(bot, update["message"])
            elif "callback_query" in update:
                confirm(bot, update["callback_query"])
        except BotUnavailable as error:
            if error.status in {409, 429}:
                raise
            logger.warning("Сетевой сбой ответа Telegram; повтори вход на сайте")
    edit_replies(bot)
