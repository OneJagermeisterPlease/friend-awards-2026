from datetime import timedelta

from test_round import create_nomination, create_nominee

from awards import season
from awards.database import SessionFactory, now
from awards.models_event import Season


def test_tied_winners_and_private_counts(
    organizer, participant, visitor, telegram_login, monkeypatch
):
    nomination = create_nomination(organizer, "Два победителя")
    nominees = [create_nominee(organizer, nomination, title) for title in ("Первый", "Второй")]
    assert organizer.post("/api/admin/season/schedule").status_code == 200
    vote = f"/api/nominations/{nomination}/vote"
    assert telegram_login(visitor, "second-participant") == "/nominations"
    for client, nominee in zip((visitor, participant), nominees, strict=True):
        assert client.put(vote, json={"choices": [{"place": 1, "nominee_id": nominee["id"]}]}).status_code == 200
    assert organizer.post("/api/admin/season/publish").status_code == 409
    with SessionFactory.begin() as db:
        closed_at = now(db) - timedelta(seconds=1)
        db.get(Season, 1).closes_at = closed_at
    monkeypatch.setattr(season, "RESULTS_AVAILABLE_FROM", closed_at)
    assert organizer.post("/api/admin/season/publish").status_code == 200
    assert participant.get("/api/admin/results").status_code == 403
    result = organizer.get("/api/admin/results").json()[0]
    assert [winner["id"] for winner in result["winners"]] == [nominee["id"] for nominee in nominees]
