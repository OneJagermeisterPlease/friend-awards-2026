import re
from datetime import timedelta
from hmac import compare_digest
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import delete

from .crypto import digest, token
from .database import Database, now
from .enrollment import enter_identity
from .errors import Problem
from .identities import SESSION_COOKIE, TELEGRAM_ISSUER
from .models_auth import LoginAttempt
from .session_cookie import issue_session
from .settings import settings
from .telegram import authorization_url, exchange_identity

router = APIRouter(prefix="/api/auth/telegram")
STATE_COOKIE = "awards_login"


@router.get("")
def begin(
    db: Database,
    next: Annotated[str, Query(max_length=280)] = "/nominations",
    invite: Annotated[str, Query(max_length=100)] = "",
):
    if settings.telegram_widget_configured:
        return RedirectResponse("/login?" + urlencode({"next": next, "invite": invite}), 303)
    if not settings.telegram_configured:
        raise Problem(503, "telegram_unavailable")
    destination = next if re.fullmatch(r"/(?:nominations(?:/[0-9]+)?)?", next) else "/nominations"
    state, verifier = token(), token()
    timestamp = now(db)
    db.execute(delete(LoginAttempt).where(LoginAttempt.expires_at <= timestamp))
    db.add(
        LoginAttempt(
            state_hash=digest(state),
            verifier=verifier,
            destination=destination,
            invite_hash=digest(invite) if invite else None,
            expires_at=timestamp + timedelta(minutes=10),
        )
    )
    db.commit()
    response = RedirectResponse(authorization_url(state, verifier), status_code=303)
    response.set_cookie(
        STATE_COOKIE,
        state,
        max_age=600,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/api/auth/telegram",
    )
    return response


@router.get("/callback")
def callback(
    request: Request,
    db: Database,
    state: Annotated[str, Query(max_length=100)] = "",
    code: Annotated[str, Query(max_length=4096)] = "",
):
    try:
        if not state or not compare_digest(
            state.encode(), request.cookies.get(STATE_COOKIE, "").encode()
        ):
            raise Problem(400, "login_expired")
        attempt = db.execute(
            delete(LoginAttempt)
            .where(LoginAttempt.state_hash == digest(state), LoginAttempt.expires_at > now(db))
            .returning(LoginAttempt.verifier, LoginAttempt.destination, LoginAttempt.invite_hash)
        ).one_or_none()
        db.commit()
        if attempt is None or not code or not settings.telegram_configured:
            raise Problem(400, "login_expired")
        subject, name, username = exchange_identity(code, attempt.verifier)
        request.state.telegram_subject = subject
        user = enter_identity(db, TELEGRAM_ISSUER, subject, name, attempt.invite_hash, username)
        response = RedirectResponse(attempt.destination, status_code=303)
        issue_session(db, response, user, request.cookies.get(SESSION_COOKIE))
    except Problem as error:
        request.state.problem = error.detail
        db.rollback()
        response = RedirectResponse(f"/login?error={error.detail}", status_code=303)
    response.delete_cookie(STATE_COOKIE, path="/api/auth/telegram", secure=settings.secure_cookies)
    return response
