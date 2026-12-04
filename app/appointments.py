"""Repair appointments.

Customer (dashboard)
    1. fills in the appointment form: device, problem, preferred date and time
    2. waits for the admin's decision
    3. if the admin proposes another date, approves it, picks a different one, or cancels

Admin (Admin > Appointments)
    reviews each request and can accept it, decline it, or propose a new date
    (for example when the shop is already busy that day).  A proposed date only
    becomes final when the customer approves it.

Status flow
    Pending --accept--> Accepted --complete--> Completed
    Pending / Accepted --reschedule--> Reschedule Proposed
    Reschedule Proposed --customer approves--> Accepted
    Reschedule Proposed --customer picks another date--> Pending
    Pending / Accepted / Reschedule Proposed --admin declines--> Declined
    Pending / Accepted / Reschedule Proposed --customer cancels--> Cancelled

Every number used here (opening hours, capacity, notice period, closed days...)
comes from Admin > Settings (see app/settings.py).
"""
import re
from datetime import date, datetime, timedelta

from flask import abort, current_app, flash, redirect, render_template, request, session, url_for

from app import settings as cfg
from app.routes import (
    main, _decrypt_serial, _encrypt_serial, _log_activity, _render_dashboard,
    _require_admin, _require_session_csrf, _send_notification_email, _value,
)
from database import get_db_connection

ISSUE_CATEGORIES = [
    "Will not turn on",
    "Slow performance",
    "Screen or display problem",
    "Battery or charging problem",
    "Keyboard or touchpad problem",
    "Overheating or noisy fan",
    "Virus or malware",
    "Operating system or software",
    "Data recovery or backup",
    "Hardware upgrade",
    "Other",
]

ACTIVE_STATUSES = ("Pending", "Accepted", "Reschedule Proposed")
CLOSED_STATUSES = ("Completed", "Declined", "Cancelled")

STATUS_CLASS = {
    "Pending": "pending",
    "Accepted": "accepted",
    "Reschedule Proposed": "proposed",
    "Declined": "declined",
    "Cancelled": "cancelled",
    "Completed": "completed",
}

ADMIN_VIEWS = (
    ("pending", "Needs review"),
    ("upcoming", "Upcoming"),
    ("awaiting", "Waiting for customer"),
    ("history", "History"),
)


class _Invalid(Exception):
    """Raised inside a transaction to stop and show a message to the user."""

    def __init__(self, field, message):
        super().__init__(message)
        self.field = field
        self.message = message


# ---------------------------------------------------------------------------------
# Dates, times and the shop calendar
# ---------------------------------------------------------------------------------

def _as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


def fmt_date(value):
    d = _as_date(value)
    return f"{d.strftime('%a, %b')} {d.day}, {d.year}"


def fmt_time(hhmm):
    hour, minute = (int(part) for part in str(hhmm)[:5].split(":"))
    return f"{(hour % 12) or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"


def fmt_when(day, hhmm):
    return f"{fmt_date(day)} at {fmt_time(hhmm)}"


def slot_times():
    """Start times offered to customers, from opening time to the last slot that still fits."""
    rules = cfg.all_values()
    open_h, open_m = map(int, rules["appt_open"].split(":"))
    close_h, close_m = map(int, rules["appt_close"].split(":"))
    start = open_h * 60 + open_m
    end = close_h * 60 + close_m
    step = rules["appt_slot_min"]
    slots = []
    current = start
    while current + step <= end:
        slots.append(f"{current // 60:02d}:{current % 60:02d}")
        current += step
    return slots


def _closed_weekday_numbers():
    """Python weekday numbers (Monday=0) on which the shop is closed."""
    return {cfg.WEEKDAYS.index(day) for day in cfg.get("appt_closed_days")}


def is_closed_day(day):
    return day.weekday() in _closed_weekday_numbers() or day.isoformat() in cfg.get("appt_blocked_dates")


def schedule_error(date_text, time_text, admin=False):
    """Validate a date + time.  Returns (date, time_text, error_message_or_None)."""
    rules = cfg.all_values()
    try:
        day = datetime.strptime(str(date_text).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None, None, "Choose a valid date."
    today = date.today()

    if admin:
        if day < today:
            return None, None, "Choose a date that is not in the past."
        if day > today + timedelta(days=365):
            return None, None, "Choose a date within the next year."
    else:
        lead, advance = rules["appt_lead_days"], rules["appt_advance_days"]
        if day < today + timedelta(days=lead):
            if lead == 0:
                return None, None, "Choose today or a later date."
            return None, None, (f"Appointments need at least {lead} day{'s' if lead != 1 else ''} notice. "
                                f"The earliest date is {fmt_date(today + timedelta(days=lead))}.")
        if day > today + timedelta(days=advance):
            return None, None, f"Appointments can be booked up to {advance} days ahead."

    if day.weekday() in _closed_weekday_numbers():
        return None, None, f"The shop is closed on {cfg.WEEKDAY_LABELS[cfg.WEEKDAYS[day.weekday()]]}s."
    if day.isoformat() in rules["appt_blocked_dates"]:
        return None, None, f"The shop is closed on {fmt_date(day)}."

    time_text = str(time_text).strip()
    if time_text not in slot_times():
        return None, None, "Choose one of the available times."
    if day == today and time_text <= datetime.now().strftime("%H:%M"):
        return None, None, "That time has already passed today."
    return day, time_text, None


def _accepted_counts(cursor, start, end):
    """{date: number of accepted appointments} between two dates, inclusive."""
    cursor.execute(
        """SELECT scheduled_date, COUNT(*) AS n FROM appointments
           WHERE status='Accepted' AND scheduled_date >= %s AND scheduled_date <= %s
           GROUP BY scheduled_date""",
        (start, end),
    )
    return {_as_date(row["scheduled_date"]): int(row["n"]) for row in cursor.fetchall()}


def _is_busy(count):
    capacity = cfg.get("appt_max_per_day")
    return capacity > 0 and count >= capacity


def _next_free_day(counts, after, limit_days=75):
    """First open, not-busy date after ``after``.  Used to pre-fill the reschedule form."""
    day = _as_date(after)
    for _ in range(limit_days):
        day += timedelta(days=1)
        if day >= date.today() and not is_closed_day(day) and not _is_busy(counts.get(day, 0)):
            return day
    return _as_date(after) + timedelta(days=1)


def _device_label(row):
    return f"{row['device_type']} · {row['brand']}"


# ---------------------------------------------------------------------------------
# Customer dashboard
# ---------------------------------------------------------------------------------

def _customer_view(row):
    status = row["status"]
    sched_date, requested_date = _as_date(row["scheduled_date"]), _as_date(row["requested_date"])
    moved = (sched_date != requested_date) or (row["scheduled_time"] != row["requested_time"])
    return {
        "id": row["appointment_id"],
        "status": status,
        "status_class": STATUS_CLASS.get(status, "pending"),
        "device": _device_label(row),
        "category": row["issue_category"],
        "description": row["issue_description"],
        "scheduled_text": fmt_when(sched_date, row["scheduled_time"]),
        "requested_text": fmt_when(requested_date, row["requested_time"]),
        "moved": moved,
        "scheduled_date": sched_date.isoformat(),
        "scheduled_time": row["scheduled_time"],
        "admin_note": row["admin_note"],
        "customer_note": row["customer_note"],
        "awaiting_reply": status == "Reschedule Proposed",
        "can_cancel": status in ACTIVE_STATUSES,
        "is_active": status in ACTIVE_STATUSES,
    }


def customer_dashboard_context(user_id, form=None, errors=None):
    """Everything dashboard.html needs for the appointment section."""
    rules = cfg.all_values()
    today = date.today()
    first_day = today + timedelta(days=rules["appt_lead_days"])
    last_day = today + timedelta(days=rules["appt_advance_days"])
    context = {
        "appt_form": form or {},
        "appt_errors": errors or {},
        "appt_available": True,
        "appt_open": rules["appt_enabled"],
        "appointments": [],
        "devices": [],
        "issue_categories": ISSUE_CATEGORIES,
        "slots": [(value, fmt_time(value)) for value in slot_times()],
        "today": today.isoformat(),
        "min_date": first_day.isoformat(),
        "max_date": last_day.isoformat(),
        "closed_js_days": sorted((n + 1) % 7 for n in _closed_weekday_numbers()),  # JS: Sunday = 0
        "closed_names": [cfg.WEEKDAY_LABELS[d] for d in rules["appt_closed_days"]],
        "blocked_dates": rules["appt_blocked_dates"],
        "busy_dates": [],
        "open_hours_text": f"{fmt_time(rules['appt_open'])} to {fmt_time(rules['appt_close'])}",
        "open_count": 0,
        "max_open": rules["appt_max_open"],
    }
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT a.appointment_id, a.issue_category, a.issue_description,
                          a.requested_date, a.requested_time, a.scheduled_date, a.scheduled_time,
                          a.status, a.admin_note, a.customer_note, d.device_type, d.brand
                   FROM appointments a JOIN devices d ON d.device_id = a.device_id
                   WHERE a.user_id = %s
                   ORDER BY a.appointment_id DESC LIMIT 100""",
                (user_id,),
            )
            views = [_customer_view(row) for row in cursor.fetchall()]
            cursor.execute(
                "SELECT device_id, device_type, brand FROM devices WHERE user_id=%s ORDER BY device_id DESC",
                (user_id,),
            )
            context["devices"] = [
                {"id": row["device_id"], "label": _device_label(row)} for row in cursor.fetchall()
            ]
            counts = _accepted_counts(cursor, first_day, last_day)
        connection.rollback()
        context["busy_dates"] = sorted(day.isoformat() for day, n in counts.items() if _is_busy(n))
        # Open requests first (soonest first), then the closed ones (newest first).
        active = sorted((v for v in views if v["is_active"]),
                        key=lambda v: (v["scheduled_date"], v["scheduled_time"]))
        context["appointments"] = active + [v for v in views if not v["is_active"]]
        context["open_count"] = sum(1 for v in active if v["scheduled_date"] >= today.isoformat())
    except Exception:
        connection.rollback()
        current_app.logger.exception("Could not load the customer's appointments.")
        context["appt_available"] = False
    finally:
        connection.close()
    return context


def _form_dict():
    data = request.form.to_dict()
    data.pop("csrf_token", None)
    return data


def _login_required():
    """Returns (user_id, None) for a signed-in customer, or (None, response) to send back."""
    user_id = session.get("authenticated_user_id")
    if not user_id:
        return None, redirect(url_for("main.login"))
    if str(session.get("authenticated_role", "")).lower() == "admin":
        abort(403)  # admins review appointments; they do not book them
    return user_id, None


@main.route("/appointments/new", methods=["POST"])
def appointment_create():
    user_id, denied = _login_required()
    if denied is not None:
        return denied
    _require_session_csrf()

    form = request.form
    rules = cfg.all_values()
    errors = {}

    if not rules["appt_enabled"]:
        errors["Appointments"] = "New appointment requests are paused right now. Please try again later."

    # ---- device -------------------------------------------------------------------
    choice = "existing" if _value(form, "device_choice") == "existing" else "new"
    device_id = None
    device_type = brand = purchase_date = serial = ""
    if choice == "existing":
        try:
            device_id = int(_value(form, "device_id"))
        except ValueError:
            errors["Device"] = "Choose one of your saved devices, or add a new one."
    else:
        device_type = _value(form, "device_type")
        brand = _value(form, "device_brand")
        purchase_date = _value(form, "purchase_date")
        serial = _value(form, "serial_number")
        if device_type not in {"Laptop", "Desktop"}:
            errors["Device Type"] = "Select Laptop or Desktop."
        if not 2 <= len(brand) <= 50 or not re.fullmatch(r"[A-Za-z0-9]+(?:[ -][A-Za-z0-9]+)*", brand):
            errors["Device Brand"] = "Device Brand must contain 2–50 letters, numbers, spaces, or hyphens."
        if purchase_date:
            try:
                if datetime.strptime(purchase_date, "%Y-%m-%d").date() > date.today():
                    errors["Device Purchase Date"] = "Purchase date cannot be in the future."
            except ValueError:
                errors["Device Purchase Date"] = "Enter a valid purchase date."
        if len(serial) > 100:
            errors["Serial Number"] = "Serial number cannot exceed 100 characters."

    # ---- problem ------------------------------------------------------------------
    category = _value(form, "issue_category")
    if category not in ISSUE_CATEGORIES:
        errors["Problem Type"] = "Select the kind of problem."
    description = _value(form, "issue_description")
    if not 10 <= len(description) <= 1000:
        errors["Problem Description"] = "Describe the problem in 10 to 1000 characters."

    # ---- schedule -----------------------------------------------------------------
    day, slot, schedule_problem = schedule_error(_value(form, "appt_date"), _value(form, "appt_time"))
    if schedule_problem:
        errors["Preferred Date and Time"] = schedule_problem

    serial_ciphertext = serial_nonce = None
    if choice == "new" and serial and "Serial Number" not in errors:
        try:
            serial_ciphertext, serial_nonce = _encrypt_serial(serial)
        except RuntimeError:
            current_app.logger.exception("Serial number could not be encrypted.")
            errors["Serial Number"] = ("The serial number cannot be stored right now. "
                                       "Leave it blank or ask the administrator.")

    if errors:
        return _render_dashboard(user_id, _form_dict(), errors, 400)

    username = session.get("authenticated_username")
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT COUNT(*) AS n FROM appointments
                   WHERE user_id=%s AND status IN ('Pending','Accepted','Reschedule Proposed')
                     AND scheduled_date >= %s""",
                (user_id, date.today()),
            )
            if int(cursor.fetchone()["n"]) >= rules["appt_max_open"]:
                raise _Invalid("Appointments",
                               f"You already have {rules['appt_max_open']} open appointments. "
                               "Cancel one or wait until it is finished before booking another.")

            if choice == "existing":
                cursor.execute("SELECT device_id FROM devices WHERE device_id=%s AND user_id=%s",
                               (device_id, user_id))
                if not cursor.fetchone():
                    raise _Invalid("Device", "That device was not found on your account.")
            else:
                cursor.execute(
                    """INSERT INTO devices (user_id, device_type, brand, purchase_date,
                                            serial_ciphertext, serial_nonce)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (user_id, device_type, brand, purchase_date or None,
                     serial_ciphertext, serial_nonce),
                )
                device_id = cursor.lastrowid

            cursor.execute(
                """INSERT INTO appointments
                   (user_id, device_id, issue_category, issue_description,
                    requested_date, requested_time, scheduled_date, scheduled_time, status)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'Pending')""",
                (user_id, device_id, category, description, day, slot, day, slot),
            )
            appointment_id = cursor.lastrowid
            _log_activity(cursor, "APPOINTMENT_CREATED", user_id, username,
                          f"Appointment #{appointment_id} requested for {day.isoformat()} {slot}.")
        connection.commit()
    except _Invalid as problem:
        connection.rollback()
        return _render_dashboard(user_id, _form_dict(), {problem.field: problem.message}, 400)
    except Exception:
        connection.rollback()
        current_app.logger.exception("Appointment could not be saved.")
        return _render_dashboard(user_id, _form_dict(),
                                 {"Appointment": "Your request could not be saved. Please try again later."}, 500)
    finally:
        connection.close()

    flash(f"Appointment #{appointment_id} sent. An administrator will review it and you will see "
          "the decision here.", "success")
    return redirect(url_for("main.dashboard") + "#appointments")


@main.route("/appointments/<int:appointment_id>/respond", methods=["POST"])
def appointment_respond(appointment_id):
    """Customer answers a proposed date, or cancels."""
    user_id, denied = _login_required()
    if denied is not None:
        return denied
    _require_session_csrf()

    action = _value(request.form, "action")
    note = _value(request.form, "note")[:500] or None
    username = session.get("authenticated_username")
    if action not in {"accept", "counter", "cancel"}:
        abort(400)

    new_day = new_slot = None
    if action == "counter":
        new_day, new_slot, problem = schedule_error(_value(request.form, "appt_date"),
                                                    _value(request.form, "appt_time"))
        if problem:
            flash(problem, "danger")
            return redirect(url_for("main.dashboard") + "#appointments")

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            if action == "accept":
                cursor.execute(
                    """UPDATE appointments SET status='Accepted', customer_note=%s
                       WHERE appointment_id=%s AND user_id=%s AND status='Reschedule Proposed'""",
                    (note, appointment_id, user_id))
                event, message = "APPOINTMENT_CUSTOMER_REPLY", "You approved the new schedule. See you then!"
                detail = f"Customer approved the proposed schedule for appointment #{appointment_id}."
            elif action == "counter":
                cursor.execute(
                    """UPDATE appointments SET status='Pending', scheduled_date=%s, scheduled_time=%s,
                              customer_note=%s
                       WHERE appointment_id=%s AND user_id=%s AND status='Reschedule Proposed'""",
                    (new_day, new_slot, note, appointment_id, user_id))
                event = "APPOINTMENT_CUSTOMER_REPLY"
                message = "Your preferred date was sent to the shop for review."
                detail = (f"Customer asked for {new_day.isoformat()} {new_slot} "
                          f"on appointment #{appointment_id}.")
            else:
                cursor.execute(
                    """UPDATE appointments SET status='Cancelled', customer_note=%s
                       WHERE appointment_id=%s AND user_id=%s
                         AND status IN ('Pending','Accepted','Reschedule Proposed')""",
                    (note, appointment_id, user_id))
                event, message = "APPOINTMENT_CANCELLED", "Your appointment was cancelled."
                detail = f"Customer cancelled appointment #{appointment_id}."
            changed = cursor.rowcount
            if changed:
                _log_activity(cursor, event, user_id, username, detail)
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Customer appointment reply failed.")
        flash("Your reply could not be saved. Please try again.", "danger")
        return redirect(url_for("main.dashboard") + "#appointments")
    finally:
        connection.close()

    if changed:
        flash(message, "success")
    else:
        flash("That appointment can no longer be changed.", "warning")
    return redirect(url_for("main.dashboard") + "#appointments")


# ---------------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------------

def admin_overview():
    """Small summary shown on the admin security dashboard."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT status, COUNT(*) AS n FROM appointments GROUP BY status")
            totals = {row["status"]: int(row["n"]) for row in cursor.fetchall()}
            cursor.execute(
                """SELECT a.appointment_id, a.scheduled_date, a.scheduled_time, a.issue_category,
                          u.first_name, u.family_name, d.device_type, d.brand
                   FROM appointments a
                   JOIN users u ON u.id_number = a.user_id
                   JOIN devices d ON d.device_id = a.device_id
                   WHERE a.status='Accepted' AND a.scheduled_date >= %s
                   ORDER BY a.scheduled_date, a.scheduled_time LIMIT 5""",
                (date.today(),),
            )
            upcoming = [{
                "id": row["appointment_id"],
                "when": fmt_when(row["scheduled_date"], row["scheduled_time"]),
                "customer": f"{row['first_name']} {row['family_name']}",
                "device": _device_label(row),
                "category": row["issue_category"],
            } for row in cursor.fetchall()]
        connection.rollback()
        return {
            "pending": totals.get("Pending", 0),
            "awaiting": totals.get("Reschedule Proposed", 0),
            "upcoming": upcoming,
        }
    finally:
        connection.close()


def _admin_card(row, counts):
    status = row["status"]
    sched_date = _as_date(row["scheduled_date"])
    requested_date = _as_date(row["requested_date"])
    # Only ACCEPTED bookings use up a day's capacity.  A pending request on a day that
    # has already reached capacity cannot be accepted without "Accept anyway".
    day_count = counts.get(sched_date, 0)
    name = " ".join(part for part in (row["first_name"], row["family_name"]) if part)
    return {
        "id": row["appointment_id"],
        "status": status,
        "status_class": STATUS_CLASS.get(status, "pending"),
        "customer": name,
        "email": row["email"],
        "phone": row["contact_number"],
        "prefers": row["preferred_contact_method"],
        "device": _device_label(row),
        "purchase_date": fmt_date(row["purchase_date"]) if row["purchase_date"] else None,
        "serial": _decrypt_serial(row["serial_ciphertext"], row["serial_nonce"]),
        "category": row["issue_category"],
        "description": row["issue_description"],
        "requested_text": fmt_when(requested_date, row["requested_time"]),
        "scheduled_text": fmt_when(sched_date, row["scheduled_time"]),
        "scheduled_date": sched_date.isoformat(),
        "scheduled_time": row["scheduled_time"],
        "customer_moved": status == "Pending" and (
            sched_date != requested_date or row["scheduled_time"] != row["requested_time"]),
        "admin_note": row["admin_note"],
        "customer_note": row["customer_note"],
        "sent_text": fmt_date(row["created_at"]),
        "day_count": day_count,
        "day_busy": _is_busy(day_count),
        "capacity": cfg.get("appt_max_per_day"),
        "suggest_date": _next_free_day(counts, sched_date).isoformat(),
        "can_accept": status == "Pending",
        "can_reschedule": status in ACTIVE_STATUSES,
        "can_decline": status in ACTIVE_STATUSES,
        "can_complete": status == "Accepted",
    }


@main.route("/admin/appointments")
def admin_appointments():
    denied = _require_admin()
    if denied is not None:
        return denied

    view = request.args.get("view", "pending")
    if view not in {key for key, _label in ADMIN_VIEWS}:
        view = "pending"
    today = date.today()
    rules = cfg.all_values()

    queries = {
        "pending": ("a.status = 'Pending'", (), "a.scheduled_date, a.scheduled_time"),
        "upcoming": ("a.status = 'Accepted' AND a.scheduled_date >= %s", (today,),
                     "a.scheduled_date, a.scheduled_time"),
        "awaiting": ("a.status = 'Reschedule Proposed'", (), "a.scheduled_date, a.scheduled_time"),
        "history": ("(a.status IN ('Completed','Declined','Cancelled') "
                    "OR (a.status = 'Accepted' AND a.scheduled_date < %s))", (today,),
                    "a.scheduled_date DESC, a.scheduled_time DESC"),
    }
    where, params, order = queries[view]

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT status, COUNT(*) AS n FROM appointments GROUP BY status")
            totals = {row["status"]: int(row["n"]) for row in cursor.fetchall()}
            cursor.execute("SELECT COUNT(*) AS n FROM appointments WHERE status='Accepted' AND scheduled_date >= %s",
                           (today,))
            upcoming_total = int(cursor.fetchone()["n"])
            cursor.execute(
                f"""SELECT a.appointment_id, a.issue_category, a.issue_description,
                           a.requested_date, a.requested_time, a.scheduled_date, a.scheduled_time,
                           a.status, a.admin_note, a.customer_note, a.created_at,
                           u.first_name, u.family_name, u.email, u.contact_number,
                           u.preferred_contact_method,
                           d.device_type, d.brand, d.purchase_date,
                           d.serial_ciphertext, d.serial_nonce
                    FROM appointments a
                    JOIN users u ON u.id_number = a.user_id
                    JOIN devices d ON d.device_id = a.device_id
                    WHERE {where}
                    ORDER BY {order} LIMIT 200""",
                params,
            )
            rows = cursor.fetchall()
            counts = _accepted_counts(cursor, today, today + timedelta(days=75))
        connection.rollback()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Admin appointments page failed.")
        abort(500)
    finally:
        connection.close()

    history_total = (totals.get("Completed", 0) + totals.get("Declined", 0) + totals.get("Cancelled", 0))
    tab_counts = {
        "pending": totals.get("Pending", 0),
        "upcoming": upcoming_total,
        "awaiting": totals.get("Reschedule Proposed", 0),
        "history": history_total,
    }

    capacity = rules["appt_max_per_day"]
    strip = []
    for offset in range(14):
        day = today + timedelta(days=offset)
        count = counts.get(day, 0)
        if is_closed_day(day):
            state = "closed"
        elif _is_busy(count):
            state = "busy"
        elif capacity and count >= max(1, capacity * 2 // 3):
            state = "filling"
        else:
            state = "open"
        strip.append({"label": day.strftime("%a"), "day": day.day, "month": day.strftime("%b"),
                      "count": count, "state": state})

    return render_template(
        "admin_appointments.html",
        cards=[_admin_card(row, counts) for row in rows],
        view=view,
        views=[(key, label, tab_counts[key]) for key, label in ADMIN_VIEWS],
        strip=strip,
        capacity=capacity,
        slots=[(value, fmt_time(value)) for value in slot_times()],
        today=today.isoformat(),
        closed_js_days=sorted((n + 1) % 7 for n in _closed_weekday_numbers()),
        closed_names=[cfg.WEEKDAY_LABELS[d] for d in rules["appt_closed_days"]],
        blocked_dates=rules["appt_blocked_dates"],
        appt_open=rules["appt_enabled"],
    )


@main.route("/admin/appointments/<int:appointment_id>/decide", methods=["POST"])
def admin_appointment_decide(appointment_id):
    denied = _require_admin()
    if denied is not None:
        return denied
    _require_session_csrf()

    action = _value(request.form, "action")
    note = _value(request.form, "note")[:500]
    force = _value(request.form, "force") == "1"
    back = url_for("main.admin_appointments", view=_value(request.form, "view") or "pending")
    admin_id = session.get("authenticated_user_id")
    admin_name = session.get("authenticated_username")
    if action not in {"accept", "reschedule", "decline", "complete"}:
        abort(400)

    new_day = new_slot = None
    if action == "reschedule":
        if not note:
            flash("Write a short reason for the customer, for example “the shop is fully booked that day”.", "danger")
            return redirect(back)
        new_day, new_slot, problem = schedule_error(_value(request.form, "appt_date"),
                                                    _value(request.form, "appt_time"), admin=True)
        if problem:
            flash(problem, "danger")
            return redirect(back)
    if action == "decline" and not note:
        flash("Write a short reason so the customer knows why the request was declined.", "danger")
        return redirect(back)

    connection = get_db_connection()
    appt = None
    outcome = None
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT a.appointment_id, a.status, a.scheduled_date, a.scheduled_time,
                          a.requested_date, a.requested_time, a.issue_category,
                          u.first_name, u.email, d.device_type, d.brand
                   FROM appointments a
                   JOIN users u ON u.id_number = a.user_id
                   JOIN devices d ON d.device_id = a.device_id
                   WHERE a.appointment_id = %s""",
                (appointment_id,),
            )
            appt = cursor.fetchone()
            if not appt:
                connection.rollback()
                abort(404)
            sched_date = _as_date(appt["scheduled_date"])

            if action == "accept":
                counts = _accepted_counts(cursor, sched_date, sched_date)
                if _is_busy(counts.get(sched_date, 0)) and not force:
                    raise _Invalid("busy", f"{fmt_date(sched_date)} already has "
                                           f"{cfg.get('appt_max_per_day')} accepted appointments. "
                                           "Propose another date, or tick “Accept anyway”.")
                cursor.execute(
                    """UPDATE appointments SET status='Accepted', admin_note=%s,
                              reviewed_by=%s, reviewed_at=%s
                       WHERE appointment_id=%s AND status='Pending'""",
                    (note or None, admin_id, datetime.now(), appointment_id))
                event = "APPOINTMENT_ACCEPTED"
                detail = f"Admin accepted appointment #{appointment_id} for {sched_date.isoformat()} {appt['scheduled_time']}."
                outcome = "accepted"
            elif action == "reschedule":
                if new_day == sched_date and new_slot == appt["scheduled_time"]:
                    raise _Invalid("same", "Choose a different date or time than the current one.")
                cursor.execute(
                    """UPDATE appointments SET status='Reschedule Proposed', scheduled_date=%s,
                              scheduled_time=%s, admin_note=%s, reviewed_by=%s, reviewed_at=%s
                       WHERE appointment_id=%s AND status IN ('Pending','Accepted','Reschedule Proposed')""",
                    (new_day, new_slot, note, admin_id, datetime.now(), appointment_id))
                event = "APPOINTMENT_RESCHEDULED"
                detail = (f"Admin proposed {new_day.isoformat()} {new_slot} for appointment "
                          f"#{appointment_id} (was {sched_date.isoformat()} {appt['scheduled_time']}).")
                outcome = "rescheduled"
            elif action == "decline":
                cursor.execute(
                    """UPDATE appointments SET status='Declined', admin_note=%s,
                              reviewed_by=%s, reviewed_at=%s
                       WHERE appointment_id=%s AND status IN ('Pending','Accepted','Reschedule Proposed')""",
                    (note, admin_id, datetime.now(), appointment_id))
                event = "APPOINTMENT_DECLINED"
                detail = f"Admin declined appointment #{appointment_id}."
                outcome = "declined"
            else:
                cursor.execute(
                    """UPDATE appointments SET status='Completed', reviewed_by=%s, reviewed_at=%s
                       WHERE appointment_id=%s AND status='Accepted'""",
                    (admin_id, datetime.now(), appointment_id))
                event = "APPOINTMENT_COMPLETED"
                detail = f"Admin marked appointment #{appointment_id} as completed."
                outcome = "completed"

            if cursor.rowcount == 0:
                raise _Invalid("stale", "That appointment was already updated. The list has been refreshed.")
            _log_activity(cursor, event, admin_id, admin_name, detail)
        connection.commit()
    except _Invalid as problem:
        connection.rollback()
        flash(problem.message, "danger" if problem.field != "stale" else "warning")
        return redirect(back)
    except Exception as error:
        connection.rollback()
        if getattr(error, "code", None) in (404, 403, 400):
            raise
        current_app.logger.exception("Admin appointment decision failed.")
        flash("The change could not be saved. Please try again.", "danger")
        return redirect(back)
    finally:
        connection.close()

    _notify_customer(appt, outcome, note, new_day, new_slot)
    messages = {
        "accepted": f"Appointment #{appointment_id} accepted.",
        "rescheduled": f"New date proposed for appointment #{appointment_id}. "
                       "It becomes final when the customer approves it.",
        "declined": f"Appointment #{appointment_id} declined.",
        "completed": f"Appointment #{appointment_id} marked as completed.",
    }
    flash(messages[outcome], "success")
    return redirect(back)


def _notify_customer(appt, outcome, note, new_day, new_slot):
    """Email the customer about the admin's decision (can be switched off in Settings).

    Never raises: a mail problem must not turn a saved decision into an error page.
    """
    try:
        if outcome == "completed" or not cfg.get("notify_email") or not appt.get("email"):
            return
        when_now = fmt_when(appt["scheduled_date"], appt["scheduled_time"])
        if outcome == "accepted":
            headline, detail = "Your repair appointment was accepted.", f"When: {when_now}"
        elif outcome == "rescheduled":
            headline = "The shop would like to move your repair appointment."
            detail = (f"Proposed time: {fmt_when(new_day, new_slot)}\n"
                      f"(You asked for: {fmt_when(appt['requested_date'], appt['requested_time'])})\n\n"
                      "Please open your RepairHub dashboard to approve this time, choose another date, or cancel.")
        else:
            headline, detail = "Your repair appointment request could not be accepted.", f"Requested: {when_now}"
        body = (f"Hello {appt['first_name']},\n\n{headline}\n\n"
                f"Appointment #{appt['appointment_id']}\n"
                f"Device: {_device_label(appt)}\n"
                f"Problem: {appt['issue_category']}\n"
                f"{detail}\n")
        if note:
            body += f"\nMessage from the shop: {note}\n"
        body += "\nYou can see the latest status on your RepairHub dashboard.\n"
        _send_notification_email(appt["email"], f"RepairHub appointment #{appt['appointment_id']}: {outcome}", body)
    except Exception:
        current_app.logger.exception("Could not prepare the appointment notification email.")
