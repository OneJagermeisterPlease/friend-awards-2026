from sqlalchemy import select

from awards.access_seed import INITIAL_ACCESS
from awards.database import SessionFactory
from awards.models_access import TelegramAccess


def seed_access(db):
    for name, admin in INITIAL_ACCESS:
        db.add(TelegramAccess(username=name.lower(), display_username=name, is_admin=admin))


def allow(subject):
    username = "fixture_" + subject.replace("-", "_")[:20]
    with SessionFactory.begin() as db:
        if not db.scalar(select(TelegramAccess).where(TelegramAccess.username == username)):
            db.add(TelegramAccess(username=username, display_username=username))
    return username
