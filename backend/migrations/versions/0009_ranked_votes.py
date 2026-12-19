import sqlalchemy as sa
from alembic import op

revision = "0009_ranked_votes"
down_revision = "0008_telegram_bot"


def upgrade():
    op.add_column("seasons", sa.Column("closed_at", sa.DateTime(timezone=True)))
    op.add_column("votes", sa.Column("place", sa.Integer, nullable=False, server_default="1"))
    op.drop_constraint("votes_pkey", "votes", type_="primary")
    op.create_primary_key("votes_pkey", "votes", ["user_id", "nomination_id", "place"])
    op.create_unique_constraint("uq_vote_nominee", "votes", ["user_id", "nomination_id", "nominee_id"])
    op.create_check_constraint("ck_vote_place", "votes", "place BETWEEN 1 AND 3")


def downgrade():
    # Never discard second/third places silently when returning to the single-vote schema.
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM votes WHERE place <> 1")):
        raise RuntimeError("Ranked ballots exist; restore the saved database for full rollback")
    op.drop_constraint("ck_vote_place", "votes", type_="check")
    op.drop_constraint("uq_vote_nominee", "votes", type_="unique")
    op.drop_constraint("votes_pkey", "votes", type_="primary")
    op.create_primary_key("votes_pkey", "votes", ["user_id", "nomination_id"])
    op.drop_column("votes", "place")
    op.drop_column("seasons", "closed_at")
