from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    EqualTo,
    ValidationError,
    Regexp,
)
from app.models import User


class RegistrationForm(FlaskForm):
    username = StringField(
        "نام کاربری",
        validators=[
            DataRequired(message="نام کاربری الزامی است"),
            Length(min=3, max=64, message="نام کاربری باید بین ۳ تا ۶۴ کاراکتر باشد"),
            Regexp(
                r"^[A-Za-z0-9_.-]+$",
                message="نام کاربری فقط می‌تواند شامل حروف، اعداد، زیرخط، نقطه یا خط تیره باشد",
            ),
        ],
    )
    email = StringField(
        "ایمیل",
        validators=[
            DataRequired(message="ایمیل الزامی است"),
            Email(message="فرمت ایمیل نامعتبر است"),
            Length(max=120),
        ],
    )
    password = PasswordField(
        "رمز عبور",
        validators=[
            DataRequired(message="رمز عبور الزامی است"),
            Length(min=8, message="رمز عبور باید حداقل ۸ کاراکتر باشد"),
        ],
    )
    confirm_password = PasswordField(
        "تکرار رمز عبور",
        validators=[
            DataRequired(message="تکرار رمز عبور الزامی است"),
            EqualTo("password", message="رمز عبور و تکرار آن باید یکسان باشند"),
        ],
    )
    submit = SubmitField("ثبت‌نام")

    def validate_username(self, field):
        if User.query.filter_by(username=field.data.lower()).first():
            raise ValidationError("این نام کاربری قبلاً استفاده شده است")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError("این ایمیل قبلاً ثبت شده است")

    def validate_password(self, field):
        password = field.data
        if not any(c.isupper() for c in password):
            raise ValidationError("رمز عبور باید حداقل یک حرف بزرگ داشته باشد")
        if not any(c.islower() for c in password):
            raise ValidationError("رمز عبور باید حداقل یک حرف کوچک داشته باشد")
        if not any(c.isdigit() for c in password):
            raise ValidationError("رمز عبور باید حداقل یک عدد داشته باشد")


class LoginForm(FlaskForm):
    email = StringField(
        "ایمیل",
        validators=[
            DataRequired(message="ایمیل الزامی است"),
            Email(message="فرمت ایمیل نامعتبر است"),
        ],
    )
    password = PasswordField(
        "رمز عبور",
        validators=[DataRequired(message="رمز عبور الزامی است")],
    )
    remember_me = BooleanField("مرا به خاطر بسپار")
    submit = SubmitField("ورود")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "رمز عبور فعلی",
        validators=[DataRequired(message="رمز عبور فعلی الزامی است")],
    )
    new_password = PasswordField(
        "رمز عبور جدید",
        validators=[
            DataRequired(message="رمز عبور جدید الزامی است"),
            Length(min=8, message="رمز عبور باید حداقل ۸ کاراکتر باشد"),
        ],
    )
    confirm_new_password = PasswordField(
        "تکرار رمز عبور جدید",
        validators=[
            DataRequired(),
            EqualTo("new_password", message="رمز عبور و تکرار آن باید یکسان باشند"),
        ],
    )
    submit = SubmitField("تغییر رمز عبور")


class ForgotPasswordForm(FlaskForm):
    email = StringField(
        "ایمیل",
        validators=[
            DataRequired(message="ایمیل الزامی است"),
            Email(message="فرمت ایمیل نامعتبر است"),
        ],
    )
    submit = SubmitField("ارسال لینک بازیابی")


class ResetPasswordForm(FlaskForm):
    password = PasswordField(
        "رمز عبور جدید",
        validators=[
            DataRequired(message="رمز عبور الزامی است"),
            Length(min=8, message="رمز عبور باید حداقل ۸ کاراکتر باشد"),
        ],
    )
    confirm_password = PasswordField(
        "تکرار رمز عبور",
        validators=[
            DataRequired(),
            EqualTo("password", message="رمز عبور و تکرار آن باید یکسان باشند"),
        ],
    )
    submit = SubmitField("تغییر رمز عبور")
