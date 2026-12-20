from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class TelegramContact(Base):
    __tablename__ = "telegram_contacts"

    telegram_id: Mapped[str] = mapped_column(String(160), primary_key=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TelegramPollState(Base):
    __tablename__ = "telegram_poll_state"

    id: Mapped[int] = mapped_column(primary_key=True)
    next_update: Mapped[int] = mapped_column(BigInteger, default=0)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TelegramReceipt(Base):
    __tablename__ = "telegram_receipts"

    signature: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
