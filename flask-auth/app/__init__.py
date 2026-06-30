import os
from flask import Flask, render_template
from config import config
from .extensions import db, migrate, login_manager, bcrypt, csrf, limiter, jwt, cors


def create_app(config_name: str | None = None) -> Flask:
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "default")

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    _init_extensions(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_shell_context(app)

    os.makedirs("logs", exist_ok=True)

    return app


def _init_extensions(app: Flask) -> None:
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "*")}})

    from .extensions import login_manager as lm
    from .models import User

    @lm.user_loader
    def load_user(user_id: int):
        return db.session.get(User, int(user_id))


def _register_blueprints(app: Flask) -> None:
    from .auth import auth_bp
    from .api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)

    from flask import Blueprint

    main_bp = Blueprint("main", __name__)

    @main_bp.route("/")
    def index():
        return render_template("index.html")

    @main_bp.route("/dashboard")
    def dashboard():
        from flask_login import login_required

        return render_template("dashboard.html")

    app.register_blueprint(main_bp)


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(429)
    def too_many_requests(e):
        return render_template("errors/429.html"), 429

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def _register_shell_context(app: Flask) -> None:
    from .models import User

    @app.shell_context_processor
    def make_shell_context():
        return {"db": db, "User": User}
