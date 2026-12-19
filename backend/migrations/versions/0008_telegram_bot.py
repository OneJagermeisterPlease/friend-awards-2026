"""Допуск пользователей бота и сохранение позиции long polling."""

import sqlalchemy as sa
from alembic import op

revision = "0008_telegram_bot"
down_revision = "0007_bonus_playlist"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "telegram_contacts",
        sa.Column("telegram_id", sa.String(160), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "telegram_poll_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("next_update", sa.BigInteger(), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True)),
    )
    op.execute("INSERT INTO telegram_poll_state (id, next_update) VALUES (1, 0)")
    op.create_table(
        "telegram_receipts",
        sa.Column("signature", sa.String(64), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_telegram_receipts_expires_at", "telegram_receipts", ["expires_at"])


def downgrade():
    op.drop_table("telegram_receipts")
    op.drop_table("telegram_poll_state")
    op.drop_table("telegram_contacts")
