from datetime import timedelta

from sqlalchemy import select
from test_round import create_nomination, create_nominee
from widget_helpers import start_update

from awards.access import DENIAL
from awards.bot_notices import JOKES
from awards.bot_updates import record_updates
from awards.database import SessionFactory, now
from awards.models_access import BotMessage, BotNotice, TelegramAccess
from awards.models_telegram import TelegramContact


def messages():
    with SessionFactory() as db:
        return list(db.scalars(select(BotMessage).where(BotMessage.category != "welcome").order_by(BotMessage.id)))


def administrator():
    with SessionFactory.begin() as db:
        entry = db.scalar(select(TelegramAccess).where(TelegramAccess.is_admin.is_(True)).limit(1))
        entry.telegram_id = "999"
        db.add(TelegramContact(telegram_id="999", started_at=now(db)))


def test_private_outsider_gets_exact_denial_once_even_without_start():
    update = start_update(text="привет", **{"from": {"id": 1234567890123, "is_bot": False, "username": "outsider"}})
    with SessionFactory.begin() as db:
        record_updates(db, [update, start_update(2, **{"from": update["message"]["from"]})])
    assert [(m.chat_id, m.text) for m in messages()] == [("1234567890123", DENIAL)]


def test_forbidden_admin_notifies_user_and_bound_admin_once(participant):
    administrator()
    for _ in range(2):
        assert participant.get("/api/admin/access-check").status_code == 403
    queued = messages()
    assert len(queued) == 2 and queued[0].text in JOKES
    assert queued[0].chat_id == "participant"
    assert queued[1].chat_id == "999" and "вход в админку без прав" in queued[1].text
    with SessionFactory.begin() as db:
        db.get(BotNotice, "participant").next_at = now(db) - timedelta(seconds=1)
    assert participant.get("/api/admin/access-check").status_code == 403
    queued = messages()
    assert len(queued) == 3
    assert sum(m.category == "user" for m in queued) == 1
    assert sum(m.category == "admin" for m in queued) == 2


def test_invalid_ballot_notifies_but_valid_replace_does_not(organizer, participant):
    administrator()
    category = create_nomination(organizer, "Ёж")
    items = [create_nominee(organizer, category, title) for title in ("Один", "Два")]
    assert organizer.post("/api/admin/season/schedule").status_code == 200
    url = f"/api/nominations/{category}/vote"
    ballot = {"choices": [{"place": 1, "nominee_id": items[0]["id"]}]}
    assert participant.put(url, json=ballot).status_code == 200
    assert participant.put(url, json=ballot).status_code == 200
    assert not messages()
    ballot["choices"] *= 2
    assert participant.put(url, json=ballot).status_code == 422
    assert len(messages()) == 2 and "бюллетень" in messages()[1].text


def test_closed_vote_notifies(organizer, participant):
    administrator()
    category = create_nomination(organizer, "Ёж")
    for title in ("Один", "Два"):
        create_nominee(organizer, category, title)
    assert organizer.post("/api/admin/season/schedule").status_code == 200
    assert organizer.post("/api/admin/season/close").status_code == 200
    assert participant.put(f"/api/nominations/{category}/vote", json={"choices": []}).status_code == 409
    assert len(messages()) == 2 and "после закрытия" in messages()[1].text


def test_guest_forbidden_request_only_logs(visitor, caplog):
    assert visitor.put("/api/nominations/1/vote", json={"choices": []}).status_code == 401
    assert visitor.get("/api/admin/access-check").status_code == 401
    assert not messages()
    assert "Гость: admin_required" in caplog.text
