from sqlalchemy import select
from sqlalchemy.orm import Session

from .access import bind
from .database import now
from .errors import Problem
from .models_auth import Invitation, User
from .models_telegram import TelegramContact
from .season import SEASON_ID, lock_season


def enter_identity(
    db: Session,
    issuer: str,
    subject: str,
    name: str,
    invite_hash: str | None,
    username: str | None = None,
    first_name: str | None = None,
) -> User:
    lock_season(db)
    access = None
    if issuer == "https://oauth.telegram.org":
        access = bind(db, subject, username)
        contact = db.get(TelegramContact, subject)
        if contact is None or contact.started_at is None:
            raise Problem(403, "telegram_start_required")
    user = db.scalar(select(User).where(User.issuer == issuer, User.subject == subject))
    if user is None:
        user = User(issuer=issuer, subject=subject, display_name=name)
        db.add(user)
        db.flush()
    else:
        user.display_name = name
    user.telegram_admin = bool(access and access.is_admin)
    if invite_hash:
        claim_invitation(db, user, invite_hash)
    if access:
        from .welcome import greet

        greet(db, user, first_name, username or access.display_username, access.is_admin)
    return user


def claim_invitation(db: Session, user: User, invite_hash: str) -> None:
    invitation = db.scalar(
        select(Invitation).where(
            Invitation.token_hash == invite_hash,
            Invitation.season_id == SEASON_ID,
        )
    )
    if invitation is None or invitation.revoked or invitation.user_id not in {None, user.id}:
        raise Problem(403, "invite_invalid")
    if invitation.user_id == user.id:
        return
    existing = db.scalar(
        select(Invitation).where(Invitation.season_id == SEASON_ID, Invitation.user_id == user.id)
    )
    if existing is not None:
        if existing.revoked:
            existing.user_id = None
            db.flush()
        else:
            return
    invitation.user_id = user.id
    invitation.claimed_at = now(db)
