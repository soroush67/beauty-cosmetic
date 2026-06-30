import enum
from typing import Optional, List
from sqlalchemy import String, Boolean, Float, Integer, Text, Enum, ForeignKey, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin


class ProviderStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class ServiceType(str, enum.Enum):
    IN_SALON = "in_salon"
    AT_HOME = "at_home"
    BOTH = "both"


class ProviderType(str, enum.Enum):
    CENTER = "center"
    FEMALE = "female"
    MALE = "male"

    @classmethod
    def _missing_(cls, value):
        for member in cls:
            if member.value == str(value).lower():
                return member
        return None


class Provider(Base, TimestampMixin):
    __tablename__ = "providers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    service_radius_km: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)

    service_type: Mapped[ServiceType] = mapped_column(Enum(ServiceType), default=ServiceType.IN_SALON)
    travel_fee_per_km: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    status: Mapped[ProviderStatus] = mapped_column(Enum(ProviderStatus), default=ProviderStatus.PENDING)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Provider type & licenses
    provider_type: Mapped[ProviderType] = mapped_column(
        Enum(ProviderType, values_callable=lambda obj: [e.value for e in obj]),
        default=ProviderType.FEMALE, nullable=False
    )
    has_cosmetology_license: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_business_permit: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Identity & certs
    id_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    id_document_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    certificate_urls: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    portfolio_urls: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    cover_image_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    # Stats (denormalized for performance)
    avg_rating: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    booking_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Commission tracking
    total_revenue: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    platform_commission_paid: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # Categories (JSON array of strings)
    categories: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="provider")
    services: Mapped[List["Service"]] = relationship("Service", back_populates="provider", cascade="all, delete-orphan")
    staff: Mapped[List["Staff"]] = relationship("Staff", back_populates="provider", cascade="all, delete-orphan")
    bookings: Mapped[List["Booking"]] = relationship("Booking", back_populates="provider", foreign_keys="[Booking.provider_id]")
    reviews: Mapped[List["Review"]] = relationship("Review", back_populates="provider")
    membership_plans: Mapped[List["MembershipPlan"]] = relationship("MembershipPlan", back_populates="provider")
    b2b_listings: Mapped[List["B2BListing"]] = relationship("B2BListing", back_populates="provider")

    __table_args__ = (
        Index("ix_providers_city_status", "city", "status"),
        Index("ix_providers_location", "latitude", "longitude"),
    )

    def __repr__(self) -> str:
        return f"<Provider {self.business_name}>"
