from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from .catalog import catalog
from .models_event import Vote


def results(db: Session, *, final: bool, include_counts: bool, top_only: bool = False) -> list[dict]:
    counts = db.execute(select(
        Vote.nominee_id, func.sum(4 - Vote.place),
        func.sum(case((Vote.place == 1, 1), else_=0)), func.count(),
    ).group_by(Vote.nominee_id)).all()
    totals = {nominee: {"points": points, "first_places": first, "votes": votes}
              for nominee, points, first, votes in counts}
    empty = {"points": 0, "first_places": 0, "votes": 0}
    outcome = []
    for nomination in catalog(db, user_id=None):
        ordered = sorted(
            [n | totals.get(n["id"], empty) for n in nomination["nominees"]],
            key=lambda n: (-n["points"], -n["first_places"], n["id"]),
        )
        podium, previous, rank = [], None, 0
        for position, nominee in enumerate(ordered, 1):
            score = (nominee["points"], nominee["first_places"])
            if score != previous:
                rank = position
            previous = score
            if final and nominee["points"] and rank <= 3:
                podium.append(nominee | {"rank": rank})
        summary = {k: nomination[k] for k in ("id", "title", "icon_url")} | {
            "winners": [n for n in podium if n["rank"] == 1], "podium": podium,
        }
        if include_counts:
            summary["totals"] = [
                {k: n[k] for k in ("id", "title", "points", "first_places", "votes")}
                for n in (podium if top_only else ordered)
            ]
        outcome.append(summary)
    return outcome
