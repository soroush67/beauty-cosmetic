from flask import request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
)
from app.extensions import db, limiter
from app.models import User
from . import api_bp


def api_error(message: str, status: int = 400) -> tuple:
    return jsonify({"success": False, "error": message}), status


def api_success(data: dict, status: int = 200) -> tuple:
    return jsonify({"success": True, **data}), status


@api_bp.route("/auth/register", methods=["POST"])
@limiter.limit("10 per hour")
def api_register():
    data = request.get_json(silent=True)
    if not data:
        return api_error("Invalid JSON body")

    username = data.get("username", "").strip().lower()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not username or not email or not password:
        return api_error("username, email و password الزامی هستند", 422)

    if len(username) < 3 or len(username) > 64:
        return api_error("نام کاربری باید بین ۳ تا ۶۴ کاراکتر باشد", 422)

    if len(password) < 8:
        return api_error("رمز عبور باید حداقل ۸ کاراکتر باشد", 422)

    if User.query.filter_by(email=email).first():
        return api_error("این ایمیل قبلاً ثبت شده است", 409)

    if User.query.filter_by(username=username).first():
        return api_error("این نام کاربری قبلاً استفاده شده است", 409)

    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    current_app.logger.info(f"API: New user registered: {user.email}")
    return api_success({"message": "ثبت‌نام موفقیت‌آمیز بود", "user": user.to_dict()}, 201)


@api_bp.route("/auth/login", methods=["POST"])
@limiter.limit("20 per hour")
def api_login():
    data = request.get_json(silent=True)
    if not data:
        return api_error("Invalid JSON body")

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return api_error("email و password الزامی هستند", 422)

    user = User.query.filter_by(email=email).first()

    if user is None or not user.is_active:
        return api_error("ایمیل یا رمز عبور اشتباه است", 401)

    if user.is_locked():
        return api_error("حساب شما قفل شده است. بعداً تلاش کنید.", 423)

    if not user.check_password(password):
        user.increment_failed_login(
            current_app.config["MAX_LOGIN_ATTEMPTS"],
            current_app.config["ACCOUNT_LOCKOUT_MINUTES"],
        )
        db.session.commit()
        return api_error("ایمیل یا رمز عبور اشتباه است", 401)

    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown")
    user.record_login(ip.split(",")[0].strip())
    db.session.commit()

    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)

    current_app.logger.info(f"API: User logged in: {user.email}")
    return api_success(
        {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "user": user.to_dict(),
        }
    )


@api_bp.route("/auth/refresh", methods=["POST"])
@jwt_required(refresh=True)
def api_refresh():
    user_id = get_jwt_identity()
    access_token = create_access_token(identity=user_id)
    return api_success({"access_token": access_token, "token_type": "Bearer"})


@api_bp.route("/auth/me", methods=["GET"])
@jwt_required()
def api_me():
    user_id = get_jwt_identity()
    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        return api_error("کاربر یافت نشد", 404)
    return api_success({"user": user.to_dict()})


@api_bp.route("/auth/change-password", methods=["POST"])
@jwt_required()
@limiter.limit("5 per hour")
def api_change_password():
    user_id = get_jwt_identity()
    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        return api_error("کاربر یافت نشد", 404)

    data = request.get_json(silent=True)
    if not data:
        return api_error("Invalid JSON body")

    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")

    if not current_password or not new_password:
        return api_error("current_password و new_password الزامی هستند", 422)

    if not user.check_password(current_password):
        return api_error("رمز عبور فعلی اشتباه است", 401)

    if len(new_password) < 8:
        return api_error("رمز عبور جدید باید حداقل ۸ کاراکتر باشد", 422)

    user.set_password(new_password)
    db.session.commit()
    current_app.logger.info(f"API: Password changed for user: {user.email}")
    return api_success({"message": "رمز عبور با موفقیت تغییر یافت"})
