from datetime import datetime, timezone, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.models.user import User, UserRole
from app.models.provider import Provider, ProviderStatus
from app.models.booking import Booking, BookingStatus
from app.models.review import Review
from app.models.audit_log import AuditLog
from app.models.membership import UserMembership, MembershipStatus
from app.schemas.admin import DashboardStats, ProviderVerifyRequest, AdminReviewAction
from app.schemas.user import UserOut, AdminUserUpdate
from app.schemas.provider import ProviderOut

router = APIRouter(prefix="/admin", tags=["Admin API"])


@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    total_users = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    total_providers = (await db.execute(select(func.count()).select_from(Provider))).scalar_one()
    pending = (await db.execute(
        select(func.count()).select_from(Provider).where(Provider.status == ProviderStatus.PENDING)
    )).scalar_one()
    total_bookings = (await db.execute(select(func.count()).select_from(Booking))).scalar_one()
    completed = (await db.execute(
        select(func.count()).select_from(Booking).where(Booking.status == BookingStatus.COMPLETED)
    )).scalar_one()
    revenue = (await db.execute(
        select(func.coalesce(func.sum(Booking.total_amount), 0))
        .where(Booking.status == BookingStatus.COMPLETED)
    )).scalar_one()
    commission = (await db.execute(
        select(func.coalesce(func.sum(Booking.platform_commission), 0))
        .where(Booking.commission_paid == True)
    )).scalar_one()
    active_memberships = (await db.execute(
        select(func.count()).select_from(UserMembership)
        .where(UserMembership.status == MembershipStatus.ACTIVE)
    )).scalar_one()
    flagged_reviews = (await db.execute(
        select(func.count()).select_from(Review).where(Review.is_flagged == True)
    )).scalar_one()
    new_users_today = (await db.execute(
        select(func.count()).select_from(User).where(User.created_at >= today)
    )).scalar_one()
    bookings_today = (await db.execute(
        select(func.count()).select_from(Booking).where(Booking.created_at >= today)
    )).scalar_one()
    revenue_today = (await db.execute(
        select(func.coalesce(func.sum(Booking.total_amount), 0))
        .where(Booking.status == BookingStatus.COMPLETED, Booking.completed_at >= today)
    )).scalar_one()

    return DashboardStats(
        total_users=total_users,
        total_providers=total_providers,
        pending_verifications=pending,
        total_bookings=total_bookings,
        completed_bookings=completed,
        total_revenue=float(revenue),
        platform_commission=float(commission),
        active_memberships=active_memberships,
        reviews_flagged=flagged_reviews,
        new_users_today=new_users_today,
        bookings_today=bookings_today,
        revenue_today=float(revenue_today),
    )


@router.get("/users", response_model=List[UserOut])
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(50, le=200),
    role: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    if role:
        filters.append(User.role == role)
    if q:
        filters.append(User.email.ilike(f"%{q}%"))

    result = await db.execute(
        select(User).where(and_(*filters) if filters else True)
        .order_by(User.created_at.desc())
        .offset((page - 1) * size).limit(size)
    )
    return result.scalars().all()


@router.put("/users/{user_id}", response_model=UserOut)
async def update_user(
    user_id: int,
    body: AdminUserUpdate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)

    db.add(AuditLog(actor_id=admin.id, actor_email=admin.email, action="admin_user_update", resource_type="user", resource_id=str(user_id)))
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/providers/pending", response_model=List[ProviderOut])
async def pending_providers(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Provider).where(Provider.status == ProviderStatus.PENDING).order_by(Provider.created_at)
    )
    return result.scalars().all()


@router.post("/providers/{provider_id}/verify", response_model=ProviderOut)
async def verify_provider(
    provider_id: int,
    body: ProviderVerifyRequest,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Provider).where(Provider.id == provider_id))
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="ارائه‌دهنده یافت نشد")

    provider.status = ProviderStatus.VERIFIED if body.approved else ProviderStatus.REJECTED
    provider.rejection_reason = body.rejection_reason
    if body.approved:
        provider.id_verified = True

    db.add(AuditLog(
        actor_id=admin.id, actor_email=admin.email,
        action="provider_verified" if body.approved else "provider_rejected",
        resource_type="provider", resource_id=str(provider_id),
    ))
    await db.commit()
    await db.refresh(provider)
    return provider


@router.get("/reviews/flagged")
async def flagged_reviews(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Review).where(Review.is_flagged == True).order_by(Review.created_at.desc()))
    return result.scalars().all()


@router.post("/reviews/{review_id}/action")
async def review_action(
    review_id: int,
    body: AdminReviewAction,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Review).where(Review.id == review_id))
    review = result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=404, detail="نظر یافت نشد")

    if body.action == "hide":
        review.is_visible = False
    elif body.action == "show":
        review.is_visible = True
        review.is_flagged = False
    elif body.action == "flag":
        review.is_flagged = True
        review.flag_reason = body.reason

    db.add(AuditLog(
        actor_id=admin.id, actor_email=admin.email,
        action=f"review_{body.action}", resource_type="review", resource_id=str(review_id),
    ))
    await db.commit()
    return {"status": "ok"}


@router.get("/audit-logs")
async def audit_logs(
    page: int = Query(1, ge=1),
    size: int = Query(50, le=200),
    action: Optional[str] = Query(None),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    if action:
        filters.append(AuditLog.action.ilike(f"%{action}%"))

    result = await db.execute(
        select(AuditLog).where(and_(*filters) if filters else True)
        .order_by(AuditLog.created_at.desc())
        .offset((page - 1) * size).limit(size)
    )
    return result.scalars().all()


@router.get("/revenue/report")
async def revenue_report(
    days: int = Query(30, ge=1, le=365),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(
        select(
            func.date_trunc("day", Booking.completed_at).label("day"),
            func.count().label("bookings"),
            func.sum(Booking.total_amount).label("revenue"),
            func.sum(Booking.platform_commission).label("commission"),
        )
        .where(Booking.status == BookingStatus.COMPLETED, Booking.completed_at >= since)
        .group_by("day").order_by("day")
    )
    rows = result.all()
    return [{"day": r.day, "bookings": r.bookings, "revenue": float(r.revenue or 0), "commission": float(r.commission or 0)} for r in rows]
