from sqlalchemy.orm import Session

from .database import now
from .models_telegram import TelegramContact, TelegramPollState


def record_updates(db: Session, updates: list[dict]) -> None:
    cursor = db.get(TelegramPollState, 1)
    if cursor is None:
        cursor = TelegramPollState(id=1, next_update=0)
        db.add(cursor)
    for update in updates:
        update_id = update["update_id"]
        if update_id < cursor.next_update:
            continue
        message = update.get("message", {})
        sender = message.get("from", {})
        chat = message.get("chat", {})
        command = message.get("text", "").split(maxsplit=1)
        start = bool(command) and command[0].split("@", 1)[0] == "/start"
        if start and chat.get("type") == "private" and not sender.get("is_bot", True):
            telegram_id = str(sender["id"])
            if chat.get("id") == sender["id"] and db.get(TelegramContact, telegram_id) is None:
                db.add(TelegramContact(telegram_id=telegram_id, started_at=now(db)))
                db.flush()
        cursor.next_update = update_id + 1
    cursor.checked_at = now(db)
