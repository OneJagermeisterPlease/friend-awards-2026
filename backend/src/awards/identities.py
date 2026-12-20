from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select

from .access import by_id
from .crypto import digest
from .database import Database, as_utc, now
from .errors import Problem
from .models_auth import LoginSession, User
from .models_telegram import TelegramContact
from .settings import settings

TELEGRAM_ISSUER = "https://oauth.telegram.org"
ADMIN_ISSUER = "admin-token"
SESSION_COOKIE = "awards_session"


def is_admin(user: User | None) -> bool:
    if user is None:
        return False
    if user.issuer == TELEGRAM_ISSUER:
        return getattr(user, "telegram_admin", False)
    if user.issuer != ADMIN_ISSUER:
        return False
    configured = settings.admin_token.get_secret_value()
    return bool(configured) and compare_digest(user.subject, digest(configured))


def can_vote(user: User | None) -> bool:
    return user is not None and user.issuer == TELEGRAM_ISSUER


def current_user(request: Request, db: Database) -> User | None:
    return resolve_user(request.cookies.get(SESSION_COOKIE), db)


def resolve_user(cookie: str | None, db) -> User | None:
    if cookie is None or len(cookie) > 100:
        return None
    found = db.execute(
        select(User, LoginSession)
        .join(LoginSession)
        .where(LoginSession.token_hash == digest(cookie), LoginSession.expires_at > now(db))
    ).first()
    user, login = found if found else (None, None)
    if user:
        user.welcome = {"id": as_utc(login.expires_at).isoformat(), "text": login.greeting} if login.greeting else None
    if can_vote(user):
        access = by_id(db, user.subject)
        contact = db.get(TelegramContact, user.subject)
        if access is None or not access.enabled or contact is None or contact.started_at is None:
            return None
        user.telegram_admin = access.is_admin
    return user if can_vote(user) or is_admin(user) else None


OptionalUser = Annotated[User | None, Depends(current_user)]


def authenticated(user: OptionalUser) -> User:
    if user is None:
        raise Problem(401, "sign_in_required")
    return user


Authenticated = Annotated[User, Depends(authenticated)]


def admin_user(user: Authenticated) -> User:
    if not is_admin(user):
        raise Problem(403, "admin_required")
    return user


Admin = Annotated[User, Depends(admin_user)]


def telegram_user(user: Authenticated) -> User:
    if not can_vote(user):
        raise Problem(403, "telegram_required")
    return user


TelegramUser = Annotated[User, Depends(telegram_user)]


def user_view(user: User) -> dict:
    return {"name": user.display_name, "admin": is_admin(user), "can_vote": can_vote(user)}
