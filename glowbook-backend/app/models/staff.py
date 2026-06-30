from typing import Optional
from sqlalchemy import String, Float, Integer, Boolean, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class Staff(Base, TimestampMixin):
    __tablename__ = "staff"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(64), nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Commission rates
    service_commission_rate: Mapped[float] = mapped_column(Float, default=0.4, nullable=False)
    product_commission_rate: Mapped[float] = mapped_column(Float, default=0.1, nullable=False)

    # Stats
    total_revenue: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_commission: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    provider: Mapped["Provider"] = relationship("Provider", back_populates="staff")
    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="staff")
    commissions: Mapped[list["StaffCommission"]] = relationship("StaffCommission", back_populates="staff")

    __table_args__ = (Index("ix_staff_provider", "provider_id", "is_active"),)


class StaffCommission(Base, TimestampMixin):
    __tablename__ = "staff_commissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"), nullable=False)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), nullable=False)
    service_amount: Mapped[float] = mapped_column(Float, nullable=False)
    commission_amount: Mapped[float] = mapped_column(Float, nullable=False)
    commission_rate: Mapped[float] = mapped_column(Float, nullable=False)
    is_paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    staff: Mapped["Staff"] = relationship("Staff", back_populates="commissions")
