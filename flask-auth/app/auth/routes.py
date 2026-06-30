from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db, limiter
from app.models import User
from . import auth_bp
from .forms import (
    LoginForm,
    RegistrationForm,
    ChangePasswordForm,
    ForgotPasswordForm,
    ResetPasswordForm,
)
from .utils import generate_token, verify_token, get_client_ip


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data.lower().strip(),
            email=form.email.data.lower().strip(),
        )
        user.set_password(form.password.data)

        db.session.add(user)
        db.session.commit()

        current_app.logger.info(f"New user registered: {user.email}")
        flash("ثبت‌نام موفقیت‌آمیز بود. لطفاً وارد شوید.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form, title="ثبت‌نام")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("20 per hour")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()

        if user is None or not user.is_active:
            flash("ایمیل یا رمز عبور اشتباه است.", "danger")
            return render_template("auth/login.html", form=form, title="ورود")

        if user.is_locked():
            flash(
                "حساب شما به دلیل تلاش‌های ناموفق متعدد قفل شده است. لطفاً بعداً تلاش کنید.",
                "danger",
            )
            return render_template("auth/login.html", form=form, title="ورود")

        if not user.check_password(form.password.data):
            user.increment_failed_login(
                current_app.config["MAX_LOGIN_ATTEMPTS"],
                current_app.config["ACCOUNT_LOCKOUT_MINUTES"],
            )
            db.session.commit()
            current_app.logger.warning(
                f"Failed login attempt for {user.email} from {get_client_ip(request)}"
            )
            flash("ایمیل یا رمز عبور اشتباه است.", "danger")
            return render_template("auth/login.html", form=form, title="ورود")

        user.record_login(get_client_ip(request))
        db.session.commit()

        login_user(user, remember=form.remember_me.data)
        current_app.logger.info(
            f"User logged in: {user.email} from {get_client_ip(request)}"
        )

        next_page = request.args.get("next")
        if next_page and next_page.startswith("/"):
            return redirect(next_page)
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", form=form, title="ورود")


@auth_bp.route("/logout")
@login_required
def logout():
    current_app.logger.info(f"User logged out: {current_user.email}")
    logout_user()
    flash("با موفقیت خارج شدید.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile")
@login_required
def profile():
    return render_template("auth/profile.html", title="پروفایل")


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
@limiter.limit("5 per hour")
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("رمز عبور فعلی اشتباه است.", "danger")
            return render_template(
                "auth/change_password.html", form=form, title="تغییر رمز عبور"
            )

        current_user.set_password(form.new_password.data)
        db.session.commit()
        current_app.logger.info(f"Password changed for user: {current_user.email}")
        flash("رمز عبور با موفقیت تغییر یافت.", "success")
        return redirect(url_for("auth.profile"))

    return render_template(
        "auth/change_password.html", form=form, title="تغییر رمز عبور"
    )


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("5 per hour")
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user and user.is_active:
            token = generate_token(user.email, salt="password-reset", expires_sec=1800)
            # در اینجا باید ایمیل ارسال شود
            # send_password_reset_email(user, token)
            current_app.logger.info(f"Password reset requested for: {user.email}")

        # برای جلوگیری از user enumeration، پیام یکسان نشان می‌دهیم
        flash(
            "اگر این ایمیل در سیستم ثبت شده باشد، لینک بازیابی ارسال خواهد شد.",
            "info",
        )
        return redirect(url_for("auth.login"))

    return render_template(
        "auth/forgot_password.html", form=form, title="فراموشی رمز عبور"
    )


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def reset_password(token: str):
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    email = verify_token(token, salt="password-reset", max_age=1800)
    if email is None:
        flash("لینک بازیابی نامعتبر یا منقضی شده است.", "danger")
        return redirect(url_for("auth.forgot_password"))

    user = User.query.filter_by(email=email).first()
    if user is None or not user.is_active:
        flash("کاربر یافت نشد.", "danger")
        return redirect(url_for("auth.login"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.reset_failed_login()
        db.session.commit()
        current_app.logger.info(f"Password reset completed for: {user.email}")
        flash("رمز عبور با موفقیت تغییر یافت. لطفاً وارد شوید.", "success")
        return redirect(url_for("auth.login"))

    return render_template(
        "auth/reset_password.html", form=form, title="تغییر رمز عبور"
    )
