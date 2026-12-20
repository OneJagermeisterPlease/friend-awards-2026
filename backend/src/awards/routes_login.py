from urllib.parse import urlencode

from fastapi import APIRouter, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from .database import Database
from .enrollment import enter_identity
from .errors import Problem
from .identities import SESSION_COOKIE, TELEGRAM_ISSUER, user_view
from .login_codes import (
    COOKIE_PATH,
    LOGIN_COOKIE,
    browser_code,
    create_code,
    require_confirmed,
    state_of,
)
from .season import lock_season
from .session_cookie import issue_session
from .settings import settings

router = APIRouter(prefix="/api/auth/telegram")


class CodeRequest(BaseModel):
    invite: str = Field(default="", max_length=100)


@router.get("")
def old_link(next: str = "/nominations", invite: str = ""):
    return RedirectResponse("/login?" + urlencode({"next": next[:280], "invite": invite[:100]}), 303)


@router.post("/code")
def begin(payload: CodeRequest, request: Request, response: Response, db: Database):
    if not settings.telegram_bot_configured:
        raise Problem(503, "telegram_unavailable")
    lock_season(db)
    return create_code(db, request, response, payload.invite)


@router.get("/code")
def status(request: Request, db: Database):
    code = browser_code(db, request)
    return {"state": state_of(db, code) if code else "idle"}


@router.delete("/code", status_code=204)
def cancel(request: Request, db: Database):
    lock_season(db)
    code = browser_code(db, request)
    if code and state_of(db, code) in {"pending", "awaiting", "confirmed"}:
        code.state, code.edit_pending = "cancelled", code.message_id is not None
    db.commit()


@router.post("/complete")
def complete(request: Request, response: Response, db: Database):
    lock_season(db)
    code = require_confirmed(db, request)
    request.state.telegram_subject = code.telegram_id
    user = enter_identity(db, TELEGRAM_ISSUER, code.telegram_id,
                          code.first_name or f"@{code.username or ''}", code.invite_hash,
                          username=code.username, first_name=code.first_name)
    code.state = "consumed"
    issue_session(db, response, user, request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(LOGIN_COOKIE, path=COOKIE_PATH, secure=settings.secure_cookies,
                           httponly=True, samesite="lax")
    return {"user": user_view(user), "welcome": user.welcome}
