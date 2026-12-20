import sqlalchemy as sa
from alembic import op

revision = "0011_welcome_bonus"
down_revision = "0010_telegram_access"


def upgrade():
    op.add_column("session_tokens", sa.Column("greeting", sa.String(1000)))
    op.create_table(
        "welcome_receipts",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
    )
    op.create_table(
        "bonus_videos",
        sa.Column("season_id", sa.Integer(), sa.ForeignKey("seasons.id"), primary_key=True),
        sa.Column("key", sa.String(80), nullable=False, unique=True),
        sa.Column("size", sa.Integer(), nullable=False),
    )


def downgrade():
    op.drop_table("bonus_videos")
    op.drop_table("welcome_receipts")
    op.drop_column("session_tokens", "greeting")
