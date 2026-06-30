from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.core.dependencies import get_current_active_user, require_provider
from app.models.user import User
from app.models.provider import Provider, ProviderStatus
from app.schemas.provider import ProviderCreate, ProviderUpdate, ProviderOut, ProviderSearchResult

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get("", response_model=ProviderSearchResult)
async def search_providers(
    q: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    service_type: Optional[str] = Query(None),
    min_rating: Optional[float] = Query(None, ge=1.0, le=5.0),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    filters = [Provider.status == ProviderStatus.VERIFIED]
    if city:
        filters.append(Provider.city.ilike(f"%{city}%"))
    if service_type:
        filters.append(Provider.service_type == service_type)
    if min_rating:
        filters.append(Provider.avg_rating >= min_rating)
    if q:
        filters.append(Provider.business_name.ilike(f"%{q}%"))

    total_q = await db.execute(select(func.count()).select_from(Provider).where(and_(*filters)))
    total = total_q.scalar_one()

    result = await db.execute(
        select(Provider)
        .where(and_(*filters))
        .order_by(Provider.avg_rating.desc(), Provider.booking_count.desc())
        .offset((page - 1) * size)
        .limit(size)
    )
    items = result.scalars().all()

    return ProviderSearchResult(
        items=items,
        total=total,
        page=page,
        pages=max(1, (total + size - 1) // size),
    )


@router.get("/me", response_model=ProviderOut)
async def get_my_provider(user: User = Depends(require_provider), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Provider).where(Provider.user_id == user.id))
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="پروفایل ارائه‌دهنده یافت نشد")
    return provider


@router.get("/{provider_id}", response_model=ProviderOut)
async def get_provider(provider_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Provider).where(Provider.id == provider_id, Provider.status == ProviderStatus.VERIFIED)
    )
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="ارائه‌دهنده یافت نشد")
    return provider


@router.post("", response_model=ProviderOut, status_code=status.HTTP_201_CREATED)
async def create_provider(
    body: ProviderCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(Provider).where(Provider.user_id == user.id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="پروفایل ارائه‌دهنده قبلاً ثبت شده است")

    from app.models.user import UserRole
    provider = Provider(user_id=user.id, **body.model_dump())
    db.add(provider)
    user.role = UserRole.PROVIDER
    await db.commit()
    await db.refresh(provider)
    return provider


@router.put("/me", response_model=ProviderOut)
async def update_my_provider(
    body: ProviderUpdate,
    user: User = Depends(require_provider),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Provider).where(Provider.user_id == user.id))
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="یافت نشد")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(provider, field, value)
    await db.commit()
    await db.refresh(provider)
    return provider
