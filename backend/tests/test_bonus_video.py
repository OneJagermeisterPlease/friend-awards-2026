import pytest
from bonus_helpers import clip, setup_bonus

from awards.settings import settings


@pytest.mark.parametrize("extension", ["mp4", "webm"])
def test_upload_gate_range_revoke_replace_delete(organizer, participant, visitor, extension):
    categories = setup_bonus(organizer, participant)
    files = {"file": (f"clip.{extension}", clip(extension), f"video/{extension}")}
    assert visitor.put("/api/admin/bonus", files=files).status_code == 401
    assert participant.put("/api/admin/bonus", files=files).status_code == 403
    uploaded = organizer.put("/api/admin/bonus", files=files)
    assert uploaded.status_code == 200 and uploaded.json()["size"] == len(clip(extension))
    assert organizer.get("/api/admin/bonus").json()["uploaded"]
    assert visitor.get("/api/bonus/video").status_code == 401
    assert participant.get("/api/bonus/video").status_code == 403
    url, full = categories[1]
    participant.put(url, json=full)
    video_url = participant.get("/api/bonus").json()["video_url"]
    key = video_url.split("v=")[1]
    for path in (video_url, "/api/media/" + key):
        assert visitor.get(path).status_code == 401
        response = participant.get(path, headers={"Range": "bytes=0-127"})
        assert response.status_code == 206 and len(response.content) == 128
        assert response.headers["cache-control"] == "private, no-store"
    assert visitor.get("/api/media-access/" + key).status_code == 401
    assert participant.get("/api/media-access/" + key).status_code == 204
    assert participant.put(url, json={"choices": []}).status_code == 200
    for path in (video_url, "/api/media/" + key, "/api/media-access/" + key):
        assert participant.get(path).status_code == 403
    participant.put(url, json=full)
    assert organizer.put("/api/admin/bonus", files=files).status_code == 200
    assert participant.get(video_url).status_code == 404
    assert organizer.delete("/api/admin/bonus").status_code == 204
    assert participant.get("/api/bonus/video").status_code == 404
    assert participant.get("/api/bonus").json()["video_url"] is None


def test_invalid_and_oversized_upload_keep_existing(organizer, monkeypatch):
    files = {"file": ("clip.mp4", clip(), "video/mp4")}
    assert organizer.put("/api/admin/bonus", files=files).status_code == 200
    before = organizer.get("/api/admin/bonus").json()
    for name, content in (("x.mov", clip()), ("x.mp4", b"fake"), ("x.webm", b"\x1aE\xdf\xa3bad")):
        assert organizer.put("/api/admin/bonus", files={"file": (name, content)}).status_code == 415
    monkeypatch.setattr(settings, "upload_limit", 100)
    assert organizer.put("/api/admin/bonus", files=files).status_code == 413
    assert organizer.get("/api/admin/bonus").json()["size"] == before["size"]


def test_accel_and_bucket_still_require_completion(organizer, participant, monkeypatch):
    categories = setup_bonus(organizer, participant)
    organizer.put("/api/admin/bonus", files={"file": ("clip.mp4", clip())})
    monkeypatch.setattr(settings, "media_accel_redirect", True)
    assert participant.get("/api/bonus/video").status_code == 403
    participant.put(categories[1][0], json=categories[1][1])
    response = participant.get("/api/bonus/video")
    assert response.headers["x-accel-redirect"].startswith("/_awards_media/")
    assert participant.post("/api/auth/logout").status_code == 204
    assert participant.get("/api/bonus/video").status_code == 401
