from sqladmin import Admin, ModelView, action
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request
from starlette.responses import RedirectResponse

from app.core.config import settings
from app.core.security import verify_password
from app.models.user import User, UserRole
from app.models.provider import Provider
from app.models.booking import Booking
from app.models.review import Review
from app.models.gift_card import GiftCard
from app.models.membership import MembershipPlan, UserMembership
from app.models.staff import Staff
from app.models.audit_log import AuditLog
from app.models.b2b import B2BListing


class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        email = str(form.get("username", ""))
        password = str(form.get("password", ""))

        from sqlalchemy import select
        from app.core.database import AsyncSessionLocal

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(User).where(
                    User.email == email.lower(),
                    User.role == UserRole.ADMIN,
                    User.is_active == True,
                )
            )
            user = result.scalar_one_or_none()

            if user and verify_password(password, user.password_hash):
                request.session.update({"admin_user_id": user.id, "admin_email": user.email})
                return True
        return False

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return "admin_user_id" in request.session


# ===== Model Views =====

class UserAdmin(ModelView, model=User):
    name = "User"
    name_plural = "Users"
    icon = "fa-solid fa-users"
    column_list = [User.id, User.email, User.full_name, User.role, User.is_active, User.is_verified, User.loyalty_points, User.created_at]
    column_searchable_list = [User.email, User.full_name]
    column_sortable_list = [User.id, User.created_at, User.loyalty_points]
    column_filters = [User.role, User.is_active, User.is_verified]
    column_details_exclude_list = [User.password_hash, User.refresh_token_hash, User.email_verify_token, User.password_reset_token]
    form_excluded_columns = [User.password_hash, User.refresh_token_hash, User.email_verify_token, User.password_reset_token, User.created_at, User.updated_at]
    can_delete = False
    page_size = 50


class ProviderAdmin(ModelView, model=Provider):
    name = "Provider"
    name_plural = "Providers"
    icon = "fa-solid fa-store"
    column_list = [
        Provider.id, Provider.business_name, Provider.city,
        Provider.provider_type, Provider.status,
        Provider.has_cosmetology_license, Provider.has_business_permit,
        Provider.avg_rating, Provider.created_at,
    ]
    column_searchable_list = [Provider.business_name, Provider.city]
    column_sortable_list = [Provider.id, Provider.avg_rating, Provider.created_at]
    column_filters = [Provider.status, Provider.provider_type, Provider.has_cosmetology_license, Provider.has_business_permit, Provider.city]
    form_included_columns = [Provider.status, Provider.rejection_reason, Provider.id_verified]
    page_size = 50

    @action(
        name="approve",
        label="Approve",
        confirmation_message="Approve selected providers?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def approve_providers(self, request: Request):
        from sqlalchemy import update, select
        from app.core.database import AsyncSessionLocal
        from app.models.provider import ProviderStatus

        pks_str = request.query_params.get("pks", "")
        ids = [int(pk) for pk in pks_str.split(",") if pk.strip().isdigit()]
        if ids:
            async with AsyncSessionLocal() as db:
                # Get user_ids for these providers
                result = await db.execute(
                    select(Provider.user_id).where(Provider.id.in_(ids))
                )
                user_ids = [r[0] for r in result.fetchall()]

                await db.execute(
                    update(Provider)
                    .where(Provider.id.in_(ids))
                    .values(status=ProviderStatus.VERIFIED)
                )
                await db.execute(
                    update(User)
                    .where(User.id.in_(user_ids))
                    .values(is_active=True)
                )
                await db.commit()
        return RedirectResponse("/admin/provider/list", status_code=302)

    @action(
        name="reject",
        label="Reject",
        confirmation_message="Reject selected providers?",
        add_in_detail=True,
        add_in_list=True,
    )
    async def reject_providers(self, request: Request):
        from sqlalchemy import update, select
        from app.core.database import AsyncSessionLocal
        from app.models.provider import ProviderStatus

        pks_str = request.query_params.get("pks", "")
        ids = [int(pk) for pk in pks_str.split(",") if pk.strip().isdigit()]
        if ids:
            async with AsyncSessionLocal() as db:
                # Get user_ids for these providers
                result = await db.execute(
                    select(Provider.user_id).where(Provider.id.in_(ids))
                )
                user_ids = [r[0] for r in result.fetchall()]

                await db.execute(
                    update(Provider)
                    .where(Provider.id.in_(ids))
                    .values(status=ProviderStatus.REJECTED)
                )
                # Deactivate user so they cannot login
                await db.execute(
                    update(User)
                    .where(User.id.in_(user_ids))
                    .values(is_active=False)
                )
                await db.commit()
        return RedirectResponse("/admin/provider/list", status_code=302)


class BookingAdmin(ModelView, model=Booking):
    name = "Booking"
    name_plural = "Bookings"
    icon = "fa-solid fa-calendar-check"
    column_list = [Booking.id, Booking.consumer_id, Booking.provider_id, Booking.status, Booking.booking_type, Booking.total_amount, Booking.platform_commission, Booking.is_first_booking, Booking.scheduled_at, Booking.created_at]
    column_sortable_list = [Booking.id, Booking.scheduled_at, Booking.total_amount, Booking.created_at]
    column_filters = [Booking.status, Booking.booking_type, Booking.is_first_booking, Booking.commission_paid]
    can_create = False
    can_delete = False
    page_size = 50


class ReviewAdmin(ModelView, model=Review):
    name = "Review"
    name_plural = "Reviews"
    icon = "fa-solid fa-star"
    column_list = [Review.id, Review.provider_id, Review.author_id, Review.rating, Review.is_visible, Review.is_flagged, Review.flag_reason, Review.created_at]
    column_sortable_list = [Review.id, Review.rating, Review.created_at]
    column_filters = [Review.is_visible, Review.is_flagged]
    page_size = 50


class GiftCardAdmin(ModelView, model=GiftCard):
    name = "Gift Card"
    name_plural = "Gift Cards"
    icon = "fa-solid fa-gift"
    column_list = [GiftCard.id, GiftCard.code, GiftCard.status, GiftCard.initial_amount, GiftCard.remaining_balance, GiftCard.recipient_email, GiftCard.created_at]
    column_filters = [GiftCard.status]
    can_create = False
    page_size = 50


class MembershipPlanAdmin(ModelView, model=MembershipPlan):
    name = "Membership Plan"
    name_plural = "Membership Plans"
    icon = "fa-solid fa-id-card"
    column_list = [MembershipPlan.id, MembershipPlan.provider_id, MembershipPlan.name, MembershipPlan.price, MembershipPlan.billing_cycle, MembershipPlan.is_active, MembershipPlan.created_at]
    column_filters = [MembershipPlan.billing_cycle, MembershipPlan.is_active]


class StaffAdmin(ModelView, model=Staff):
    name = "Staff"
    name_plural = "Staff Members"
    icon = "fa-solid fa-user-tie"
    column_list = [Staff.id, Staff.provider_id, Staff.name, Staff.role, Staff.is_active, Staff.service_commission_rate, Staff.total_revenue, Staff.total_commission]
    column_filters = [Staff.is_active]


class AuditLogAdmin(ModelView, model=AuditLog):
    name = "Audit Log"
    name_plural = "Audit Logs"
    icon = "fa-solid fa-scroll"
    column_list = [AuditLog.id, AuditLog.actor_email, AuditLog.action, AuditLog.resource_type, AuditLog.resource_id, AuditLog.ip_address, AuditLog.status, AuditLog.created_at]
    column_sortable_list = [AuditLog.id, AuditLog.created_at]
    column_filters = [AuditLog.action, AuditLog.status]
    can_create = False
    can_edit = False
    can_delete = False
    page_size = 100


class B2BListingAdmin(ModelView, model=B2BListing):
    name = "B2B Listing"
    name_plural = "B2B Listings"
    icon = "fa-solid fa-handshake"
    column_list = [B2BListing.id, B2BListing.provider_id, B2BListing.listing_type, B2BListing.title, B2BListing.is_active, B2BListing.application_count, B2BListing.created_at]
    column_filters = [B2BListing.listing_type, B2BListing.is_active]
