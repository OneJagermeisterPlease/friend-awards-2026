from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Season(Base):
    __tablename__ = "seasons"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closes_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    timezone: Mapped[str] = mapped_column(String(80), default="Europe/Moscow")
    scheduled: Mapped[bool] = mapped_column(default=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BonusTrack(Base):
    __tablename__ = "bonus_tracks"

    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"), index=True)
    key: Mapped[str] = mapped_column(String(80), unique=True)
    title: Mapped[str] = mapped_column(String(100))


class Nomination(Base):
    __tablename__ = "nominations"

    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"), index=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    icon_subject: Mapped[str] = mapped_column(String(200), default="")
    position: Mapped[int] = mapped_column(default=0)
    icon_key: Mapped[str | None] = mapped_column(String(80), index=True)
    generated_icon_key: Mapped[str | None] = mapped_column(String(80), index=True)
    icon_status: Mapped[str] = mapped_column(String(20), default="queued")
    icon_job_id: Mapped[str | None] = mapped_column(String(32))
    frame_style: Mapped[str] = mapped_column(String(12), server_default="aqua")
    frame_motion: Mapped[bool] = mapped_column(server_default=true())


class Nominee(Base):
    __tablename__ = "nominees"
    __table_args__ = (UniqueConstraint("nomination_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nomination_id: Mapped[int] = mapped_column(ForeignKey("nominations.id"), index=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    position: Mapped[int] = mapped_column(default=0)
    kind: Mapped[str] = mapped_column(String(8))
    media_key: Mapped[str] = mapped_column(String(80), index=True)
    poster_key: Mapped[str | None] = mapped_column(String(80), index=True)


class Vote(Base):
    __tablename__ = "votes"
    __table_args__ = (
        UniqueConstraint("user_id", "nomination_id", "nominee_id", name="uq_vote_nominee"),
        CheckConstraint("place BETWEEN 1 AND 3", name="ck_vote_place"),
        ForeignKeyConstraint(
            ["nomination_id", "nominee_id"], ["nominees.nomination_id", "nominees.id"]
        ),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    nomination_id: Mapped[int] = mapped_column(primary_key=True)
    place: Mapped[int] = mapped_column(primary_key=True, default=1, server_default="1")
    nominee_id: Mapped[int] = mapped_column(index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
