from datetime import UTC, datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class VinRecord(Base):
    __tablename__ = "vin_records"
    __table_args__ = (UniqueConstraint("vin", "chat_id", name="uq_vin_chat"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vin: Mapped[str] = mapped_column(String(17), nullable=False, index=True)
    brand: Mapped[Optional[str]] = mapped_column(String(100))
    model: Mapped[Optional[str]] = mapped_column(String(100))
    year: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[Optional[str]] = mapped_column(String(500))
    status_date: Mapped[Optional[str]] = mapped_column(String(50))
    last_updated: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)

    @property
    def display_name(self) -> str:
        parts = [p for p in [self.brand, self.model] if p]
        name = " ".join(parts) if parts else self.vin
        if self.year:
            name += f" ({self.year})"
        return name


class BotSettings(Base):
    __tablename__ = "bot_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    morning_hour: Mapped[int] = mapped_column(Integer, default=8)
    evening_hour: Mapped[int] = mapped_column(Integer, default=20)
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
