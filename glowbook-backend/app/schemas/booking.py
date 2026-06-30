from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator
from app.models.booking import BookingStatus, BookingType


class BookingCreate(BaseModel):
    provider_id: int
    service_id: int
    staff_id: Optional[int] = None
    scheduled_at: datetime
    booking_type: BookingType = BookingType.IN_SALON
    consumer_address: Optional[str] = None
    consumer_lat: Optional[float] = None
    consumer_lng: Optional[float] = None
    gift_card_code: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("scheduled_at")
    @classmethod
    def must_be_future(cls, v: datetime) -> datetime:
        from datetime import timezone
        if v <= datetime.now(timezone.utc):
            raise ValueError("زمان رزرو باید در آینده باشد")
        return v


class BookingOut(BaseModel):
    id: int
    consumer_id: int
    provider_id: int
    service_id: int
    staff_id: Optional[int]
    scheduled_at: datetime
    duration_minutes: int
    booking_type: BookingType
    status: BookingStatus
    service_price: float
    travel_fee: float
    discount_amount: float
    gift_card_amount: float
    total_amount: float
    platform_commission: float
    is_first_booking: bool
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class BookingCancelRequest(BaseModel):
    reason: Optional[str] = None
