"""RepairHub system settings.

Every rule that used to be a number buried in the code now lives in ``SEED``
below (the same idea as the ``$SEED`` array in the PHP system).  ``SEED`` only
holds the DEFAULTS.  The administrator changes the live values from
``Admin > Settings``; those changes are stored in the ``system_settings`` table
and win over the defaults.  A key that is not in the table simply uses its
default, so you can add a new setting to ``SEED`` at any time and it works
immediately -- no migration needed.

Read a value anywhere in Python with::

    from app import settings as cfg
    cfg.get("pass_min")          # -> 8

and in any template with ``{{ cfg.pass_min }}``.

How to add a new setting
------------------------
1. Add one entry to ``SEED`` (copy a neighbour).
2. Use ``cfg.get("your_key")`` where the value is needed.
That is all: the admin page builds its form from this catalogue.
"""
import logging
import re
import threading
import time
from datetime import datetime

from database import get_db_connection

log = logging.getLogger(__name__)

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WEEKDAY_LABELS = {"mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday",
                  "fri": "Friday", "sat": "Saturday", "sun": "Sunday"}

# (group id, title, one-line description) -- the order is the order on the admin page.
GROUPS = [
    ("accounts", "Accounts and passwords",
     "Rules applied when someone registers or sets a new password."),
    ("signin", "Sign-in security",
     "Lockouts, IP blocking and automatic sign-out."),
    ("otp", "Email verification codes",
     "How long a code lives and how often it can be re-sent."),
    ("remember", "Remember this device",
     "The \"Remember me\" tick box on the login page."),
    ("appointments", "Appointments",
     "Opening hours, capacity and booking rules for repair appointments."),
    ("notify", "Notifications",
     "Emails sent to customers about their appointments."),
]

# type: int | bool | time | weekdays | dates
SEED = {
    # ---- Accounts and passwords -------------------------------------------------
    "user_min": dict(group="accounts", type="int", default=6, min=3, max=50,
                     label="Username: minimum length", unit="characters"),

    "user_max": dict(group="accounts", type="int", default=20, min=6, max=50,
                     label="Username: maximum length", unit="characters",
                     help="The database column holds up to 50 characters."),

    "pass_min": dict(group="accounts", type="int", default=8, min=6, max=64,
                     label="Password: minimum length", unit="characters"),

    "pass_max": dict(group="accounts", type="int", default=64, min=8, max=128,
                     label="Password: maximum length", unit="characters"),

    "pass_kinds": dict(group="accounts", type="int", default=3, min=1, max=4,
                       label="Password: character types required", unit="of 4",
                       help="Types are uppercase, lowercase, numbers and symbols."),

    "pass_history": dict(group="accounts", type="int", default=3, min=0, max=10,
                         label="Passwords that cannot be reused", unit="last passwords",
                         help="0 only blocks re-using the current password."),

    "name_max": dict(group="accounts", type="int", default=50, min=10, max=50,
                     label="Name fields: maximum length", unit="characters",
                     help="First, middle and family name. The database column holds up to 50."),

    "min_age": dict(group="accounts", type="int", default=18, min=0, max=100,
                    label="Minimum age to register", unit="years"),

    # ---- Sign-in security -------------------------------------------------------
    "forgot_after": dict(group="signin", type="int", default=2, min=1, max=10,
                         label="Show \"Forgot password?\" after", unit="failed sign-ins"),

    "lock_step": dict(group="signin", type="int", default=3, min=1, max=10,
                      label="Failed attempts per lockout level", unit="attempts",
                      help="3 means: level 1 after 3 failures, level 2 after 6, level 3 after 9."),

    "lock_1": dict(group="signin", type="int", default=15, min=1, max=86400,
                   label="Lockout level 1", unit="seconds"),

    "lock_2": dict(group="signin", type="int", default=30, min=1, max=86400,
                   label="Lockout level 2", unit="seconds"),

    "lock_3": dict(group="signin", type="int", default=60, min=1, max=86400,
                   label="Lockout level 3", unit="seconds"),

    "fail_reset_min": dict(group="signin", type="int", default=5, min=1, max=1440,
                           label="Reset failed-attempt counter after", unit="minutes",
                           help="If an account has no failed sign-in for this long (and is not locked), its attempts-left counter starts over."),

    "ip_thresh": dict(group="signin", type="int", default=10, min=2, max=1000,
                      label="Block an IP address after", unit="failed attempts"),

    "ip_window_min": dict(group="signin", type="int", default=10, min=1, max=1440,
                          label="...counted within the last", unit="minutes"),

    "ip_block_min": dict(group="signin", type="int", default=10, min=1, max=1440,
                         label="IP block lasts", unit="minutes"),

    "idle_seconds": dict(group="signin", type="int", default=15 * 60, min=10, max=86400,
                         label="Sign out after being idle for", unit="seconds",
                         help="900 = 15 minutes."),

    # ---- Email verification codes -----------------------------------------------
    "otp_min": dict(group="otp", type="int", default=5, min=1, max=60,
                    label="Code expires after", unit="minutes"),

    "otp_resend_wait": dict(group="otp", type="int", default=60, min=10, max=3600,
                            label="Wait before a code can be re-sent", unit="seconds"),

    "otp_max_resends": dict(group="otp", type="int", default=3, min=1, max=10,
                            label="Re-sends allowed per window", unit="re-sends"),

    "otp_window_min": dict(group="otp", type="int", default=15, min=1, max=240,
                           label="Re-send window", unit="minutes"),

    # ---- Remember this device ---------------------------------------------------
    "remember_days": dict(group="remember", type="int", default=7, min=0, max=90,
                          label="Skip the email code on a remembered device for", unit="days",
                          help="0 turns the \"Remember me\" option off completely."),

    "remember_max_devices": dict(group="remember", type="int", default=5, min=1, max=20,
                                 label="Remembered devices kept per account", unit="devices"),

    # ---- Appointments -----------------------------------------------------------
    "appt_enabled": dict(group="appointments", type="bool", default=True,
                         label="Accept new appointment requests",
                         help="Turn off to pause booking (for example during a shop closure)."),

    "appt_open": dict(group="appointments", type="time", default="09:00",
                      label="Shop opens"),

    "appt_close": dict(group="appointments", type="time", default="17:00",
                       label="Shop closes"),

    "appt_slot_min": dict(group="appointments", type="int", default=60, min=15, max=240,
                          label="Appointment slot length", unit="minutes"),

    "appt_max_per_day": dict(group="appointments", type="int", default=6, min=0, max=500,
                             label="Accepted appointments per day (capacity)", unit="per day",
                             help="When a day reaches this number it is marked busy. 0 = no limit."),

    "appt_lead_days": dict(group="appointments", type="int", default=1, min=0, max=60,
                           label="Earliest booking: days from today", unit="days",
                           help="1 means customers cannot book for today."),

    "appt_advance_days": dict(group="appointments", type="int", default=60, min=1, max=365,
                              label="Latest booking: days from today", unit="days"),

    "appt_max_open": dict(group="appointments", type="int", default=3, min=1, max=50,
                          label="Open appointments per customer", unit="at a time",
                          help="Pending, accepted or waiting for the customer to reply."),

    "appt_closed_days": dict(group="appointments", type="weekdays", default=["sun"],
                             label="Days the shop is closed every week"),

    "appt_blocked_dates": dict(group="appointments", type="dates", default=[],
                               label="Extra closed dates (holidays)",
                               help="One date per line as YYYY-MM-DD, for example 2026-12-25."),

    # ---- Notifications ----------------------------------------------------------
    "notify_email": dict(group="notify", type="bool", default=True,
                         label="Email customers when an appointment is accepted, moved or declined"),
}

# ---------------------------------------------------------------------------------
# Parsing, normalising and validating
# ---------------------------------------------------------------------------------

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def humanize_seconds(total):
    """900 -> '15 minutes', 90 -> '90 seconds', 3600 -> '1 hour'."""
    total = int(total)
    if total % 3600 == 0:
        n = total // 3600
        return f"{n} hour{'s' if n != 1 else ''}"
    if total % 60 == 0:
        n = total // 60
        return f"{n} minute{'s' if n != 1 else ''}"
    return f"{total} second{'s' if total != 1 else ''}"


def _split_list(raw):
    return [part.strip() for part in re.split(r"[,\s;]+", raw or "") if part.strip()]


def parse(key, raw):
    """Turn form/DB text into a typed value.  Returns (value, error_message_or_None)."""
    spec = SEED[key]
    kind = spec["type"]
    label = spec["label"]

    if kind == "int":
        text = str(raw if raw is not None else "").strip()
        if not re.fullmatch(r"-?\d+", text):
            return None, f"{label}: enter a whole number."
        number = int(text)
        if not spec["min"] <= number <= spec["max"]:
            return None, f"{label}: must be between {spec['min']} and {spec['max']}."
        return number, None

    if kind == "bool":
        text = str(raw if raw is not None else "").strip().lower()
        if text in {"1", "true", "yes", "on"}:
            return True, None
        if text in {"0", "false", "no", "off", ""}:
            return False, None
        return None, f"{label}: choose Yes or No."

    if kind == "time":
        text = str(raw or "").strip()
        if not _TIME_RE.match(text):
            return None, f"{label}: use the 24-hour format HH:MM, for example 09:00."
        return text, None

    if kind == "weekdays":
        items = raw if isinstance(raw, (list, tuple)) else _split_list(raw)
        days = []
        for item in items:
            item = str(item).strip().lower()[:3]
            if item not in WEEKDAYS:
                return None, f"{label}: unknown day '{item}'."
            if item not in days:
                days.append(item)
        if len(days) >= 7:
            return None, f"{label}: the shop must be open at least one day a week."
        return sorted(days, key=WEEKDAYS.index), None

    if kind == "dates":
        items = raw if isinstance(raw, (list, tuple)) else _split_list(raw)
        dates = []
        for item in items:
            item = str(item).strip()
            if not _DATE_RE.match(item):
                return None, f"{label}: '{item}' is not a date in the form YYYY-MM-DD."
            try:
                datetime.strptime(item, "%Y-%m-%d")
            except ValueError:
                return None, f"{label}: '{item}' is not a real calendar date."
            if item not in dates:
                dates.append(item)
        return sorted(dates), None

    return None, f"{label}: unsupported setting type."


def serialise(key, value):
    """Typed value -> the text stored in the database."""
    kind = SEED[key]["type"]
    if kind == "bool":
        return "1" if value else "0"
    if kind in ("weekdays", "dates"):
        return ",".join(value)
    return str(value)


def validate_together(values):
    """Rules that involve more than one setting.  Returns a list of error messages."""
    errors = []
    if values["user_min"] > values["user_max"]:
        errors.append("Username minimum length cannot be larger than the maximum length.")
    if values["pass_min"] > values["pass_max"]:
        errors.append("Password minimum length cannot be larger than the maximum length.")
    if values["appt_open"] >= values["appt_close"]:
        errors.append("The shop must open before it closes.")
    else:
        open_h, open_m = map(int, values["appt_open"].split(":"))
        close_h, close_m = map(int, values["appt_close"].split(":"))
        minutes = (close_h * 60 + close_m) - (open_h * 60 + open_m)
        if values["appt_slot_min"] > minutes:
            errors.append("The slot length is longer than the opening hours.")
    if values["appt_lead_days"] >= values["appt_advance_days"]:
        errors.append("The earliest booking day must come before the latest booking day.")
    return errors


# ---------------------------------------------------------------------------------
# Reading values (cached for a few seconds so pages stay fast)
# ---------------------------------------------------------------------------------

_CACHE_SECONDS = 5
_lock = threading.Lock()
_cache = {"loaded_at": 0.0, "values": None}


def defaults():
    return {key: (list(spec["default"]) if isinstance(spec["default"], list) else spec["default"])
            for key, spec in SEED.items()}


def _read_overrides():
    """Rows from system_settings, or None when the database cannot be read."""
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT setting_key, setting_value FROM system_settings")
            rows = cursor.fetchall()
        connection.rollback()
        return {row["setting_key"]: row["setting_value"] for row in rows}
    except Exception:
        log.warning("Could not read system_settings; using the last known values.", exc_info=True)
        return None
    finally:
        if connection:
            connection.close()


def _build(overrides):
    values = defaults()
    for key, raw in (overrides or {}).items():
        if key not in SEED:
            continue            # setting was removed from SEED; ignore the old row
        value, error = parse(key, raw)
        if error is None:
            values[key] = value  # a corrupted row falls back to the default
    return values


def all_values():
    """Dict of every setting as typed values."""
    now = time.monotonic()
    with _lock:
        fresh = _cache["values"] is not None and now - _cache["loaded_at"] < _CACHE_SECONDS
        if fresh:
            return dict(_cache["values"])
    overrides = _read_overrides()
    with _lock:
        if overrides is not None:
            _cache["values"] = _build(overrides)
        elif _cache["values"] is None:
            _cache["values"] = defaults()
        _cache["loaded_at"] = now
        return dict(_cache["values"])


def get(key):
    if key not in SEED:
        raise KeyError(f"Unknown setting: {key}")
    return all_values()[key]


def invalidate():
    with _lock:
        _cache["values"] = None
        _cache["loaded_at"] = 0.0


def lock_tiers():
    values = all_values()
    return {1: values["lock_1"], 2: values["lock_2"], 3: values["lock_3"]}


def password_policy_error(password):
    """Shared by registration and the change-password page."""
    values = all_values()
    low, high, kinds = values["pass_min"], values["pass_max"], values["pass_kinds"]
    if not low <= len(password) <= high:
        return f"Password must contain {low} to {high} characters."
    found = sum((
        bool(re.search(r"[a-z]", password)),
        bool(re.search(r"[A-Z]", password)),
        bool(re.search(r"\d", password)),
        bool(re.search(r"[^A-Za-z0-9]", password)),
    ))
    if found < kinds:
        return (f"Use at least {kinds} character type{'s' if kinds != 1 else ''}: "
                "uppercase, lowercase, numbers, and symbols.")
    return None


class TemplateAccessor:
    """``{{ cfg.pass_min }}`` in Jinja.  Extra read-only helpers are added below."""

    def __getattr__(self, name):
        values = all_values()
        if name in values:
            return values[name]
        if name == "idle_text":
            return humanize_seconds(values["idle_seconds"])
        if name == "idle_warn_ms":
            return max(1, values["idle_seconds"] - 60) * 1000
        if name == "otp_text":
            return humanize_seconds(values["otp_min"] * 60)
        if name == "resend_text":
            return humanize_seconds(values["otp_resend_wait"])
        if name == "window_text":
            return humanize_seconds(values["otp_window_min"] * 60)
        raise AttributeError(name)


# ---------------------------------------------------------------------------------
# For the admin page
# ---------------------------------------------------------------------------------

def catalogue(current=None):
    """Settings grouped for the admin form.  ``current`` overrides the live values."""
    live = all_values() if current is None else current
    grouped = []
    for group_id, title, description in GROUPS:
        fields = []
        for key, spec in SEED.items():
            if spec["group"] != group_id:
                continue
            fields.append(dict(spec, key=key, value=live.get(key, spec["default"]),
                               default_text=_display(key, spec["default"])))
        grouped.append(dict(id=group_id, title=title, description=description, fields=fields))
    return grouped


def _display(key, value):
    kind = SEED[key]["type"]
    if kind == "bool":
        return "Yes" if value else "No"
    if kind == "weekdays":
        return ", ".join(WEEKDAY_LABELS[d] for d in value) or "none"
    if kind == "dates":
        return ", ".join(value) or "none"
    unit = SEED[key].get("unit")
    return f"{value} {unit}" if unit else str(value)


def describe(key, value):
    """Short human text used in the audit log."""
    return _display(key, value)
