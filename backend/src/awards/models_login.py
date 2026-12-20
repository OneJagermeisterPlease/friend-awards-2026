from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class TelegramLoginCode(Base):
    __tablename__ = "telegram_login_codes"

    code_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    browser_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    state: Mapped[str] = mapped_column(String(16), default="pending")
    telegram_id: Mapped[str | None] = mapped_column(String(160))
    username: Mapped[str | None] = mapped_column(String(32))
    first_name: Mapped[str | None] = mapped_column(String(120))
    message_id: Mapped[int | None] = mapped_column(BigInteger)
    edit_pending: Mapped[bool] = mapped_column(default=False)
    invite_hash: Mapped[str | None] = mapped_column(String(64))
