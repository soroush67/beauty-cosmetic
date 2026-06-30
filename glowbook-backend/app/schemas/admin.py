from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_users: int
    total_providers: int
    pending_verifications: int
    total_bookings: int
    completed_bookings: int
    total_revenue: float
    platform_commission: float
    active_memberships: int
    reviews_flagged: int
    new_users_today: int
    bookings_today: int
    revenue_today: float


class ProviderVerifyRequest(BaseModel):
    approved: bool
    rejection_reason: Optional[str] = None


class AdminReviewAction(BaseModel):
    action: str  # "hide" | "show" | "flag"
    reason: Optional[str] = None


class WinBackCampaignCreate(BaseModel):
    provider_id: int
    days_inactive: int = 30
    message: str
    discount_pct: Optional[float] = None


class SystemSettingUpdate(BaseModel):
    key: str
    value: str
