from io import BytesIO
from wave import open as wave_open

ADMIN_MUSIC = "/api/admin/music"
BONUS_TRACK = "/api/music/bonus"
ADMIN_TRACKS = f"{ADMIN_MUSIC}/tracks"
BONUS_PLAYLIST = f"{BONUS_TRACK}/playlist"


def wav_sample() -> bytes:
    file = BytesIO()
    with wave_open(file, "wb") as track:
        track.setnchannels(1)
        track.setsampwidth(2)
        track.setframerate(8000)
        track.writeframes(b"\x00\x00" * 8000)
    return file.getvalue()


def test_organizer_replaces_track_and_guests_can_play_it(organizer, participant, visitor):
    assert organizer.get(ADMIN_MUSIC).json() is None
    assert visitor.get(BONUS_TRACK).status_code == 404
    assert participant.get(ADMIN_MUSIC).status_code == 403
    assert participant.delete(ADMIN_MUSIC).status_code == 403

    files = {"file": ("sample.wav", wav_sample(), "audio/wav")}
    assert participant.put(ADMIN_MUSIC, data={"title": "Проверка"}, files=files).status_code == 403

    response = organizer.put(ADMIN_MUSIC, data={"title": "  Первая запись  "}, files=files)
    assert response.status_code == 200
    first = response.json()
    assert first["title"] == "Первая запись"
    assert organizer.get(ADMIN_MUSIC).json() == first

    partial = visitor.get(BONUS_TRACK, headers={"Range": "bytes=0-127"})
    assert partial.status_code == 206
    assert partial.headers["content-type"] == "audio/mpeg"
    assert len(partial.content) == 128

    invalid = organizer.put(
        ADMIN_MUSIC, data={"title": "Чужой формат"}, files={"file": ("x.mp3", b"not audio")}
    )
    assert invalid.status_code == 415
    assert organizer.get(ADMIN_MUSIC).json() == first

    replacement = organizer.put(ADMIN_MUSIC, data={"title": "Вторая запись"}, files=files).json()
    assert replacement["title"] == "Вторая запись"
    assert replacement["version"] != first["version"]
    assert visitor.get(BONUS_TRACK, params={"v": first["version"]}).status_code == 404
    assert visitor.get(BONUS_TRACK, params={"v": replacement["version"]}).status_code == 200

    assert organizer.delete(ADMIN_MUSIC).status_code == 204
    assert organizer.get(ADMIN_MUSIC).json() is None
    assert visitor.get(BONUS_TRACK).status_code == 404


def test_secret_playlist_keeps_each_upload_and_removes_only_selected_track(
    organizer, participant, visitor
):
    files = {"file": ("sample.wav", wav_sample(), "audio/wav")}
    assert visitor.get(BONUS_PLAYLIST).json() == []
    assert participant.get(ADMIN_TRACKS).status_code == 403
    assert participant.post(ADMIN_TRACKS, data={"title": "Проверка"}, files=files).status_code == 403

    playlist = []
    for title in ("Первая запись", "Вторая запись"):
        response = organizer.post(ADMIN_TRACKS, data={"title": title}, files=files)
        assert response.status_code == 201
        assert response.json()["title"] == title
        playlist.append(response.json())

    assert organizer.get(ADMIN_TRACKS).json() == playlist
    assert visitor.get(BONUS_PLAYLIST).json() == playlist
    for track in playlist:
        assert visitor.get(BONUS_TRACK, params={"v": track["version"]}).status_code == 200

    first, second = playlist
    path = f"{ADMIN_TRACKS}/{first['version']}"
    assert participant.delete(path).status_code == 403
    assert organizer.delete(path).status_code == 204
    assert visitor.get(BONUS_PLAYLIST).json() == [second]
    assert visitor.get(BONUS_TRACK, params={"v": first["version"]}).status_code == 404
    assert visitor.get(BONUS_TRACK, params={"v": second["version"]}).status_code == 200


def test_accel_authorization_keeps_bonus_music_public(organizer, visitor, monkeypatch):
    from awards.database import SessionFactory
    from awards.models_event import BonusTrack
    from awards.settings import settings

    key = "c" * 32 + ".mp3"
    with SessionFactory.begin() as db:
        db.add(BonusTrack(season_id=1, key=key, title="Праздничная музыка"))
    (settings.storage_dir / key).parent.mkdir(parents=True, exist_ok=True)
    (settings.storage_dir / key).write_bytes(b"music")
    monkeypatch.setattr(settings, "media_accel_redirect", True)
    assert visitor.get("/api/media-access/" + key).status_code == 204
    assert visitor.get("/api/music/bonus").headers["x-accel-redirect"].endswith(key)
