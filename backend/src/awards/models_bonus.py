from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class WelcomeReceipt(Base):
    __tablename__ = "welcome_receipts"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)


class BonusVideo(Base):
    __tablename__ = "bonus_videos"

    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"), primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True)
    size: Mapped[int] = mapped_column()
