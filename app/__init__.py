from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from apscheduler.schedulers.background import BackgroundScheduler

from config import Config

db = SQLAlchemy()
migrate = Migrate()
scheduler = BackgroundScheduler()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    import os

    # CORS: the mobile app does not need it; it only matters for Flutter web
    # or a browser client. Set CORS_ORIGINS="https://your-site.com" to lock it down.
    CORS(app, origins=os.environ.get("CORS_ORIGINS", "*").split(","))

    # API-key auth + intrusion alerts (Telegram). See app/security.py.
    from app.security import init_security

    init_security(app)

    from app.routes.residents import residents_bp
    from app.routes.visitors import visitors_bp
    from app.routes.scans import scans_bp
    from app.routes.alerts import alerts_bp
    from app.routes.logs import logs_bp

    app.register_blueprint(residents_bp, url_prefix="/api/residents")
    app.register_blueprint(visitors_bp, url_prefix="/api/visitors")
    app.register_blueprint(scans_bp, url_prefix="/api/scan")
    app.register_blueprint(alerts_bp, url_prefix="/api/alerts")
    app.register_blueprint(logs_bp, url_prefix="/api/logs")

    # Start the background job that flags overstayed visitors.
    # Guarded so it doesn't double-start under the Flask debug reloader
    # (the reloader's child process sets WERKZEUG_RUN_MAIN=true).
    import os

    running_under_reloader = os.environ.get("WERKZEUG_RUN_MAIN") is not None
    should_start = (not running_under_reloader) or os.environ.get(
        "WERKZEUG_RUN_MAIN"
    ) == "true"

    if not scheduler.running and should_start:
        from app.jobs import check_overstays

        scheduler.add_job(
            func=lambda: _run_with_app_context(app, check_overstays),
            trigger="interval",
            minutes=app.config["OVERSTAY_CHECK_INTERVAL_MINUTES"],
            id="check_overstays",
            replace_existing=True,
        )
        scheduler.start()

    @app.route("/api/health")
    def health():
        return {"status": "ok"}

    return app


def _run_with_app_context(app, func):
    with app.app_context():
        func()
