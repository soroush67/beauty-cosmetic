from typing import Optional
from sqlalchemy import Integer, Float, Text, ForeignKey, Boolean, String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class Review(Base, TimestampMixin):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), unique=True, nullable=False)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id"), nullable=False)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    rating: Mapped[float] = mapped_column(Float, nullable=False)
    quality_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cleanliness_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    professionalism_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    value_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    flag_reason: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)

    # Provider response
    provider_reply: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    booking: Mapped["Booking"] = relationship("Booking", back_populates="review")
    provider: Mapped["Provider"] = relationship("Provider", back_populates="reviews")
    author: Mapped["User"] = relationship("User", back_populates="reviews")

    __table_args__ = (
        Index("ix_reviews_provider_visible", "provider_id", "is_visible"),
    )
