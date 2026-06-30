from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, decode_token, generate_secure_token,
)
from app.core.redis_client import get_redis, LoginAttemptTracker, TokenBlacklist
from app.core.dependencies import get_current_user, get_client_ip
from app.core.config import settings
from app.models.user import User
from app.models.audit_log import AuditLog
from app.schemas.auth import (
    RegisterRequest, LoginRequest, TokenResponse, RefreshRequest,
    ForgotPasswordRequest, ResetPasswordRequest, ChangePasswordRequest,
)
from app.schemas.user import UserOut
from jose import JWTError

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email.lower()))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="این ایمیل قبلاً ثبت شده است")

    user = User(
        email=body.email.lower().strip(),
        full_name=body.full_name.strip(),
        password_hash=hash_password(body.password),
        email_verify_token=generate_secure_token(),
    )
    db.add(user)
    await db.flush()

    db.add(AuditLog(
        actor_id=user.id, actor_email=user.email,
        action="user_registered", ip_address=get_client_ip(request),
    ))
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = get_client_ip(request)
    redis = await get_redis()
    tracker = LoginAttemptTracker(redis)

    if await tracker.is_locked(body.email.lower()):
        raise HTTPException(status_code=423, detail="حساب موقتاً قفل شده است. بعداً تلاش کنید.")

    result = await db.execute(select(User).where(User.email == body.email.lower()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        count = await tracker.increment(body.email.lower())
        if count >= settings.MAX_LOGIN_ATTEMPTS:
            await tracker.lock(body.email.lower(), settings.LOCKOUT_MINUTES)
        db.add(AuditLog(action="login_failed", actor_email=body.email.lower(), ip_address=ip, status="failed"))
        await db.commit()
        raise HTTPException(status_code=401, detail="ایمیل یا رمز عبور اشتباه است")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="حساب غیرفعال است")

    await tracker.reset(body.email.lower())
    user.last_login_at = datetime.now(timezone.utc)
    user.last_login_ip = ip

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    user.refresh_token_hash = hash_password(refresh_token)

    db.add(AuditLog(actor_id=user.id, actor_email=user.email, action="login_success", ip_address=ip))
    await db.commit()

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        payload = decode_token(body.refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError
        user_id = int(payload["sub"])
    except (JWTError, ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Refresh token نامعتبر است")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active or not user.refresh_token_hash:
        raise HTTPException(status_code=401, detail="Refresh token نامعتبر است")

    if not verify_password(body.refresh_token, user.refresh_token_hash):
        raise HTTPException(status_code=401, detail="Refresh token نامعتبر است")

    new_access = create_access_token(user.id)
    new_refresh = create_refresh_token(user.id)
    user.refresh_token_hash = hash_password(new_refresh)
    await db.commit()

    return TokenResponse(access_token=new_access, refresh_token=new_refresh)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user.refresh_token_hash = None
    db.add(AuditLog(actor_id=user.id, actor_email=user.email, action="logout", ip_address=get_client_ip(request)))
    await db.commit()


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return user


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(body: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email.lower()))
    user = result.scalar_one_or_none()
    if user and user.is_active:
        token = generate_secure_token()
        user.password_reset_token = hash_password(token)
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(
            minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES
        )
        await db.commit()
        # TODO: send email task
    return {"message": "اگر ایمیل در سیستم باشد، لینک بازیابی ارسال خواهد شد"}


@router.post("/reset-password")
async def reset_password(body: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.password_reset_token.isnot(None)))
    users = result.scalars().all()

    target = None
    for u in users:
        if u.password_reset_expires and u.password_reset_expires > datetime.now(timezone.utc):
            if verify_password(body.token, u.password_reset_token):
                target = u
                break

    if not target:
        raise HTTPException(status_code=400, detail="توکن نامعتبر یا منقضی شده است")

    target.password_hash = hash_password(body.new_password)
    target.password_reset_token = None
    target.password_reset_expires = None
    target.password_changed_at = datetime.now(timezone.utc)
    target.refresh_token_hash = None
    await db.commit()
    return {"message": "رمز عبور با موفقیت تغییر یافت"}


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    body: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="رمز عبور فعلی اشتباه است")
    user.password_hash = hash_password(body.new_password)
    user.password_changed_at = datetime.now(timezone.utc)
    user.refresh_token_hash = None
    await db.commit()
    return {"message": "رمز عبور با موفقیت تغییر یافت"}
