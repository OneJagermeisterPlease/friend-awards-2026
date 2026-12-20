from botocore.exceptions import ClientError
from fastapi.responses import StreamingResponse

from .errors import Problem
from .settings import settings


def serve_bucket(client, key, content_type, range_header):
    params = {"Bucket": settings.storage_bucket, "Key": key}
    if range_header:
        params["Range"] = range_header
    try:
        result = client.get_object(**params)
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code")
        raise Problem(416 if code == "InvalidRange" else 404, "not_found") from None
    body = result["Body"]

    def chunks():
        try:
            yield from body.iter_chunks(chunk_size=256 * 1024)
        finally:
            body.close()

    headers = {"Cache-Control": "private, no-store", "Accept-Ranges": "bytes"}
    for field, header in (("ContentLength", "Content-Length"), ("ContentRange", "Content-Range")):
        if field in result:
            headers[header] = str(result[field])
    return StreamingResponse(chunks(), media_type=content_type, headers=headers,
                             status_code=206 if "ContentRange" in result else 200)
