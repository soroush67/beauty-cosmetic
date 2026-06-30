import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, DateTime, Enum, ForeignKey, Text, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED_BY_CONSUMER = "cancelled_by_consumer"
    CANCELLED_BY_PROVIDER = "cancelled_by_provider"
    NO_SHOW = "no_show"


class BookingType(str, enum.Enum):
    IN_SALON = "in_salon"
    AT_HOME = "at_home"


class Booking(Base, TimestampMixin):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    consumer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id"), nullable=False)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"), nullable=False)
    staff_id: Mapped[Optional[int]] = mapped_column(ForeignKey("staff.id"), nullable=True)

    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    booking_type: Mapped[BookingType] = mapped_column(Enum(BookingType), default=BookingType.IN_SALON)
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), default=BookingStatus.PENDING)

    # Pricing snapshot at booking time
    service_price: Mapped[float] = mapped_column(Float, nullable=False)
    travel_fee: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    gift_card_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)

    # Commission
    platform_commission: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_first_booking: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    commission_paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Location (for at-home)
    consumer_address: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    consumer_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    consumer_lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Payment
    payment_method: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    payment_reference: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Gift card
    gift_card_id: Mapped[Optional[int]] = mapped_column(ForeignKey("gift_cards.id"), nullable=True)

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    consumer: Mapped["User"] = relationship("User", back_populates="bookings", foreign_keys=[consumer_id])
    provider: Mapped["Provider"] = relationship("Provider", back_populates="bookings", foreign_keys=[provider_id])
    service: Mapped["Service"] = relationship("Service", back_populates="bookings")
    staff: Mapped[Optional["Staff"]] = relationship("Staff", back_populates="bookings")
    review: Mapped[Optional["Review"]] = relationship("Review", back_populates="booking", uselist=False)
    gift_card: Mapped[Optional["GiftCard"]] = relationship("GiftCard", foreign_keys=[gift_card_id])

    __table_args__ = (
        Index("ix_bookings_consumer", "consumer_id"),
        Index("ix_bookings_provider_status", "provider_id", "status"),
        Index("ix_bookings_scheduled", "scheduled_at"),
    )

    def __repr__(self) -> str:
        return f"<Booking #{self.id} {self.status}>"
