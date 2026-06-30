import enum
from typing import Optional
from sqlalchemy import Integer, String, Enum, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class LoyaltyEventType(str, enum.Enum):
    BOOKING_COMPLETED = "booking_completed"
    OFF_PEAK_BOOKING = "off_peak_booking"
    FIRST_BOOKING = "first_booking"
    REFERRAL = "referral"
    REDEEMED = "redeemed"
    ADMIN_ADJUSTMENT = "admin_adjustment"
    EXPIRED = "expired"


class LoyaltyPoint(Base, TimestampMixin):
    """Provider's loyalty program configuration."""
    __tablename__ = "loyalty_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id"), unique=True, nullable=False)
    points_per_booking: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    off_peak_bonus_points: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    redemption_rate: Mapped[int] = mapped_column(Integer, default=100, nullable=False)  # points per currency unit
    is_active: Mapped[bool] = mapped_column(Integer, default=True, nullable=False)


class LoyaltyTransaction(Base, TimestampMixin):
    """User loyalty points ledger."""
    __tablename__ = "loyalty_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    booking_id: Mapped[Optional[int]] = mapped_column(ForeignKey("bookings.id"), nullable=True)
    event_type: Mapped[LoyaltyEventType] = mapped_column(Enum(LoyaltyEventType), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="loyalty_transactions")

    __table_args__ = (Index("ix_loyalty_user", "user_id"),)
