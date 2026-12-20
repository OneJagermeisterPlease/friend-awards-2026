from io import BytesIO

from test_round import create_nomination, create_nominee

from awards.settings import settings
from awards.storage import storage


def test_private_bucket_never_returns_an_unauthenticated_link(organizer, participant, visitor, monkeypatch):
    category = create_nomination(organizer, "Фото")
    item = create_nominee(organizer, category, "Друг")
    calls = []

    class Body(BytesIO):
        def iter_chunks(self, chunk_size):
            yield self.read(chunk_size)

    class Bucket:
        def get_object(self, **params):
            calls.append(params)
            return {"Body": Body(b"test"), "ContentLength": 4, "ContentRange": "bytes 0-3/8"}

    monkeypatch.setattr(settings, "storage_bucket", "private-fixture")
    monkeypatch.setattr(storage, "client", Bucket())
    denied = visitor.get(item["media_url"])
    assert denied.status_code == 401 and not calls
    response = participant.get(item["media_url"], headers={"Range": "bytes=0-3"})
    assert response.status_code == 206 and response.content == b"test"
    assert response.headers["content-range"] == "bytes 0-3/8"
    assert "location" not in response.headers and calls[0]["Range"] == "bytes=0-3"
