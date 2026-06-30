import logging
from datetime import datetime, timezone, timedelta
from app.tasks.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.winback_tasks.run_winback_campaigns")
def run_winback_campaigns():
    """Daily task: find inactive clients and send win-back emails."""
    from sqlalchemy import create_engine, select, func, and_
    from sqlalchemy.orm import Session
    from app.models.booking import Booking, BookingStatus
    from app.models.user import User

    engine = create_engine(settings.DATABASE_URL_SYNC)
    cutoff_30 = datetime.now(timezone.utc) - timedelta(days=30)
    cutoff_90 = datetime.now(timezone.utc) - timedelta(days=90)

    with Session(engine) as session:
        # Consumers whose last completed booking was 30–90 days ago
        last_booking = (
            select(Booking.consumer_id, func.max(Booking.completed_at).label("last"))
            .where(Booking.status == BookingStatus.COMPLETED)
            .group_by(Booking.consumer_id)
            .having(
                and_(
                    func.max(Booking.completed_at) < cutoff_30,
                    func.max(Booking.completed_at) >= cutoff_90,
                )
            )
            .subquery()
        )
        users = session.execute(
            select(User).join(last_booking, User.id == last_booking.c.consumer_id)
        ).scalars().all()

        for user in users:
            send_winback_email.delay(user.email, user.full_name)
            logger.info(f"Win-back queued for {user.email}")

    logger.info(f"Win-back campaigns processed for {len(users)} users")


@celery_app.task(name="app.tasks.winback_tasks.send_winback_email", bind=True, max_retries=2)
def send_winback_email(self, user_email: str, user_name: str):
    from app.tasks.email_tasks import _send_smtp

    html = f"""
    <h2>دلمان برایتان تنگ شده، {user_name}!</h2>
    <p>مدتی است که شما را نداشتیم. یک رزرو جدید بگذارید و با تخفیف ویژه برگردید!</p>
    <a href="{settings.FRONTEND_URL}" style="background:#7C3AED;color:white;padding:12px 24px;border-radius:8px;text-decoration:none;">
        مشاهده خدمات
    </a>
    """
    _send_smtp(user_email, "دلتنگتان شدیم! 💜", html)
