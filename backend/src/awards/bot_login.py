import re

from sqlalchemy import select

from .crypto import digest
from .database import SessionFactory, now
from .login_codes import state_of
from .models_login import TelegramLoginCode
from .models_telegram import TelegramContact
from .season import lock_season
from .telegram_bot import BotUnavailable

EXPIRED = "Время на вход истекло или код уже использован. Начни вход заново на сайте."
CANCELLED = "Вход отменён. Если передумаешь, нажми кнопку входа на сайте."


def private_sender(message):
    sender, chat = message.get("from", {}), message.get("chat", {})
    if (chat.get("type") == "private" and not sender.get("is_bot", True)
            and sender.get("id") == chat.get("id") and sender.get("id") is not None):
        return sender
    return None


def start(bot, message):
    sender = private_sender(message)
    parts = message.get("text", "").split(maxsplit=1)
    if not sender or not parts or parts[0].split("@", 1)[0] != "/start":
        return
    raw = parts[1] if len(parts) == 2 else ""
    text, keyboard, key = EXPIRED, None, None
    with SessionFactory.begin() as db:
        lock_season(db)
        code = db.scalar(select(TelegramLoginCode).where(
            TelegramLoginCode.code_hash == digest(raw),
        ).with_for_update()) if re.fullmatch(r"[A-Za-z0-9_-]{43}", raw) else None
        if code and state_of(db, code) == "pending":
            key = code.code_hash
            code.telegram_id, code.state = str(sender["id"]), "awaiting"
            code.username = (sender.get("username") or "")[:32] or None
            code.first_name = (sender.get("first_name") or "")[:120] or None
            contact = db.get(TelegramContact, code.telegram_id)
            if contact is None:
                contact = TelegramContact(telegram_id=code.telegram_id)
                db.add(contact)
            contact.started_at = contact.started_at or now(db)
            text = "Подтверди вход на awards.songoku.ru, только если сам нажал кнопку на сайте."
            keyboard = {"inline_keyboard": [[{"text": "Да, это я", "callback_data": "login:" + raw}]]}
        elif code and state_of(db, code) == "cancelled":
            text = CANCELLED
    payload = {"chat_id": sender["id"], "text": text}
    if keyboard:
        payload["reply_markup"] = keyboard
    try:
        sent = bot.call("sendMessage", **payload)
    except BotUnavailable:
        if key:
            with SessionFactory.begin() as db:
                db.get(TelegramLoginCode, key).state = "cancelled"
        raise
    if key:
        with SessionFactory.begin() as db:
            code = db.get(TelegramLoginCode, key)
            code.message_id = sent["message_id"]
            code.edit_pending = state_of(db, code) not in {"awaiting", "pending"}
