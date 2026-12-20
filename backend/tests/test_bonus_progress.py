from bonus_helpers import setup_bonus
from conftest import make_client
from test_ranked_votes import choices


def test_empty_partial_all_and_removed_ballots(organizer, participant, visitor):
    assert visitor.get("/api/bonus").status_code == 401
    assert participant.get("/api/bonus").json() == {
        "eligible": False, "completed": 0, "total": 0, "video_url": None,
    }
    categories = setup_bonus(organizer, participant)
    assert participant.get("/api/bonus").json()["completed"] == 1
    url, full = categories[1]
    partial = {"choices": full["choices"][:2]}
    response = participant.put(url, json=partial)
    assert response.headers["X-Awards-Bonus-Earned"] == "false"
    assert not participant.get("/api/bonus").json()["eligible"]
    response = participant.put(url, json=full)
    assert response.headers["X-Awards-Bonus-Earned"] == "true"
    assert participant.get("/api/bonus").json() == {
        "eligible": True, "completed": 2, "total": 2, "video_url": None,
    }
    assert participant.put(url, json=full).headers["X-Awards-Bonus-Earned"] == "false"
    assert participant.put(url, json=choices()).status_code == 200
    assert not participant.get("/api/bonus").json()["eligible"]
    assert participant.put(url, json=full).headers["X-Awards-Bonus-Earned"] == "true"
    assert not organizer.get("/api/bonus").json()["eligible"]


def test_votes_of_another_person_do_not_unlock_bonus(organizer, participant, telegram_login):
    categories = setup_bonus(organizer, participant)
    second = make_client()
    assert telegram_login(second, "another") == "/nominations"
    url, full = categories[1]
    assert second.put(url, json=full).status_code == 200
    for client in (participant, second):
        result = client.get("/api/bonus").json()
        assert result["completed"] == 1 and not result["eligible"]
