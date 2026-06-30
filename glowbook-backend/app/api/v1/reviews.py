from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_provider
from app.models.user import User
from app.models.provider import Provider
from app.models.booking import Booking, BookingStatus
from app.models.review import Review
from app.schemas.review import ReviewCreate, ReviewOut, ReviewReplyRequest

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
async def create_review(
    body: ReviewCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    # Verify the booking belongs to this user and is completed
    b_result = await db.execute(
        select(Booking).where(
            Booking.id == body.booking_id,
            Booking.consumer_id == user.id,
            Booking.status == BookingStatus.COMPLETED,
        )
    )
    booking = b_result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=403, detail="فقط پس از تکمیل رزرو می‌توانید نظر بدهید")

    # Check duplicate review
    dup = await db.execute(select(Review).where(Review.booking_id == body.booking_id))
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="قبلاً برای این رزرو نظر داده‌اید")

    review = Review(
        booking_id=body.booking_id,
        provider_id=booking.provider_id,
        author_id=user.id,
        **body.model_dump(exclude={"booking_id"}),
    )
    db.add(review)

    # Update provider average rating
    prov_result = await db.execute(select(Provider).where(Provider.id == booking.provider_id))
    provider = prov_result.scalar_one()
    provider.review_count += 1
    # Recalculate average (simple approach)
    old_total = provider.avg_rating * (provider.review_count - 1)
    provider.avg_rating = (old_total + body.rating) / provider.review_count

    await db.commit()
    await db.refresh(review)
    return review


@router.get("/provider/{provider_id}", response_model=List[ReviewOut])
async def get_provider_reviews(provider_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Review)
        .where(Review.provider_id == provider_id, Review.is_visible == True)
        .order_by(Review.created_at.desc())
        .limit(50)
    )
    return result.scalars().all()


@router.post("/{review_id}/reply", response_model=ReviewOut)
async def reply_to_review(
    review_id: int,
    body: ReviewReplyRequest,
    user: User = Depends(require_provider),
    db: AsyncSession = Depends(get_db),
):
    prov_result = await db.execute(select(Provider).where(Provider.user_id == user.id))
    provider = prov_result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="پروفایل ارائه‌دهنده یافت نشد")

    r_result = await db.execute(
        select(Review).where(Review.id == review_id, Review.provider_id == provider.id)
    )
    review = r_result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=404, detail="نظر یافت نشد")

    review.provider_reply = body.reply
    await db.commit()
    await db.refresh(review)
    return review
