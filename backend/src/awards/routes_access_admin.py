from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from .access import entry_view, normalize_username
from .database import Database
from .errors import Problem
from .identities import Admin
from .models_access import TelegramAccess
from .season import lock_season

router = APIRouter(prefix="/api/admin")


class AccessDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=64)
    is_admin: bool = False


class AccessRole(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_admin: bool


@router.get("/access-check")
def check_access(_: Admin):
    return {"ok": True}


@router.get("/access")
def entries(_: Admin, db: Database):
    return [entry_view(row) for row in db.scalars(
        select(TelegramAccess).where(TelegramAccess.enabled.is_(True)).order_by(TelegramAccess.id)
    )]


@router.post("/access", status_code=201)
def add(payload: AccessDetails, _: Admin, db: Database):
    lock_season(db)
    key = normalize_username(payload.username)
    entry = db.scalar(select(TelegramAccess).where(TelegramAccess.username == key))
    if entry is not None and entry.enabled:
        raise Problem(409, "username_exists")
    if entry is None:
        entry = TelegramAccess(username=key, display_username=payload.username.strip().lstrip("@"))
        db.add(entry)
    # Возврат удалённой записи сохраняет прежний id Telegram.
    entry.enabled, entry.is_admin = True, payload.is_admin
    db.commit()
    return entry_view(entry)


@router.patch("/access/{entry_id}")
def role(entry_id: int, payload: AccessRole, _: Admin, db: Database):
    lock_season(db)
    entry = get_entry(db, entry_id)
    entry.is_admin = payload.is_admin
    db.commit()
    return entry_view(entry)


@router.delete("/access/{entry_id}", status_code=204)
def remove(entry_id: int, _: Admin, db: Database):
    lock_season(db)
    get_entry(db, entry_id).enabled = False
    db.commit()


def get_entry(db, entry_id):
    entry = db.get(TelegramAccess, entry_id)
    if entry is None or not entry.enabled:
        raise Problem(404, "access_missing")
    return entry
