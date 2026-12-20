from sqlalchemy.orm import Session

from .access import eligible
from .bot_notices import deny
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
        sender, chat = message.get("from", {}), message.get("chat", {})
        if (chat.get("type") == "private" and not sender.get("is_bot", True)
                and chat.get("id") == sender.get("id")):
            subject = str(sender["id"])
            contact = db.get(TelegramContact, subject)
            if contact is None:
                contact = TelegramContact(telegram_id=subject)
                db.add(contact)
                db.flush()
            command = message.get("text", "").split(maxsplit=1)
            if command and command[0].split("@", 1)[0] == "/start":
                contact.started_at = contact.started_at or now(db)
            if eligible(db, subject, sender.get("username")) is None:
                deny(db, subject)
        cursor.next_update = update_id + 1
    cursor.checked_at = now(db)
