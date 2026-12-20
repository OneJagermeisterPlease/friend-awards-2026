from awards.settings import settings
from awards.worker import process


def test_accel_keeps_nomination_icons_public(organizer, visitor, icon_provider, monkeypatch):
    nomination = organizer.post("/api/admin/nominations", json={"title": "Ёж года"}).json()
    assert process()
    overview = organizer.get("/api/admin/overview").json()["nominations"][0]
    url = overview["icon_url"]
    monkeypatch.setattr(settings, "media_accel_redirect", True)
    response = organizer.get(url)
    assert response.status_code == 200
    assert response.content == b""
    assert response.headers["x-accel-redirect"] == url.replace("/api/media/", "/_awards_media/")
    assert response.headers["cache-control"] == "private, no-store"
    assert visitor.get(url).status_code == 200
    assert "x-accel-redirect" in visitor.get(url).headers
    missing = organizer.get("/api/media/" + "0" * 32 + ".webp")
    assert missing.status_code == 404
    assert nomination["id"] == overview["id"]
