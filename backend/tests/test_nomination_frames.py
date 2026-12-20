from test_round import create_nomination, create_nominee


def test_organizer_can_change_a_nomination_frame_during_voting(organizer, participant, visitor):
    nomination_id = create_nomination(organizer, "Мем года")
    endpoint = f"/api/admin/nominations/{nomination_id}/frame"
    preview = organizer.get("/api/nominations").json()[0]
    assert preview["frame"] == {"style": "aqua", "follows_cursor": True}

    frame = {"style": "mint", "follows_cursor": False}
    assert visitor.put(endpoint, json=frame).status_code == 401
    assert participant.put(endpoint, json=frame).status_code == 403
    assert organizer.put(endpoint, json={**frame, "style": "blue"}).status_code == 422
    assert organizer.put(endpoint, json={**frame, "follows_cursor": 1}).status_code == 422
    assert organizer.put("/api/admin/nominations/99999/frame", json=frame).status_code == 404

    first = create_nominee(organizer, nomination_id, "Мем с ежом")
    second = create_nominee(organizer, nomination_id, "Мем с котом")
    assert organizer.post("/api/admin/season/schedule").is_success
    assert organizer.put(endpoint, json=frame).status_code == 204

    public = visitor.get("/api/nominations").json()[0]
    assert public["frame"] == frame
    assert public["title"] == "Мем года"
    assert public["nominees"] == []
    assert participant.get("/api/nominations").json()[0]["nominees"] == [first, second]
    assert organizer.get("/api/admin/overview").json()["nominations"][0]["frame"] == frame
