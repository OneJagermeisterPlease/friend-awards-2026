from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from sqlalchemy import text

from . import (
    routes_access_admin,
    routes_bonus,
    routes_bonus_music,
    routes_event_admin,
    routes_frames_admin,
    routes_invites,
    routes_login,
    routes_nominations_admin,
    routes_nominees_admin,
    routes_public,
    routes_session,
    routes_suggestions,
    routes_voting_admin,
    routes_widget,
)
from .database import Database
from .errors import Problem
from .lifespan import lifespan
from .middleware import api_safety

app = FastAPI(title="Культ ежа еблана Awards", docs_url=None, redoc_url=None, lifespan=lifespan)
app.middleware("http")(api_safety)


@app.exception_handler(Problem)
async def problem_response(request: Request, error: Problem):
    request.state.problem = error.detail
    return await http_exception_handler(request, error)

for module in (
    routes_access_admin,
    routes_bonus,
    routes_bonus_music,
    routes_session,
    routes_login,
    routes_public,
    routes_event_admin,
    routes_frames_admin,
    routes_invites,
    routes_nominations_admin,
    routes_nominees_admin,
    routes_suggestions,
    routes_widget,
    routes_voting_admin,
):
    app.include_router(module.router)


@app.get("/api/health")
def health(db: Database):
    db.execute(text("SELECT 1"))
    return {"ok": True}
