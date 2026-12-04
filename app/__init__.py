import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from datetime import timedelta

from flask import Flask, render_template
from dotenv import load_dotenv

load_dotenv()


def create_app():
    app = Flask(__name__)
    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY is missing from the .env file.")

    app.config.update(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # Keep False for local HTTP. Set SESSION_COOKIE_SECURE=True behind HTTPS.
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "false").lower() in {"1", "true", "yes"},
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=15),
        SESSION_REFRESH_EACH_REQUEST=True,
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    )

    # Write detailed server errors outside the templates/static web directories.
    project_root = Path(__file__).resolve().parent.parent
    log_dir = Path(os.getenv("REPAIRHUB_LOG_DIR", str(project_root / "logs"))).resolve()
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "repairhub.log"
    if not any(getattr(handler, "baseFilename", None) == str(log_path) for handler in app.logger.handlers):
        file_handler = RotatingFileHandler(log_path, maxBytes=2_000_000, backupCount=5, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)

    # Add anything missing to an older database (remember_tokens, appointments, settings...).
    from app.db_upgrade import run_upgrades
    run_upgrades(app)

    # Failed-attempt counters do not carry over a restart. Accounts that are
    # locked right now stay locked until their timer ends.
    try:
        from database import get_db_connection
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """UPDATE account_lockouts
                       SET consecutive_failures=0, current_tier=0, locked_until=NULL
                       WHERE locked_until IS NULL OR locked_until <= NOW()"""
                )
            connection.commit()
        finally:
            connection.close()
    except Exception:
        app.logger.exception("RepairHub could not reset stale lockout counters at startup.")

    # appointments / admin_settings add their routes to the same "main" blueprint,
    # so they must be imported BEFORE the blueprint is registered.
    from app.routes import main
    from app import appointments, admin_settings  # noqa: F401
    app.register_blueprint(main)

    @app.errorhandler(400)
    def bad_request(_error):
        return render_template("error.html", code=400, message="The request could not be verified. Reload the page and try again."), 400

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="You do not have permission to access this page."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="The requested page could not be found."), 404

    @app.errorhandler(500)
    def internal_error(_error):
        app.logger.exception("Unhandled application error.")
        return render_template("error.html", code=500, message="Something went wrong. Please try again later."), 500

    return app
