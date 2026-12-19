from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .database import as_utc, now
from .errors import Problem
from .models_event import Nomination, Nominee, Season
from .settings import settings

SEASON_ID = 1
RESULTS_AVAILABLE_FROM = datetime(2026, 12, 24, 21, tzinfo=UTC)


def get_season(db: Session) -> Season:
    season = db.get(Season, SEASON_ID, populate_existing=True)
    if season is None:
        raise Problem(503, "season_missing")
    return season


def lock_season(db: Session) -> Season:
    db.execute(update(Season).where(Season.id == SEASON_ID).values(id=Season.id))
    return get_season(db)


def results_available_at(season: Season) -> datetime:
    return as_utc(season.closed_at) if season.closed_at else max(
        RESULTS_AVAILABLE_FROM, as_utc(season.closes_at)
    )


def voting_closes_at(season: Season) -> datetime:
    if season.closed_at:
        return as_utc(season.closed_at)
    if season.published_at:
        return as_utc(season.closes_at)
    return results_available_at(season)


def phase(season: Season, timestamp: datetime) -> str:
    if season.published_at:
        return "published" if timestamp >= results_available_at(season) else "closed"
    if season.closed_at:
        return "closed"
    if not season.scheduled:
        return "draft"
    if timestamp < as_utc(season.opens_at):
        return "scheduled"
    return "closed" if timestamp >= voting_closes_at(season) else "voting"


def can_finalize_results(season: Season, timestamp: datetime) -> bool:
    return timestamp >= results_available_at(season) and (
        season.scheduled or season.published_at is not None
    )


def editable(db: Session) -> Season:
    season = lock_season(db)
    if season.scheduled:
        raise Problem(409, "event_locked")
    return season


def ensure_can_schedule(db: Session, season: Season) -> None:
    if voting_closes_at(season) <= now(db):
        raise Problem(409, "close_in_past")
    counts = db.scalars(
        select(func.count(Nominee.id))
        .select_from(Nomination)
        .outerjoin(Nominee)
        .where(Nomination.season_id == season.id)
        .group_by(Nomination.id)
    ).all()
    if not counts or min(counts) < 2:
        raise Problem(409, "nominees_required")


def season_view(db: Session, season: Season) -> dict:
    timestamp = now(db)
    return {
        "title": season.title,
        "opens_at": as_utc(season.opens_at),
        "closes_at": voting_closes_at(season),
        "results_available_at": results_available_at(season),
        "timezone": season.timezone,
        "state": phase(season, timestamp),
        "server_time": timestamp,
        "telegram": settings.telegram_widget_configured or settings.telegram_configured,
        "telegram_bot_username": settings.telegram_bot_username,
    }
