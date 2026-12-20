from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from test_round import create_nomination, create_nominee

from awards import routes_event_admin, routes_public, season
from awards.database import SessionFactory
from awards.models_event import Season

DEADLINE = datetime(2026, 12, 25, tzinfo=ZoneInfo("Europe/Moscow"))


def set_clock(monkeypatch, timestamp):
    for module in (season, routes_public, routes_event_admin):
        monkeypatch.setattr(module, "now", lambda _: timestamp)


def set_old_schedule(*, published=False):
    with SessionFactory.begin() as db:
        event = db.get(Season, 1)
        event.opens_at = DEADLINE - timedelta(days=2)
        event.closes_at = DEADLINE - timedelta(days=1)
        event.scheduled = True
        if published:
            event.published_at = event.closes_at


def test_live_counts_and_legacy_deadline_for_final_results(organizer, participant, monkeypatch):
    nomination = create_nomination(organizer, "Момент года")
    nominee = create_nominee(organizer, nomination, "Ёж")
    assert organizer.get("/api/admin/results").status_code == 409
    set_old_schedule()
    set_clock(monkeypatch, DEADLINE - timedelta(seconds=1))
    vote = f"/api/nominations/{nomination}/vote"
    payload = {"choices": [{"place": 1, "nominee_id": nominee["id"]}]}
    event = participant.get("/api/season").json()
    assert event["state"] == "voting"
    assert datetime.fromisoformat(event["closes_at"]) == DEADLINE
    assert participant.put(vote, json=payload).status_code == 200
    intermediate = organizer.get("/api/admin/results").json()[0]
    assert intermediate["totals"][0]["votes"] == 1
    assert intermediate["winners"] == []
    assert organizer.get("/api/results").json() == {"detail": "results_hidden"}
    assert organizer.post("/api/admin/season/publish").status_code == 409

    set_clock(monkeypatch, DEADLINE)
    assert participant.get("/api/season").json()["state"] == "closed"
    assert participant.put(vote, json=payload).status_code == 409
    assert organizer.get("/api/admin/results").json()[0]["totals"][0]["votes"] == 1
    assert organizer.get("/api/results").status_code == 200
    assert organizer.post("/api/admin/season/publish").json()["state"] == "published"
    assert organizer.get("/api/results").json()[0]["winners"][0]["id"] == nominee["id"]


def test_existing_final_results_become_public_after_deadline(organizer, participant, visitor, monkeypatch):
    set_old_schedule(published=True)
    set_clock(monkeypatch, DEADLINE - timedelta(seconds=1))
    assert participant.get("/api/season").json()["state"] == "closed"
    assert organizer.get("/api/results").status_code == 409
    assert organizer.post("/api/admin/season/publish").status_code == 409

    set_clock(monkeypatch, DEADLINE)
    assert participant.get("/api/season").json()["state"] == "published"
    assert organizer.get("/api/results").status_code == 200
    assert visitor.get("/api/results").status_code == 401
    assert participant.get("/api/results").status_code == 200
    assert visitor.get("/api/admin/results").status_code == 401
    assert participant.get("/api/admin/results").status_code == 403


def test_admin_can_schedule_later_but_cannot_shorten_the_embargo(organizer):
    schedule = {
        "title": "Проверка премии",
        "opens_at": (DEADLINE - timedelta(days=2)).isoformat(),
        "closes_at": (DEADLINE - timedelta(seconds=1)).isoformat(),
    }
    response = organizer.put("/api/admin/season", json=schedule)
    assert response.status_code == 422
    assert response.json() == {"detail": "close_before_results_date"}
    later = DEADLINE + timedelta(days=1)
    schedule["closes_at"] = later.isoformat()
    response = organizer.put("/api/admin/season", json=schedule)
    assert response.status_code == 200
    assert datetime.fromisoformat(response.json()["results_available_at"]) == later
