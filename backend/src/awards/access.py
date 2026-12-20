import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from .errors import Problem
from .models_access import TelegramAccess

DENIAL = "Привет, я Еж Еблан, но меня админят не ебланы - тебе заходить сюда нельзя"


def normalize_username(value: str) -> str:
    clean = value.strip().lstrip("@")
    if not re.fullmatch(r"[a-zA-Z0-9_]{3,32}", clean):
        raise Problem(422, "username_invalid")
    return clean.lower()


def by_id(db: Session, subject: str) -> TelegramAccess | None:
    return db.scalar(select(TelegramAccess).where(TelegramAccess.telegram_id == subject))


def eligible(db: Session, subject: str, username: str | None) -> TelegramAccess | None:
    bound = by_id(db, subject)
    if bound is not None:
        return bound if bound.enabled else None
    try:
        key = normalize_username(username or "")
    except Problem:
        return None
    return db.scalar(select(TelegramAccess).where(
        TelegramAccess.username == key, TelegramAccess.enabled.is_(True),
        TelegramAccess.telegram_id.is_(None),
    ))


def bind(db: Session, subject: str, username: str | None) -> TelegramAccess:
    # Блокировка сезона в enter_identity сериализует первую привязку и изменения списка.
    entry = eligible(db, subject, username)
    if entry is None:
        raise Problem(403, "access_denied")
    entry.telegram_id = subject
    db.flush()
    return entry


def entry_view(entry: TelegramAccess) -> dict:
    return {key: getattr(entry, key) for key in (
        "id", "display_username", "telegram_id", "is_admin", "enabled",
    )}
