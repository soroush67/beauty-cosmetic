from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_provider
from app.core.config import settings
from app.models.user import User
from app.models.provider import Provider
from app.models.service import Service
from app.models.booking import Booking, BookingStatus, BookingType
from app.models.gift_card import GiftCard, GiftCardStatus
from app.schemas.booking import BookingCreate, BookingOut, BookingCancelRequest

router = APIRouter(prefix="/bookings", tags=["Bookings"])


async def _is_first_booking(consumer_id: int, provider_id: int, db: AsyncSession) -> bool:
    result = await db.execute(
        select(Booking).where(
            Booking.consumer_id == consumer_id,
            Booking.provider_id == provider_id,
            Booking.status != BookingStatus.CANCELLED_BY_CONSUMER,
            Booking.status != BookingStatus.CANCELLED_BY_PROVIDER,
        ).limit(1)
    )
    return result.scalar_one_or_none() is None


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
async def create_booking(
    body: BookingCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    # Load provider
    prov_result = await db.execute(select(Provider).where(Provider.id == body.provider_id))
    provider = prov_result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="ارائه‌دهنده یافت نشد")

    # Load service
    svc_result = await db.execute(
        select(Service).where(Service.id == body.service_id, Service.provider_id == body.provider_id, Service.is_active)
    )
    service = svc_result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="خدمت یافت نشد")

    # Validate at-home
    if body.booking_type == BookingType.AT_HOME and not service.at_home_available:
        raise HTTPException(status_code=400, detail="این خدمت در منزل ارائه نمی‌شود")

    # Calculate pricing
    service_price = service.price
    travel_fee = service.at_home_extra_fee if body.booking_type == BookingType.AT_HOME else 0.0
    gift_card_amount = 0.0
    gift_card = None

    if body.gift_card_code:
        gc_result = await db.execute(
            select(GiftCard).where(GiftCard.code == body.gift_card_code, GiftCard.status == GiftCardStatus.ACTIVE)
        )
        gift_card = gc_result.scalar_one_or_none()
        if gift_card:
            gift_card_amount = min(gift_card.remaining_balance, service_price + travel_fee)

    total = max(0.0, service_price + travel_fee - gift_card_amount)
    is_first = await _is_first_booking(user.id, body.provider_id, db)
    commission = total * settings.PLATFORM_COMMISSION_RATE if is_first else 0.0

    booking = Booking(
        consumer_id=user.id,
        provider_id=body.provider_id,
        service_id=body.service_id,
        staff_id=body.staff_id,
        scheduled_at=body.scheduled_at,
        duration_minutes=service.duration_minutes,
        booking_type=body.booking_type,
        service_price=service_price,
        travel_fee=travel_fee,
        gift_card_amount=gift_card_amount,
        total_amount=total,
        platform_commission=commission,
        is_first_booking=is_first,
        consumer_address=body.consumer_address,
        consumer_lat=body.consumer_lat,
        consumer_lng=body.consumer_lng,
        notes=body.notes,
        gift_card_id=gift_card.id if gift_card else None,
    )
    db.add(booking)

    if gift_card and gift_card_amount > 0:
        gift_card.remaining_balance -= gift_card_amount
        if gift_card.remaining_balance <= 0:
            gift_card.status = GiftCardStatus.REDEEMED

    provider.booking_count += 1
    await db.commit()
    await db.refresh(booking)
    return booking


@router.get("", response_model=List[BookingOut])
async def list_my_bookings(
    status_filter: Optional[str] = Query(None),
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    filters = [Booking.consumer_id == user.id]
    if status_filter:
        filters.append(Booking.status == status_filter)

    result = await db.execute(
        select(Booking).where(and_(*filters)).order_by(Booking.scheduled_at.desc())
    )
    return result.scalars().all()


@router.get("/provider", response_model=List[BookingOut])
async def list_provider_bookings(
    status_filter: Optional[str] = Query(None),
    user: User = Depends(require_provider),
    db: AsyncSession = Depends(get_db),
):
    prov = await db.execute(select(Provider).where(Provider.user_id == user.id))
    provider = prov.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="پروفایل ارائه‌دهنده یافت نشد")

    filters = [Booking.provider_id == provider.id]
    if status_filter:
        filters.append(Booking.status == status_filter)

    result = await db.execute(
        select(Booking).where(and_(*filters)).order_by(Booking.scheduled_at.desc())
    )
    return result.scalars().all()


@router.get("/{booking_id}", response_model=BookingOut)
async def get_booking(
    booking_id: int,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Booking).where(Booking.id == booking_id))
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="رزرو یافت نشد")
    if booking.consumer_id != user.id and user.role.value != "admin":
        raise HTTPException(status_code=403, detail="دسترسی ندارید")
    return booking


@router.post("/{booking_id}/confirm", response_model=BookingOut)
async def confirm_booking(
    booking_id: int,
    user: User = Depends(require_provider),
    db: AsyncSession = Depends(get_db),
):
    prov = await db.execute(select(Provider).where(Provider.user_id == user.id))
    provider = prov.scalar_one_or_none()

    result = await db.execute(
        select(Booking).where(Booking.id == booking_id, Booking.provider_id == provider.id)
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="رزرو یافت نشد")
    if booking.status != BookingStatus.PENDING:
        raise HTTPException(status_code=400, detail="رزرو قابل تأیید نیست")

    booking.status = BookingStatus.CONFIRMED
    booking.confirmed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(booking)
    return booking


@router.post("/{booking_id}/complete", response_model=BookingOut)
async def complete_booking(
    booking_id: int,
    user: User = Depends(require_provider),
    db: AsyncSession = Depends(get_db),
):
    prov = await db.execute(select(Provider).where(Provider.user_id == user.id))
    provider = prov.scalar_one_or_none()

    result = await db.execute(
        select(Booking).where(Booking.id == booking_id, Booking.provider_id == provider.id)
    )
    booking = result.scalar_one_or_none()
    if not booking or booking.status not in (BookingStatus.CONFIRMED, BookingStatus.IN_PROGRESS):
        raise HTTPException(status_code=400, detail="رزرو قابل تکمیل نیست")

    booking.status = BookingStatus.COMPLETED
    booking.completed_at = datetime.now(timezone.utc)
    provider.total_revenue += booking.total_amount
    provider.platform_commission_paid += booking.platform_commission
    booking.commission_paid = True
    await db.commit()
    await db.refresh(booking)
    return booking


@router.post("/{booking_id}/cancel", response_model=BookingOut)
async def cancel_booking(
    booking_id: int,
    body: BookingCancelRequest,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Booking).where(Booking.id == booking_id))
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=404, detail="رزرو یافت نشد")
    if booking.status not in (BookingStatus.PENDING, BookingStatus.CONFIRMED):
        raise HTTPException(status_code=400, detail="رزرو قابل لغو نیست")

    if booking.consumer_id == user.id:
        booking.status = BookingStatus.CANCELLED_BY_CONSUMER
    else:
        booking.status = BookingStatus.CANCELLED_BY_PROVIDER
    booking.cancellation_reason = body.reason
    await db.commit()
    await db.refresh(booking)
    return booking
