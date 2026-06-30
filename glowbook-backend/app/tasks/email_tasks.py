import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


def _send_smtp(to: str, subject: str, html: str) -> bool:
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM
        msg["To"] = to
        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            if settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM, to, msg.as_string())
        return True
    except Exception as e:
        logger.error(f"Email send failed to {to}: {e}")
        return False


@celery_app.task(name="app.tasks.email_tasks.send_welcome_email", bind=True, max_retries=3)
def send_welcome_email(self, user_email: str, user_name: str):
    html = f"""
    <h2>خوش آمدید به گلوبوک، {user_name}!</h2>
    <p>حساب شما با موفقیت ایجاد شد.</p>
    <p>برای شروع، <a href="{settings.FRONTEND_URL}">اینجا کلیک کنید</a>.</p>
    """
    success = _send_smtp(user_email, "خوش آمدید به گلوبوک!", html)
    if not success:
        raise self.retry(countdown=60)


@celery_app.task(name="app.tasks.email_tasks.send_booking_confirmation", bind=True, max_retries=3)
def send_booking_confirmation(self, user_email: str, booking_id: int, service_name: str, scheduled_at: str):
    html = f"""
    <h2>رزرو شما تأیید شد</h2>
    <p>رزرو #{booking_id} برای <strong>{service_name}</strong> در <strong>{scheduled_at}</strong> تأیید شد.</p>
    """
    _send_smtp(user_email, f"تأیید رزرو #{booking_id}", html)


@celery_app.task(name="app.tasks.email_tasks.send_password_reset", bind=True, max_retries=3)
def send_password_reset(self, user_email: str, reset_token: str):
    reset_url = f"{settings.FRONTEND_URL}/auth/reset-password?token={reset_token}"
    html = f"""
    <h2>بازیابی رمز عبور</h2>
    <p>برای تغییر رمز عبور روی لینک زیر کلیک کنید (۳۰ دقیقه اعتبار دارد):</p>
    <a href="{reset_url}">{reset_url}</a>
    <p>اگر شما این درخواست را نداده‌اید، این ایمیل را نادیده بگیرید.</p>
    """
    _send_smtp(user_email, "بازیابی رمز عبور گلوبوک", html)


@celery_app.task(name="app.tasks.email_tasks.expire_gift_cards")
def expire_gift_cards():
    """Run daily to mark expired gift cards."""
    from sqlalchemy import create_engine, select, update
    from sqlalchemy.orm import Session
    from app.models.gift_card import GiftCard, GiftCardStatus

    engine = create_engine(settings.DATABASE_URL_SYNC)
    with Session(engine) as session:
        now = datetime.now(timezone.utc)
        session.execute(
            update(GiftCard)
            .where(GiftCard.expires_at <= now, GiftCard.status == GiftCardStatus.ACTIVE)
            .values(status=GiftCardStatus.EXPIRED)
        )
        session.commit()
    logger.info("Gift card expiry check completed")
