import re
from pathlib import Path
from subprocess import TimeoutExpired, run
from tempfile import TemporaryDirectory

from imageio_ffmpeg import get_ffmpeg_exe

from .errors import Problem
from .uploads import upload_bytes


def prepare_bonus(file):
    extension = Path(file.filename or "").suffix.lower().lstrip(".")
    content = upload_bytes(file)
    valid = (extension == "mp4" and content[4:8] == b"ftyp") or (
        extension == "webm" and content.startswith(bytes.fromhex("1a45dfa3"))
    )
    if not valid:
        raise Problem(415, "bonus_video_invalid")
    with TemporaryDirectory(prefix="awards-bonus-") as directory:
        source = Path(directory) / f"video.{extension}"
        source.write_bytes(content)
        try:
            result = run([
                get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-protocol_whitelist", "file,pipe",
                "-threads", "2", "-i", str(source), "-map", "0:v:0", "-frames:v", "1",
                "-threads", "2", "-f", "null", "-",
            ], capture_output=True, timeout=20, check=False)
        except (OSError, TimeoutExpired) as error:
            raise Problem(422, "bonus_video_invalid") from error
    metadata = result.stderr.decode(errors="replace")
    codecs = r"h264" if extension == "mp4" else r"(?:vp8|vp9|av1)"
    audio = r"aac" if extension == "mp4" else r"(?:opus|vorbis)"
    if result.returncode or not re.search(rf"Video: {codecs}\b", metadata):
        raise Problem(415, "bonus_video_invalid")
    if "Audio:" in metadata and not re.search(rf"Audio: {audio}\b", metadata):
        raise Problem(415, "bonus_video_invalid")
    return content, extension
