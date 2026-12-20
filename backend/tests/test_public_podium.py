from datetime import timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from test_round import create_nomination, create_nominee

from awards import season
from awards.database import SessionFactory, now
from awards.models_auth import User
from awards.models_event import Season, Vote


def test_vote_in_every_nomination_change_and_public_top_three(
    organizer, participant, visitor, monkeypatch
):
    categories = [create_nomination(organizer, title) for title in ("Ёж", "Мем")]
    options = [[create_nominee(organizer, category, f"Друг {i}") for i in range(5)]
               for category in categories]
    assert organizer.post("/api/admin/season/schedule").status_code == 200
    for category, nominees in zip(categories, options, strict=True):
        url = f"/api/nominations/{category}/vote"
        for nominee in nominees[:2]:
            assert participant.put(url, json={"choices": [{"place": 1, "nominee_id": nominee["id"]}]}).status_code == 200
    with SessionFactory.begin() as db:
        assert db.scalar(select(func.count()).select_from(Vote)) == 2
        voter = db.scalar(select(User).where(User.subject == "participant"))
        existing = db.get(Vote, (voter.id, categories[0], 1))
        assert existing.nominee_id == options[0][1]["id"]
        for index, count in enumerate([5, 2, 3, 1, 0]):
            for n in range(count):
                user = User(issuer="fixture", subject=f"{index}-{n}", display_name="Тест")
                db.add(user)
                db.flush()
                db.add(Vote(user_id=user.id, nomination_id=categories[1],
                            nominee_id=options[1][index]["id"], updated_at=now(db)))
    assert visitor.get("/api/results").status_code == 401
    assert organizer.get("/api/admin/results").status_code == 200
    with SessionFactory.begin() as db:
        closed = now(db) - timedelta(seconds=1)
        db.get(Season, 1).closes_at = closed
    monkeypatch.setattr(season, "RESULTS_AVAILABLE_FROM", closed)
    assert visitor.get("/api/results").status_code == 401
    result = participant.get("/api/results")
    assert result.status_code == 200
    podium = result.json()[1]["podium"]
    assert [(entry["rank"], entry["votes"]) for entry in podium] == [(1, 5), (2, 3), (2, 3)]
    assert len(result.json()[1]["totals"]) == 3
    assert participant.put(f"/api/nominations/{categories[0]}/vote",
                           json={"choices": [{"place": 1, "nominee_id": options[0][0]["id"]}]}).status_code == 409
    with SessionFactory() as db:
        db.add(Vote(user_id=voter.id, nomination_id=categories[0],
                    nominee_id=options[0][0]["id"], updated_at=now(db)))
        with pytest.raises(IntegrityError):
            db.commit()
