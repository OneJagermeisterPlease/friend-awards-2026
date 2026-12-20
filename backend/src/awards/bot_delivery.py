from datetime import timedelta

from sqlalchemy import case, delete, select

from .database import SessionFactory, now
from .models_access import BotMessage, BotNotice
from .telegram_bot import BotUnavailable
from .upsert import insert_for


def deliver(bot, limit=20):
    # Отправитель один, под advisory lock процесса бота.
    with SessionFactory() as db:
        ids = list(db.scalars(select(BotMessage.id).where(
            BotMessage.available_at <= now(db),
        ).order_by(BotMessage.id).limit(limit)))
    for message_id in ids:
        with SessionFactory.begin() as db:
            message = db.get(BotMessage, message_id)
            if message is None:
                continue
            message.attempts += 1
            # Фиксируем паузу до сетевого вызова, в том числе на случай аварии после отправки.
            message.available_at = now(db) + timedelta(seconds=180 * 2**(message.attempts - 1))
            if message.category == "user":
                next_at = now(db) + timedelta(minutes=3)
                db.execute(insert_for(db, BotNotice).values(
                    telegram_id=message.chat_id, next_at=next_at,
                ).on_conflict_do_update(index_elements=[BotNotice.telegram_id], set_={
                    "next_at": case((BotNotice.next_at > next_at, BotNotice.next_at), else_=next_at),
                }))
            chat_id, content, attempts = message.chat_id, message.text, message.attempts
        try:
            bot.call("sendMessage", chat_id=chat_id, text=content)
        except BotUnavailable:
            if attempts < 5:
                continue
        with SessionFactory.begin() as db:
            db.execute(delete(BotMessage).where(BotMessage.id == message_id))
    with SessionFactory.begin() as db:
        db.execute(delete(BotMessage).where(
            BotMessage.available_at < now(db) - timedelta(days=1),
        ))
