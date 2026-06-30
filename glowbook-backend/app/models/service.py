from typing import Optional
from sqlalchemy import String, Float, Integer, Boolean, Text, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class Service(Base, TimestampMixin):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    at_home_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    at_home_extra_fee: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Commission
    staff_commission_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Relationships
    provider: Mapped["Provider"] = relationship("Provider", back_populates="services")
    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="service")

    __table_args__ = (
        Index("ix_services_provider_active", "provider_id", "is_active"),
        Index("ix_services_category", "category"),
    )

    def __repr__(self) -> str:
        return f"<Service {self.name}>"
