"""Список допуска, очередь уведомлений и постоянные лимиты запросов."""

import sqlalchemy as sa
from alembic import op

revision = "0010_telegram_access"
down_revision = "0009_ranked_votes"
branch_labels = None
depends_on = None

# Историческое начальное заполнение не зависит от последующих изменений списка.
SEED = (
    ("ISSSSSSSSSSA", True), ("alyonado", False), ("lyasper", False),
    ("TaruninAA", False), ("endlessnotenough", False), ("gutsy51", False),
    ("rmnvd_luvsu", False), ("etoyaqq", False), ("Sony_Erikson26", False),
    ("VovaGota", False), ("olexandriy", False), ("sqysqy", False),
    ("potatomaniac", False), ("mordakotta", False), ("ilikeeatmeet", True),
    ("kekcik51", False), ("krgllvva", False), ("sminsider", False),
    ("i3tik", False), ("oahweih", False), ("polinatroo", False),
    ("OneJagermeisterPlease", True),
)


def upgrade():
    access = op.create_table(
        "telegram_access",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(32), nullable=False, unique=True),
        sa.Column("display_username", sa.String(32), nullable=False),
        sa.Column("telegram_id", sa.String(160), unique=True),
        sa.Column("is_admin", sa.Boolean(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
    )
    op.bulk_insert(access, [dict(username=name.lower(), display_username=name,
                               is_admin=admin, enabled=True) for name, admin in SEED])
    op.create_table(
        "bot_notices", sa.Column("telegram_id", sa.String(160), primary_key=True),
        sa.Column("next_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "bot_messages", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("chat_id", sa.String(160), nullable=False),
        sa.Column("text", sa.String(1000), nullable=False),
        sa.Column("category", sa.String(8), nullable=False, server_default="user"),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
    )
    op.create_index("ix_bot_messages_available_at", "bot_messages", ["available_at"])
    op.create_table(
        "request_windows", sa.Column("key", sa.String(200), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hits", sa.Integer(), nullable=False),
    )
    with op.batch_alter_table("telegram_contacts") as table:
        table.alter_column("started_at", existing_type=sa.DateTime(timezone=True), nullable=True)


def downgrade():
    op.execute("DELETE FROM telegram_contacts WHERE started_at IS NULL")
    with op.batch_alter_table("telegram_contacts") as table:
        table.alter_column("started_at", existing_type=sa.DateTime(timezone=True), nullable=False)
    for name in ("request_windows", "bot_messages", "bot_notices", "telegram_access"):
        op.drop_table(name)
