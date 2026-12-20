import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from .request_policy import admit, observe
from .settings import settings


async def api_safety(request: Request, call_next):
    if not request.url.path.startswith("/api/"):
        return await call_next(request)
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        if request.headers.get("origin") != settings.site_url:
            return respond(403, "invalid_origin")
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        length = request.headers.get("content-length", "")
        if not length.isascii() or not length.isdecimal() or len(length) > 12:
            return respond(411, "length_required")
        if int(length) > settings.upload_limit + 65536:
            return respond(413, "file_too_large")
    if request.url.path != "/api/health" and not await run_in_threadpool(admit, request):
        response = respond(429, "rate_limited")
        response.headers["Retry-After"] = "60"
    else:
        response = await call_next(request)
    try:
        await run_in_threadpool(observe, request, response.status_code)
    except SQLAlchemyError:
        logging.getLogger(__name__).warning("Не удалось записать событие ограничения запроса")
    response.headers.setdefault("Cache-Control", "private, no-store")
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def respond(status: int, code: str) -> JSONResponse:
    return JSONResponse({"detail": code}, status_code=status)
