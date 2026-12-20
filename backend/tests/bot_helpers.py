from awards.database import SessionFactory, now
from awards.models_telegram import TelegramContact


def start_update(update_id=1, user_id=1234567890123, **message_changes):
    message = {"chat": {"id": user_id, "type": "private"},
               "from": {"id": user_id, "is_bot": False, "username": "alyonado"}, "text": "/start"}
    return {"update_id": update_id, "message": message | message_changes}


def register(user_id=1234567890123):
    with SessionFactory.begin() as db:
        if db.get(TelegramContact, str(user_id)) is None:
            db.add(TelegramContact(telegram_id=str(user_id), started_at=now(db)))
