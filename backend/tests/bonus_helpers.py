from functools import lru_cache
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from imageio_ffmpeg import get_ffmpeg_exe
from test_ranked_votes import choices
from test_round import create_nomination, create_nominee


def setup_bonus(organizer, participant):
    categories = []
    for n in range(2):
        category = create_nomination(organizer, f"Бонус {n}")
        ids = [create_nominee(organizer, category, f"Друг {n}-{i}")["id"] for i in range(3)]
        categories.append((f"/api/nominations/{category}/vote", choices(*ids)))
    assert organizer.post("/api/admin/season/schedule").status_code == 200
    assert participant.put(categories[0][0], json=categories[0][1]).status_code == 200
    return categories


@lru_cache
def clip(extension="mp4"):
    with TemporaryDirectory() as directory:
        target = Path(directory) / f"clip.{extension}"
        run([get_ffmpeg_exe(), "-nostdin", "-v", "error", "-f", "lavfi", "-i",
             "color=c=blue:s=64x64:r=10", "-f", "lavfi", "-i", "sine=frequency=440",
             "-t", "1", "-c:v", "libx264" if extension == "mp4" else "libvpx-vp9",
             "-threads", "2", "-c:a", "aac" if extension == "mp4" else "libopus",
             str(target)], check=True, capture_output=True)
        return target.read_bytes()
