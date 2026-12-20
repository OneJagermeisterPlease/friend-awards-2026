from hmac import compare_digest

from fastapi import APIRouter, Request, Response
from sqlalchemy import delete

from .crypto import digest
from .database import Database
from .enrollment import enter_identity
from .errors import Problem
from .identities import ADMIN_ISSUER, SESSION_COOKIE, OptionalUser, user_view
from .models_auth import LoginSession
from .schemas import AdminLogin
from .session_cookie import issue_session
from .settings import settings

router = APIRouter(prefix="/api")


@router.get("/session")
def session(user: OptionalUser):
    result = {"user": user_view(user) if user else None}
    if getattr(user, "welcome", None):
        result["welcome"] = user.welcome
    return result


@router.post("/auth/admin")
def admin_login(payload: AdminLogin, request: Request, response: Response, db: Database):
    configured = settings.admin_token.get_secret_value()
    if not configured:
        raise Problem(503, "admin_login_unavailable")
    subject = digest(configured)
    if not compare_digest(subject, digest(payload.token.get_secret_value())):
        raise Problem(401, "admin_token_invalid")
    user = enter_identity(db, ADMIN_ISSUER, subject, "Организатор", None)
    issue_session(db, response, user, request.cookies.get(SESSION_COOKIE))
    return {"user": user_view(user)}


@router.post("/auth/logout", status_code=204)
def logout(request: Request, db: Database):
    raw = request.cookies.get(SESSION_COOKIE)
    if raw:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(raw)))
        db.commit()
    response = Response(status_code=204)
    response.delete_cookie(
        SESSION_COOKIE, secure=settings.secure_cookies, httponly=True, samesite="lax"
    )
    return response
