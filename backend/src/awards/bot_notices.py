import logging
import random
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .access import DENIAL
from .database import now
from .models_access import BotMessage, BotNotice, TelegramAccess
from .models_telegram import TelegramContact
from .upsert import insert_for

logger = logging.getLogger(__name__)
JOKES = (
    "Это Еж Еблан. Иглы убрал, а правила оставил. Попробуй по-честному!",
    "Еж Еблан на связи. Такой финт даже мой пьедестал не выдержал. Давай по правилам!",
    "Привет от Ежа Еблана! Лапы заметили шалость. Сделай паузу и не ломай праздник!",
    "Еж Еблан всё видит. Этот трюк в номинации не участвует. Береги иголки!",
)
REASONS = {
    "ballot_rejected": "отклонённый бюллетень топ-3",
    "voting_closed": "голос после закрытия",
    "admin_required": "вход в админку без прав",
    "rate_limited": "слишком частые запросы",
}


def reserve(db: Session, subject: str) -> bool:
    timestamp = now(db)
    statement = insert_for(db, BotNotice).values(
        telegram_id=subject, next_at=timestamp + timedelta(minutes=3),
    ).on_conflict_do_update(
        index_elements=[BotNotice.telegram_id],
        set_={"next_at": timestamp + timedelta(minutes=3)},
        where=BotNotice.next_at <= timestamp,
    ).returning(BotNotice.telegram_id)
    return db.scalar(statement) is not None


def enqueue(db: Session, subject: str, text: str, category: str = "user"):
    if db.get(TelegramContact, subject) is not None:
        if category == "user":
            # После простоя бот не высылает накопившуюся пачку шуток одному человеку.
            db.execute(delete(BotMessage).where(
                BotMessage.chat_id == subject, BotMessage.category == "user",
            ))
        db.add(BotMessage(chat_id=subject, text=text[:1000], category=category, available_at=now(db)))


def deny(db: Session, subject: str):
    if db.get(TelegramContact, subject) is not None and reserve(db, subject):
        enqueue(db, subject, DENIAL)


def violation(db: Session, subject: str, name: str, reason: str):
    logger.warning("Telegram %s: %s", subject, reason)
    if not reserve(db, subject):
        return
    enqueue(db, subject, random.choice(JOKES))
    recipients = db.scalars(select(TelegramAccess).where(
        TelegramAccess.enabled.is_(True), TelegramAccess.is_admin.is_(True),
        TelegramAccess.telegram_id.is_not(None),
    ))
    actor = " ".join(name.split())[:120]
    for admin in recipients:
        enqueue(db, admin.telegram_id, f"{actor} (id {subject}): {REASONS[reason]}", "admin")
