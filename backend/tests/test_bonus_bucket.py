from io import BytesIO

from bonus_helpers import clip, setup_bonus

from awards.settings import settings
from awards.storage import storage


def test_bonus_bucket_checks_votes_before_reading_and_keeps_range(
    organizer, participant, visitor, monkeypatch,
):
    categories = setup_bonus(organizer, participant)
    assert organizer.put("/api/admin/bonus", files={"file": ("clip.mp4", clip())}).status_code == 200
    calls = []

    class Body(BytesIO):
        def iter_chunks(self, chunk_size):
            yield self.read(chunk_size)

    class Bucket:
        def get_object(self, **params):
            calls.append(params)
            return {"Body": Body(b"clip"), "ContentLength": 4, "ContentRange": "bytes 0-3/8"}

    monkeypatch.setattr(settings, "storage_bucket", "private-fixture")
    monkeypatch.setattr(storage, "client", Bucket())
    assert visitor.get("/api/bonus/video").status_code == 401
    assert participant.get("/api/bonus/video").status_code == 403
    assert calls == []
    participant.put(categories[1][0], json=categories[1][1])
    response = participant.get("/api/bonus/video", headers={"Range": "bytes=0-3"})
    assert response.status_code == 206 and response.content == b"clip"
    assert response.headers["content-range"] == "bytes 0-3/8"
    assert "location" not in response.headers and calls[0]["Range"] == "bytes=0-3"
