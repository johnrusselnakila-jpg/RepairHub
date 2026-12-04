"""Admin > Settings: edit every value in app/settings.py (SEED) without touching code.

Only values that differ from the default are stored in ``system_settings``;
a value set back to its default simply removes its row.
"""
from flask import current_app, flash, redirect, render_template, request, session, url_for

from app import settings as cfg
from app.routes import _log_activity, _require_admin, _require_session_csrf, main
from database import get_db_connection


def _render(values, errors=None, status=200):
    return render_template(
        "admin_settings.html",
        groups=cfg.catalogue(values),
        errors=errors or [],
    ), status


def _read_form():
    """Parse the submitted form.  Returns (values, errors); values always has every key."""
    values = cfg.all_values()
    errors = []
    for key, spec in cfg.SEED.items():
        kind = spec["type"]
        if kind in ("weekdays",):
            raw = request.form.getlist(key)
        elif key in request.form or kind != "bool":
            raw = request.form.get(key, "")
        else:
            raw = "0"
        value, error = cfg.parse(key, raw)
        if error:
            errors.append(error)
        else:
            values[key] = value
    if not errors:
        errors.extend(cfg.validate_together(values))
    return values, errors


@main.route("/admin/settings", methods=["GET", "POST"])
def admin_settings():
    denied = _require_admin()
    if denied is not None:
        return denied

    if request.method == "GET":
        return _render(cfg.all_values())

    _require_session_csrf()
    values, errors = _read_form()
    if errors:
        return _render(values, errors, 400)

    before = cfg.all_values()
    changes = []
    admin_id = session.get("authenticated_user_id")
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            for key, spec in cfg.SEED.items():
                if values[key] == before[key]:
                    continue
                changes.append(f"{key}: {cfg.describe(key, before[key])} -> {cfg.describe(key, values[key])}")
                if values[key] == spec["default"]:
                    cursor.execute("DELETE FROM system_settings WHERE setting_key=%s", (key,))
                else:
                    cursor.execute("REPLACE INTO system_settings (setting_key, setting_value, updated_by) "
                                   "VALUES (%s, %s, %s)", (key, cfg.serialise(key, values[key]), admin_id))
            if changes:
                _log_activity(cursor, "SETTINGS_CHANGED", admin_id, session.get("authenticated_username"),
                              "; ".join(changes))
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Settings could not be saved.")
        return _render(values, ["The settings could not be saved. Check the server log and try again."], 500)
    finally:
        connection.close()

    cfg.invalidate()
    flash(f"Settings saved ({len(changes)} changed)." if changes else "Nothing changed.", "success")
    return redirect(url_for("main.admin_settings"))


@main.route("/admin/settings/reset", methods=["POST"])
def admin_settings_reset():
    denied = _require_admin()
    if denied is not None:
        return denied
    _require_session_csrf()
    admin_id = session.get("authenticated_user_id")
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM system_settings")
            _log_activity(cursor, "SETTINGS_CHANGED", admin_id, session.get("authenticated_username"),
                          "All settings were reset to their defaults.")
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Settings reset failed.")
        flash("The settings could not be reset.", "danger")
        return redirect(url_for("main.admin_settings"))
    finally:
        connection.close()
    cfg.invalidate()
    flash("All settings were restored to their defaults.", "success")
    return redirect(url_for("main.admin_settings"))
