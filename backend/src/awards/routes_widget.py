from datetime import timedelta

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete

from .crypto import digest
from .database import Database, now
from .enrollment import enter_identity
from .errors import Problem
from .identities import SESSION_COOKIE, TELEGRAM_ISSUER, user_view
from .models_telegram import TelegramReceipt
from .season import lock_season
from .session_cookie import issue_session
from .telegram_widget import WidgetIdentity, verify_widget

router = APIRouter(prefix="/api/auth/telegram")


class WidgetLogin(BaseModel):
    identity: WidgetIdentity
    invite: str = Field(default="", max_length=100)


@router.post("/widget")
def login(payload: WidgetLogin, request: Request, response: Response, db: Database):
    timestamp = now(db)
    subject, name = verify_widget(payload.identity, timestamp.timestamp())
    request.state.telegram_subject = subject
    lock_season(db)
    db.execute(delete(TelegramReceipt).where(TelegramReceipt.expires_at <= timestamp))
    if db.get(TelegramReceipt, payload.identity.hash) is not None:
        raise Problem(400, "login_expired")
    user = enter_identity(
        db, TELEGRAM_ISSUER, subject, name, digest(payload.invite) if payload.invite else None,
        username=payload.identity.username, first_name=payload.identity.first_name,
    )
    db.add(TelegramReceipt(signature=payload.identity.hash, expires_at=timestamp + timedelta(minutes=6)))
    issue_session(db, response, user, request.cookies.get(SESSION_COOKIE))
    return {"user": user_view(user), "welcome": user.welcome}
