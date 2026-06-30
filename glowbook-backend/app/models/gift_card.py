import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, Boolean, DateTime, Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class GiftCardStatus(str, enum.Enum):
    ACTIVE = "active"
    REDEEMED = "redeemed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class GiftCard(Base, TimestampMixin):
    __tablename__ = "gift_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    purchaser_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    recipient_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    provider_id: Mapped[Optional[int]] = mapped_column(ForeignKey("providers.id"), nullable=True)

    initial_amount: Mapped[float] = mapped_column(Float, nullable=False)
    remaining_balance: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)

    status: Mapped[GiftCardStatus] = mapped_column(Enum(GiftCardStatus), default=GiftCardStatus.ACTIVE)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    redeemed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    redeemed_by_booking_id: Mapped[Optional[int]] = mapped_column(ForeignKey("bookings.id"), nullable=True)

    message: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    purchaser: Mapped["User"] = relationship("User", back_populates="gift_cards_purchased", foreign_keys=[purchaser_id])
    provider: Mapped[Optional["Provider"]] = relationship("Provider")

    __table_args__ = (Index("ix_gift_cards_status", "status"),)
