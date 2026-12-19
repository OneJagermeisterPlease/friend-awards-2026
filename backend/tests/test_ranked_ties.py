from test_ranked_votes import choices, setup


def test_points_then_first_places_then_shared_place(organizer, participant, visitor, telegram_login):
    category, ids = setup(organizer)
    url = f"/api/nominations/{category}/vote"
    assert participant.put(url, json=choices(ids[0], ids[1], ids[2])).status_code == 200
    telegram_login(visitor, "second")
    assert visitor.put(url, json=choices(ids[2], ids[1], ids[0])).status_code == 200
    current = organizer.get("/api/admin/results").json()[0]["totals"]
    assert [(n["id"], n["points"], n["first_places"]) for n in current[:3]] == [
        (ids[0], 4, 1), (ids[2], 4, 1), (ids[1], 4, 0),
    ]
    assert organizer.post("/api/admin/season/close").status_code == 200
    podium = visitor.get("/api/results").json()[0]["podium"]
    assert [(n["id"], n["rank"]) for n in podium] == [(ids[0], 1), (ids[2], 1), (ids[1], 3)]
