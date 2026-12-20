from sqlalchemy import select

from .access import DENIAL, bind, eligible
from .bot_login import CANCELLED, EXPIRED
from .crypto import digest
from .database import SessionFactory
from .login_codes import state_of
from .models_login import TelegramLoginCode
from .season import lock_season
from .telegram_bot import BotUnavailable

DONE = "Готово, возвращайся на сайт"


def confirm(bot, query):
    sender, message = query.get("from", {}), query.get("message", {})
    chat, data = message.get("chat", {}), query.get("data", "")
    valid = (chat.get("type") == "private" and not sender.get("is_bot", True)
             and chat.get("id") == sender.get("id") and data.startswith("login:"))
    if valid:
        with SessionFactory.begin() as db:
            lock_season(db)
            code = db.scalar(select(TelegramLoginCode).where(
                TelegramLoginCode.code_hash == digest(data[6:]),
            ).with_for_update())
            if (code and code.telegram_id == str(sender["id"])
                    and code.message_id == message.get("message_id")):
                state = state_of(db, code)
                if state == "awaiting":
                    username = sender.get("username")
                    if eligible(db, code.telegram_id, username):
                        bind(db, code.telegram_id, username)
                        code.username = (username or "")[:32] or None
                        code.first_name = (sender.get("first_name") or "")[:120] or None
                        code.state = "confirmed"
                    else:
                        code.state = "denied"
                elif state == "expired":
                    code.state = "expired"
                code.edit_pending = code.state != "awaiting"
    bot.call("answerCallbackQuery", callback_query_id=query["id"])


def edit_replies(bot):
    with SessionFactory() as db:
        keys = list(db.scalars(select(TelegramLoginCode.code_hash).where(
            TelegramLoginCode.edit_pending.is_(True),
            TelegramLoginCode.message_id.is_not(None),
        ).limit(5)))
    for key in keys:
        with SessionFactory.begin() as db:
            code = db.scalar(select(TelegramLoginCode).where(
                TelegramLoginCode.code_hash == key,
            ).with_for_update())
            state = state_of(db, code)
            text = DONE if state in {"confirmed", "consumed"} else {
                "denied": DENIAL, "cancelled": CANCELLED,
            }.get(state, EXPIRED)
            try:
                bot.call("editMessageText", chat_id=code.telegram_id, message_id=code.message_id,
                         text=text, reply_markup={"inline_keyboard": []})
            except BotUnavailable as error:
                if error.status in {409, 429}:
                    raise
                continue
            code.edit_pending = False
