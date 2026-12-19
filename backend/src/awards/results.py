from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .catalog import catalog
from .models_event import Vote


def results(db: Session, *, final: bool, include_counts: bool, top_only: bool = False) -> list[dict]:
    totals = dict(db.execute(select(Vote.nominee_id, func.count()).group_by(Vote.nominee_id)).all())
    outcome = []
    for nomination in catalog(db, user_id=None):
        nominees = nomination["nominees"]
        ordered = sorted(nominees, key=lambda n: -totals.get(n["id"], 0))
        podium, previous, rank = [], None, 0
        for position, nominee in enumerate(ordered, 1):
            count = totals.get(nominee["id"], 0)
            if count != previous:
                rank = position
            previous = count
            if final and count and rank <= 3:
                podium.append(nominee | {"votes": count, "rank": rank})
        winners = [entry for entry in podium if entry["rank"] == 1]
        summary = {k: nomination[k] for k in ("id", "title", "icon_url")} | {
            "winners": winners, "podium": podium
        }
        if include_counts:
            summary["totals"] = [
                {"id": n["id"], "title": n["title"], "votes": totals.get(n["id"], 0)}
                for n in (podium if top_only else ordered)
            ]
        outcome.append(summary)
    return outcome
