import logging
from datetime import timedelta
from ipaddress import ip_address

from sqlalchemy import case, delete

from .bot_notices import deny, violation
from .database import SessionFactory, now
from .identities import SESSION_COOKIE, TELEGRAM_ISSUER, resolve_user
from .models_access import RequestWindow
from .upsert import insert_for

logger = logging.getLogger(__name__)


def admit(request) -> bool:
    with SessionFactory.begin() as db:
        user = resolve_user(request.cookies.get(SESSION_COOKIE), db)
        request.state.actor = (user.subject, user.display_name) if (
            user and user.issuer == TELEGRAM_ISSUER
        ) else None
        actor = f"user:{user.id}" if user else f"guest:{guest_address(request)}"
        write = request.method in {"POST", "PUT", "PATCH", "DELETE"}
        limit = 40 if write else 240
        key = actor + (":write" if write else ":read")
        timestamp = now(db)
        expired = RequestWindow.started_at <= timestamp - timedelta(minutes=1)
        statement = insert_for(db, RequestWindow).values(
            key=key, started_at=timestamp, hits=1,
        ).on_conflict_do_update(index_elements=[RequestWindow.key], set_={
            "started_at": case((expired, timestamp), else_=RequestWindow.started_at),
            "hits": case((expired, 1), else_=RequestWindow.hits + 1),
        }).returning(RequestWindow.hits)
        hits = db.scalar(statement)
        # Окна не растут бесконечно при смене IP или удалении сессий.
        db.execute(delete(RequestWindow).where(
            RequestWindow.started_at < timestamp - timedelta(hours=1),
        ))
        return hits <= limit


def observe(request, status):
    problem = getattr(request.state, "problem", "")
    subject = getattr(request.state, "telegram_subject", None)
    path = request.url.path
    if problem == "access_denied" and subject:
        logger.warning("Отказ Telegram %s: access_denied", subject)
        with SessionFactory.begin() as db:
            deny(db, subject)
        return
    reason = None
    if status == 429:
        reason = "rate_limited"
    elif path.startswith("/api/admin/") and status in {401, 403}:
        reason = "admin_required"
    elif path.endswith("/vote"):
        if problem == "voting_closed":
            reason = "voting_closed"
        elif status in {401, 422}:
            reason = "ballot_rejected"
    if reason:
        actor = getattr(request.state, "actor", None)
        if actor:
            with SessionFactory.begin() as db:
                violation(db, *actor, reason)
        else:
            logger.warning("Гость: %s", reason)


def guest_address(request):
    address = request.client.host
    try:
        peer = ip_address(address)
        # Внешний nginx перезаписывает X-Real-IP, API слушает только внутренний интерфейс.
        if peer.is_private:
            return str(ip_address(request.headers.get("x-real-ip", address)))
    except ValueError:
        pass
    return address
