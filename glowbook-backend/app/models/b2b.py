import enum
from typing import Optional
from sqlalchemy import String, Float, Integer, Boolean, Enum, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class B2BType(str, enum.Enum):
    INTERNSHIP = "internship"
    CHAIR_RENTAL = "chair_rental"
    WORKSPACE_RENTAL = "workspace_rental"


class RentalType(str, enum.Enum):
    FIXED = "fixed"
    REVENUE_SHARE = "revenue_share"


class B2BListing(Base, TimestampMixin):
    __tablename__ = "b2b_listings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id", ondelete="CASCADE"), nullable=False)
    listing_type: Mapped[B2BType] = mapped_column(Enum(B2BType), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # For rental listings
    rental_type: Mapped[Optional[RentalType]] = mapped_column(Enum(RentalType), nullable=True)
    monthly_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    revenue_share_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # For internship
    positions_available: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    application_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    provider: Mapped["Provider"] = relationship("Provider", back_populates="b2b_listings")

    __table_args__ = (Index("ix_b2b_type_active", "listing_type", "is_active"),)
