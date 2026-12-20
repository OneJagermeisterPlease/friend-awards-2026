from datetime import timedelta

from sqlalchemy import delete, select

from .crypto import digest, token
from .database import as_utc, now
from .errors import Problem
from .models_login import TelegramLoginCode
from .settings import settings

LOGIN_COOKIE = "awards_bot_login"
COOKIE_PATH = "/api/auth/telegram"


def state_of(db, code):
    if code.state in {"pending", "awaiting", "confirmed"} and as_utc(code.expires_at) <= now(db):
        return "expired"
    return code.state


def browser_code(db, request):
    browser = request.cookies.get(LOGIN_COOKIE, "")
    if not browser or len(browser) > 100:
        return None
    return db.scalar(select(TelegramLoginCode).where(
        TelegramLoginCode.browser_hash == digest(browser),
    ).with_for_update())


def create_code(db, request, response, invite):
    old = browser_code(db, request)
    if old and state_of(db, old) in {"pending", "awaiting", "confirmed"}:
        old.state, old.edit_pending = "cancelled", old.message_id is not None
    db.execute(delete(TelegramLoginCode).where(
        TelegramLoginCode.expires_at < now(db) - timedelta(days=1),
    ).execution_options(synchronize_session=False))
    raw, browser = token(), token()
    code = TelegramLoginCode(
        code_hash=digest(raw), browser_hash=digest(browser),
        expires_at=now(db) + timedelta(minutes=5),
        invite_hash=digest(invite) if invite else None,
    )
    db.add(code)
    db.commit()
    response.set_cookie(LOGIN_COOKIE, browser, max_age=600, path=COOKIE_PATH,
                        httponly=True, secure=settings.secure_cookies, samesite="lax")
    return {"url": f"https://t.me/{settings.telegram_bot_username}?start={raw}",
            "expires_at": as_utc(code.expires_at)}


def require_confirmed(db, request):
    code = browser_code(db, request)
    state = state_of(db, code) if code else "expired"
    if state != "confirmed":
        errors = {"denied": "access_denied", "cancelled": "login_cancelled"}
        raise Problem(403 if state == "denied" else 400, errors.get(state, "login_expired"))
    return code
