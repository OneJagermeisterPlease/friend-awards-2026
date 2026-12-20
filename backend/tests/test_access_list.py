import pytest
from sqlalchemy import select

from awards.access import DENIAL
from awards.access_seed import INITIAL_ACCESS
from awards.database import SessionFactory
from awards.models_access import TelegramAccess


def test_exact_seed_and_admins(organizer):
    entries = organizer.get("/api/admin/access").json()
    assert len(entries) == 22
    assert [(e["display_username"], e["is_admin"]) for e in entries] == list(INITIAL_ACCESS)
    assert entries[0]["display_username"] == "ISSSSSSSSSSA"
    assert sum(e["is_admin"] for e in entries) == 3
    assert all(e["telegram_id"] is None for e in entries)
    assert DENIAL == "Привет, я Еж Еблан, но меня админят не ебланы - тебе заходить сюда нельзя"


def test_admin_manages_access_and_preserves_binding(organizer, participant, visitor):
    assert visitor.get("/api/admin/access").status_code == 401
    assert participant.get("/api/admin/access").status_code == 403
    entry = organizer.post("/api/admin/access", json={"username": "@New_Person"}).json()
    duplicate = organizer.post("/api/admin/access", json={"username": "new_PERSON"})
    assert duplicate.status_code == 409
    url = f"/api/admin/access/{entry['id']}"
    assert organizer.patch(url, json={"is_admin": True}).json()["is_admin"]
    with SessionFactory.begin() as db:
        db.get(TelegramAccess, entry["id"]).telegram_id = "stable-id"
    assert organizer.delete(url).status_code == 204
    restored = organizer.post("/api/admin/access", json={"username": "new_person"}).json()
    assert restored["id"] == entry["id"] and restored["telegram_id"] == "stable-id"
    assert not restored["is_admin"]
    assert organizer.patch("/api/admin/access/999", json={"is_admin": True}).status_code == 404


@pytest.mark.parametrize("username", ["@", "русский", "has space", "bad/slash", "x" * 33])
def test_invalid_usernames(organizer, username):
    assert organizer.post("/api/admin/access", json={"username": username}).status_code == 422


def test_database_unique_binding(organizer):
    from sqlalchemy.exc import IntegrityError

    with SessionFactory.begin() as db:
        rows = list(db.scalars(select(TelegramAccess).limit(2)))
        rows[0].telegram_id = "123"
    with pytest.raises(IntegrityError), SessionFactory.begin() as db:
        rows = list(db.scalars(select(TelegramAccess).limit(2)))
        rows[1].telegram_id = "123"
