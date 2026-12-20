from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from test_round import create_nomination, create_nominee

from awards.database import SessionFactory, now
from awards.models_auth import User
from awards.models_event import Vote


def setup(organizer):
    category = create_nomination(organizer, "Пьедестал ежа")
    nominees = [create_nominee(organizer, category, f"Друг {i}")["id"] for i in range(4)]
    assert organizer.post("/api/admin/season/schedule").status_code == 200
    return category, nominees


def choices(*ids):
    return {"choices": [{"place": i, "nominee_id": n} for i, n in enumerate(ids, 1)]}


def test_rank_reorder_replace_remove_and_close(organizer, participant, visitor):
    category, ids = setup(organizer)
    url = f"/api/nominations/{category}/vote"
    assert visitor.put(url, json=choices(*ids[:3])).status_code == 401
    assert organizer.put(url, json=choices(*ids[:3])).status_code == 403
    for ballot in (ids[:3], [ids[2], ids[0], ids[3]], ids[1:2], []):
        response = participant.put(url, json=choices(*ballot))
        assert response.status_code == 200
        assert response.json() == choices(*ballot)
        assert participant.get("/api/nominations").json()[0]["ballot"] == choices(*ballot)["choices"]
    assert participant.put(url, json=choices(*ids[:3])).status_code == 200
    assert visitor.get("/api/results").status_code == 401
    assert participant.get("/api/admin/results").status_code == 403
    assert visitor.post("/api/admin/season/close").status_code == 401
    assert participant.post("/api/admin/season/close").status_code == 403
    current = organizer.get("/api/admin/results").json()[0]
    assert [n["points"] for n in current["totals"]] == [3, 2, 1, 0]
    assert current["podium"] == []
    closed = organizer.post("/api/admin/season/close")
    assert closed.status_code == 200 and closed.json()["state"] == "closed"
    assert organizer.post("/api/admin/season/close").status_code == 200
    assert visitor.get("/api/results").status_code == 401
    podium = participant.get("/api/results").json()[0]["podium"]
    assert [(n["rank"], n["points"], n["first_places"]) for n in podium] == [(1, 3, 1), (2, 2, 0), (3, 1, 0)]
    for payload in (choices(), choices(*ids[:3])):
        assert participant.put(url, json=payload).status_code == 409
    assert organizer.post("/api/admin/season/publish").json()["state"] == "published"


@pytest.mark.parametrize("payload", [
    {"choices": [{"place": 0, "nominee_id": 1}]},
    {"choices": [{"place": 4, "nominee_id": 1}]},
    {"choices": [{"place": 1, "nominee_id": 1}, {"place": 1, "nominee_id": 2}]},
    {"choices": [{"place": 1, "nominee_id": 1}, {"place": 2, "nominee_id": 1}]},
    {"choices": [{"place": i, "nominee_id": i} for i in range(1, 5)]},
    {"nominee_id": 1}, {"choices": [{"place": True, "nominee_id": 1}]},
])
def test_bad_ballots_do_not_replace_saved_vote(organizer, participant, payload):
    category, ids = setup(organizer)
    url = f"/api/nominations/{category}/vote"
    assert participant.put(url, json=choices(ids[0])).status_code == 200
    assert participant.put(url, json=payload).status_code == 422
    assert participant.get("/api/nominations").json()[0]["ballot"] == choices(ids[0])["choices"]


def test_atomic_parallel_ballots_and_database_constraints(organizer, participant):
    category, ids = setup(organizer)
    url = f"/api/nominations/{category}/vote"
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(lambda ns: participant.put(url, json=choices(*ns)).status_code,
                             [ids[:3], ids[1:]])) == [200, 200]
    with SessionFactory() as db:
        assert db.scalar(select(func.count()).select_from(Vote)) == 3
        user_id = db.scalar(select(User.id).where(User.subject == "participant"))
        saved = list(db.scalars(select(Vote).where(Vote.user_id == user_id)))
        for rank, nominee in ((saved[0].place, ids[0]), (4, ids[0]), (3, saved[0].nominee_id)):
            db.add(Vote(user_id=user_id, nomination_id=category, place=rank,
                        nominee_id=nominee, updated_at=now(db)))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
        saved[1].nominee_id = saved[0].nominee_id
        with pytest.raises(IntegrityError):
            db.commit()
