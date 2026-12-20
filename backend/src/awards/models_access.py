from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class TelegramAccess(Base):
    __tablename__ = "telegram_access"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True)
    display_username: Mapped[str] = mapped_column(String(32))
    telegram_id: Mapped[str | None] = mapped_column(String(160), unique=True)
    is_admin: Mapped[bool] = mapped_column(default=False)
    enabled: Mapped[bool] = mapped_column(default=True)


class BotNotice(Base):
    __tablename__ = "bot_notices"

    telegram_id: Mapped[str] = mapped_column(String(160), primary_key=True)
    next_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BotMessage(Base):
    __tablename__ = "bot_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[str] = mapped_column(String(160))
    text: Mapped[str] = mapped_column(String(1000))
    category: Mapped[str] = mapped_column(String(8), default="user", server_default="user")
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    attempts: Mapped[int] = mapped_column(default=0)


class RequestWindow(Base):
    __tablename__ = "request_windows"

    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    hits: Mapped[int] = mapped_column()
