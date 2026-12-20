import re
from functools import cached_property
from uuid import uuid4

import boto3
from botocore.config import Config
from fastapi.responses import FileResponse, Response

from .bucket_media import serve_bucket
from .errors import Problem
from .settings import settings

TYPES = {"webp": "image/webp", "mp4": "video/mp4", "webm": "video/webm", "mp3": "audio/mpeg"}
MEDIA_KEY = re.compile(r"[a-f0-9]{32}\.(" + "|".join(TYPES) + r")")


class MediaStore:
    @cached_property
    def client(self):
        return boto3.client(
            "s3",
            endpoint_url=settings.storage_endpoint or None,
            region_name=settings.storage_region,
            config=Config(signature_version="s3v4"),
        )

    def save(self, data: bytes, extension: str) -> str:
        key = f"{uuid4().hex}.{extension}"
        if settings.storage_bucket:
            self.client.put_object(
                Bucket=settings.storage_bucket,
                Key=key,
                Body=data,
                ContentType=TYPES[extension],
                CacheControl="private, no-store",
            )
        else:
            settings.storage_dir.mkdir(parents=True, exist_ok=True)
            scratch = settings.storage_dir / f"{key}.tmp"
            try:
                scratch.write_bytes(data)
                scratch.replace(settings.storage_dir / key)
            finally:
                scratch.unlink(missing_ok=True)
        return key

    def delete(self, key: str) -> None:
        if settings.storage_bucket:
            self.client.delete_object(Bucket=settings.storage_bucket, Key=key)
        else:
            (settings.storage_dir / key).unlink(missing_ok=True)

    def serve(self, key: str, range_header: str | None = None):
        if not MEDIA_KEY.fullmatch(key):
            raise Problem(404, "not_found")
        content_type = TYPES[key.rsplit(".", 1)[1]]
        if settings.storage_bucket:
            return serve_bucket(self.client, key, content_type, range_header)
        path = settings.storage_dir / key
        if not path.is_file():
            raise Problem(404, "not_found")
        if settings.media_accel_redirect:
            return Response(headers={
                "X-Accel-Redirect": f"/_awards_media/{key}",
                "Cache-Control": "private, no-store",
            })
        return FileResponse(
            path, media_type=content_type, headers={"Cache-Control": "private, no-store"}
        )


storage = MediaStore()
