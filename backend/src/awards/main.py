from fastapi import FastAPI
from sqlalchemy import text

from . import (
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
    routes_widget,
    routes_voting_admin,
)
from .database import Database
from .lifespan import lifespan
from .middleware import api_safety

app = FastAPI(title="Культ ежа еблана Awards", docs_url=None, redoc_url=None, lifespan=lifespan)
app.middleware("http")(api_safety)

for module in (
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
