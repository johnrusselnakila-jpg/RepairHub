import base64
import hashlib
import json
from functools import wraps
import hmac
import io
import os
import re
import secrets
import smtplib
from datetime import date, datetime, timedelta
from email.message import EmailMessage

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from flask import (
    Blueprint, abort, current_app, jsonify, make_response, redirect,
    render_template, request, session, url_for
)
from PIL import Image, ImageDraw, ImageFont

from pymysql.err import ProgrammingError

from app import settings as cfg
from database import get_db_connection

main = Blueprint("main", __name__)
password_hasher = PasswordHasher()
# ============================================================
# AUTHENTICATED SESSION SECURITY
# ============================================================

@main.before_app_request
def enforce_session_idle_timeout():
    idle_limit = cfg.get("idle_seconds")
    # Keep the browser cookie alive a little longer than the idle rule, so the
    # server (not the cookie) decides when a session ends.
    current_app.permanent_session_lifetime = timedelta(seconds=idle_limit + 60)

    user_id = session.get("authenticated_user_id")

    if not user_id:
        return None

    # Do not count static file requests as user activity.
    if request.endpoint == "static":
        return None

    now = datetime.now().timestamp()
    last_activity = session.get("last_activity")

    try:
        last_activity = float(last_activity)
    except (TypeError, ValueError):
        last_activity = 0

    if not last_activity or now - last_activity >= idle_limit:
        username = session.get("authenticated_username")
        session.clear()
        _write_activity_event("SESSION_TIMEOUT", user_id, username,
                              f"Session ended after {cfg.humanize_seconds(idle_limit)} of inactivity.")
        return redirect(url_for("main.login", reason="idle"))

    session["last_activity"] = now
    return None


SECURITY_QUESTIONS = {
    1: "What was the name of your first pet?",
    2: "Who was your best friend in elementary school?",
    3: "Who was your favorite teacher in high school?",
    4: "What is your mother’s maiden first name?",
    5: "What street did you live on in Grade 1?",
    6: "What was the first song you learned by heart?",
    7: "What was the name of your elementary school?",
    8: "What dish did you cook for the first time?",
}


def _value(form, name):
    return form.get(name, "").strip()


def _is_title_case_place(value):
    for word in re.split(r"[ -]", value):
        if not word or not word[0].isupper():
            return False
        if len(word) > 1 and not word[1:].islower():
            return False
    return True


def validate_registration(form):
    """Check the registration form.  Limits come from Admin > Settings."""
    errors = {}
    rules = cfg.all_values()

    def error(field, message):
        errors.setdefault(field, message)

    id_number = _value(form, "id_number")
    if not re.fullmatch(r"\d{4}-\d{4}", id_number):
        error("ID Number", "ID Number must follow the format xxxx-xxxx.")

    first_name = _value(form, "first_name")
    middle_name = _value(form, "middle_name")
    family_name = _value(form, "family_name")
    name_max = rules["name_max"]

    for label, value, required in (
        ("First Name", first_name, True),
        ("Middle Name", middle_name, False),
        ("Family Name", family_name, True),
    ):
        if not value and not required:
            continue
        if not 2 <= len(value) <= name_max:
            error(label, f"{label} must contain 2 to {name_max} characters.")
        elif not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", value):
            error(label, f"{label} must contain letters and single spaces only.")
        elif value != value.title():
            error(label, f"{label} must use Title Case.")
        elif re.search(r"(.)\1\1", value, re.IGNORECASE):
            error(label, f"{label} cannot contain three identical consecutive letters.")

    extension = _value(form, "name_extension")
    extension_other = _value(form, "extension_other")
    if extension == "Other":
        if extension_other not in {"I", "II", "III", "IV", "IX", "X"}:
            error("Name Extension", "Enter I, II, III, IV, IX, or X.")
    elif extension not in {"", "Jr.", "Sr."}:
        error("Name Extension", "Select a valid name extension.")

    birthdate = _value(form, "birthdate")
    try:
        born = datetime.strptime(birthdate, "%Y-%m-%d").date()
        today = date.today()
        age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        if born > today:
            error("Birthdate", "Birthdate cannot be in the future.")
        elif age < rules["min_age"]:
            error("Birthdate", f"You must be at least {rules['min_age']} years old to register.")
    except ValueError:
        error("Birthdate", "Enter a valid birthdate.")

    street = _value(form, "street")
    if not 3 <= len(street) <= 50 or not re.fullmatch(
        r"[A-Za-z0-9]+(?:[ -][A-Za-z0-9]+)*", street
    ):
        error("Purok / Street", "Use 3–50 letters, numbers, single spaces, and hyphens.")

    for label, field in (
        ("Barangay", "barangay"), ("Municipality / City", "city"),
        ("Province", "province"), ("Country", "country")
    ):
        value = _value(form, field)
        if not 2 <= len(value) <= 50:
            error(label, f"{label} must contain 2 to 50 characters.")
        elif not re.fullmatch(r"[A-Za-z]+(?:[ -][A-Za-z]+)*", value):
            error(label, f"{label} may contain letters, single spaces, and hyphens only.")
        elif not _is_title_case_place(value):
            error(label, f"{label} must use Title Case.")

    if not re.fullmatch(r"\d{4}", _value(form, "zip_code")):
        error("ZIP Code", "ZIP Code must contain exactly 4 digits.")

    email = _value(form, "email").lower()
    if len(email) > 100 or not re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email
    ):
        error("Email", "Enter a valid email address.")

    username = _value(form, "username")
    umin, umax = rules["user_min"], rules["user_max"]
    if not re.fullmatch(rf"[A-Za-z][A-Za-z0-9]{{{umin - 1},{umax - 1}}}", username):
        error("Username", f"Username must be {umin}–{umax} characters, start with a letter, "
                          "and contain only letters and numbers.")

    password = form.get("password", "")
    policy_error = cfg.password_policy_error(password)
    if policy_error:
        error("Password", policy_error)
    if password != form.get("confirm_password", ""):
        error("Confirm Password", "Passwords do not match.")

    # Device details are NOT collected at registration any more: the customer
    # enters them on the appointment form in the dashboard.

    contact = _value(form, "contact_number")
    if not re.fullmatch(r"09\d{9}", contact):
        error("Contact Number", "Contact Number must contain 11 digits and start with 09.")
    if _value(form, "preferred_contact_method") not in {"Email", "Contact Number"}:
        error("Preferred Contact Method", "Select Email or Contact Number.")
    if _value(form, "privacy_consent") != "yes":
        error("Privacy Consent", "You must agree to the Privacy Notice.")

    selected_question_ids = []
    for slot in range(1, 4):
        question_field = f"question_{slot}"
        answer_field = f"answer_{slot}"
        raw_question_id = _value(form, question_field)

        try:
            question_id = int(raw_question_id)
        except (TypeError, ValueError):
            question_id = None

        if question_id not in SECURITY_QUESTIONS:
            error(f"Security Question {slot}", "Select a valid security question.")
        else:
            selected_question_ids.append(question_id)

        answer = _value(form, answer_field)
        if not 2 <= len(answer) <= 50:
            error(f"Security Answer {slot}", "Answer must contain 2 to 50 characters.")
        elif not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", answer):
            error(f"Security Answer {slot}", "Use letters and single spaces only.")

    if len(selected_question_ids) != len(set(selected_question_ids)):
        error("Security Questions", "Choose three different security questions.")

    return errors


def _get_serial_key():
    raw = os.getenv("SERIAL_ENCRYPTION_KEY", "").strip()
    if not raw:
        raise RuntimeError("SERIAL_ENCRYPTION_KEY is missing from .env.")
    candidates = []
    try:
        candidates.append(bytes.fromhex(raw))
    except ValueError:
        pass
    for decoder in (base64.urlsafe_b64decode, base64.b64decode):
        try:
            padded = raw + "=" * (-len(raw) % 4)
            candidates.append(decoder(padded))
        except Exception:
            pass
    for candidate in candidates:
        if len(candidate) == 32:
            return candidate
    raise RuntimeError("SERIAL_ENCRYPTION_KEY must decode to exactly 32 bytes. Key value was not displayed.")


def _encrypt_serial(serial):
    if not serial:
        return None, None
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(_get_serial_key()).encrypt(nonce, serial.encode("utf-8"), None)
    return ciphertext, nonce


def _decrypt_serial(ciphertext, nonce):
    """Return the plain serial number, or None when it is empty or cannot be read."""
    if not ciphertext or not nonce:
        return None
    try:
        return AESGCM(_get_serial_key()).decrypt(bytes(nonce), bytes(ciphertext), None).decode("utf-8")
    except Exception:
        current_app.logger.warning("A stored serial number could not be decrypted.")
        return None


def _send_otp_email(recipient, otp):
    host = os.getenv("MAIL_SERVER")
    port = int(os.getenv("MAIL_PORT", "587"))
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")
    sender = os.getenv("MAIL_DEFAULT_SENDER")
    use_tls = os.getenv("MAIL_USE_TLS", "True").lower() in {"true", "1", "yes"}

    if not all((host, username, password, sender)):
        raise RuntimeError("Mail settings are incomplete. Check .env variable names.")

    message = EmailMessage()
    message["Subject"] = "Your RepairHub verification code"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f"Your RepairHub verification code is {otp}.\n\n"
        f"This code expires in {cfg.humanize_seconds(cfg.get('otp_min') * 60)}. Do not share it with anyone."
    )

    with smtplib.SMTP(host, port, timeout=20) as server:
        if use_tls:
            server.starttls()
        server.login(username, password)
        server.send_message(message)


def _new_csrf():
    token = secrets.token_urlsafe(32)
    session["registration_csrf"] = token
    return token


def _render_register(errors=None, form_data=None, status=200):
    token = session.get("registration_csrf") or _new_csrf()
    response = make_response(render_template(
        "register.html",
        csrf_token=token,
        errors=errors or {},
        form_data=form_data or {},
        security_questions=SECURITY_QUESTIONS,
        captcha_url=url_for("main.captcha"),
    ), status)
    return response


@main.route("/")
def home():
    if session.get("authenticated_user_id"):
        return redirect(url_for("main.dashboard"))
    return render_template("home.html")


@main.route("/captcha")
def captcha():
    code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
    session["captcha_answer"] = code
    image = Image.new("RGB", (190, 65), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    for _ in range(7):
        x1, y1 = secrets.randbelow(190), secrets.randbelow(65)
        x2, y2 = secrets.randbelow(190), secrets.randbelow(65)
        draw.line((x1, y1, x2, y2), fill=(150, 150, 150), width=1)
    draw.text((28, 18), " ".join(code), fill=(20, 40, 90), font=font, spacing=4)
    output = io.BytesIO()
    image.save(output, format="PNG")
    response = make_response(output.getvalue())
    response.headers["Content-Type"] = "image/png"
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        _new_csrf()
        return _render_register()

    saved = session.get("registration_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf("Invalid or expired form submission. Reload the registration page.")

    # Honeypot: silently discard automated submissions.
    if request.form.get("website", "").strip():
        return redirect(url_for("main.register"))

    submitted_captcha = _value(request.form, "captcha").upper()
    expected_captcha = session.pop("captcha_answer", "")
    if not expected_captcha or not hmac.compare_digest(submitted_captcha, expected_captcha):
        _write_activity_event("CAPTCHA_FAILED", username=_value(request.form, "username"),
                              details="Registration CAPTCHA validation failed.")
        _new_csrf()
        safe_data = request.form.to_dict()
        for field in ("password", "confirm_password", "csrf_token", "captcha", "answer_1", "answer_2", "answer_3"):
            safe_data.pop(field, None)
        return _render_register(
            {"CAPTCHA": "The CAPTCHA was incorrect or expired. Please try the new image."},
            safe_data, 400
        )

    errors = validate_registration(request.form)
    if errors:
        _new_csrf()
        safe_data = request.form.to_dict()
        for field in ("password", "confirm_password", "csrf_token", "captcha", "answer_1", "answer_2", "answer_3"):
            safe_data.pop(field, None)
        return _render_register(errors, safe_data, 400)

    data = request.form
    user_id = _value(data, "id_number")
    email = _value(data, "email").lower()
    username = _value(data, "username")
    otp = f"{secrets.randbelow(1_000_000):06d}"
    otp_hash = password_hasher.hash(otp)
    expires_at = datetime.now() + timedelta(minutes=cfg.get("otp_min"))

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id_number FROM users
                   WHERE id_number=%s OR email=%s OR username=%s
                   LIMIT 1""",
                (user_id, email, username)
            )
            if cursor.fetchone():
                connection.rollback()
                _new_csrf()
                return _render_register(
                    {"Account": "The supplied ID number, email, or username may already be registered."},
                    {}, 409
                )

            cursor.execute(
                """INSERT INTO users (
                    id_number, first_name, middle_name, family_name, name_extension,
                    birthdate, purok_street, barangay, municipality_city, province,
                    country, zip_code, email, username, password_hash, contact_number,
                    preferred_contact_method, role, email_verified, privacy_consent,
                    privacy_consent_at, account_status
                ) VALUES (
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                    'customer',0,1,NOW(),'pending'
                )""",
                (
                    user_id, _value(data, "first_name"), _value(data, "middle_name") or None,
                    _value(data, "family_name"),
                    (_value(data, "extension_other") if _value(data, "name_extension") == "Other"
                     else _value(data, "name_extension")) or None,
                    _value(data, "birthdate"), _value(data, "street"),
                    _value(data, "barangay"), _value(data, "city"),
                    _value(data, "province"), _value(data, "country"),
                    _value(data, "zip_code"), email, username,
                    password_hasher.hash(data.get("password", "")),
                    _value(data, "contact_number"), _value(data, "preferred_contact_method")
                )
            )
            for slot in range(1, 4):
                qid = int(_value(data, f"question_{slot}"))
                answer = _value(data, f"answer_{slot}").lower()
                cursor.execute(
                    """INSERT INTO user_auth_answers (user_id, question_id, answer_hash)
                       VALUES (%s,%s,%s)""",
                    (user_id, qid, password_hasher.hash(answer))
                )
            cursor.execute(
                """UPDATE otp_codes SET cancelled_at=NOW()
                   WHERE user_id=%s AND purpose='registration'
                   AND used_at IS NULL AND cancelled_at IS NULL""",
                (user_id,)
            )
            cursor.execute(
                """INSERT INTO otp_codes
                   (user_id, otp_hash, purpose, expires_at, attempts, resend_count, last_sent_at)
                   VALUES (%s,%s,'registration',%s,0,0,NOW())""",
                (user_id, otp_hash, expires_at)
            )
            _log_activity(cursor, "REGISTERED", user_id, username,
                          "New customer account registered; email verification pending.")
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub registration database operation failed.")
        return "Registration could not be completed. Please try again later.", 500
    finally:
        connection.close()

    try:
        _send_otp_email(email, otp)
    except Exception:
        current_app.logger.exception("RepairHub registration OTP email delivery failed.")
        # Keep the pending account and provide the resend form even if initial delivery fails.
        session.clear()
        session["pending_registration_user"] = user_id
        session["otp_csrf"] = secrets.token_urlsafe(32)
        return render_template(
            "verify_otp.html",
            csrf_token=session["otp_csrf"],
            error="We could not send your verification code. Please use Resend Code to try again.",
        ), 503

    _write_activity_event("OTP_SENT", user_id, username, "Registration verification OTP sent.")
    session.clear()
    session["pending_registration_user"] = user_id
    session["otp_csrf"] = secrets.token_urlsafe(32)
    return redirect(url_for("main.verify_otp"))


@main.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    user_id = session.get("pending_registration_user")
    if not user_id:
        return redirect(url_for("main.register"))

    if request.method == "GET":
        session["otp_csrf"] = secrets.token_urlsafe(32)
        return render_template("verify_otp.html", csrf_token=session["otp_csrf"], error=None)

    supplied_csrf = request.form.get("csrf_token", "")
    saved_csrf = session.get("otp_csrf", "")
    if not saved_csrf or not supplied_csrf or not hmac.compare_digest(saved_csrf, supplied_csrf):
        _reject_csrf()

    submitted = _value(request.form, "otp")
    if not re.fullmatch(r"\d{6}", submitted):
        return render_template("verify_otp.html", csrf_token=saved_csrf, error="Enter the six-digit code."), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT otp_id, otp_hash, expires_at, attempts
                   FROM otp_codes
                   WHERE user_id=%s AND purpose='registration'
                     AND used_at IS NULL AND cancelled_at IS NULL
                   ORDER BY otp_id DESC LIMIT 1""",
                (user_id,)
            )
            record = cursor.fetchone()
            if not record:
                connection.rollback()
                return render_template("verify_otp.html", csrf_token=saved_csrf, error="No active code. Request a new one."), 400

            if record["expires_at"] <= datetime.now() or record["attempts"] >= 3:
                cursor.execute("UPDATE otp_codes SET cancelled_at=NOW() WHERE otp_id=%s", (record["otp_id"],))
                connection.commit()
                return render_template("verify_otp.html", csrf_token=saved_csrf, error="This code expired or was cancelled. Request a new one."), 400

            try:
                password_hasher.verify(record["otp_hash"], submitted)
                valid = True
            except VerificationError:
                valid = False

            if not valid:
                new_attempts = record["attempts"] + 1
                cursor.execute(
                    """UPDATE otp_codes
                       SET attempts=%s, cancelled_at=IF(%s >= 3, NOW(), cancelled_at)
                       WHERE otp_id=%s""",
                    (new_attempts, new_attempts, record["otp_id"])
                )
                _log_activity(cursor, "OTP_FAILED", user_id, details="Incorrect registration OTP.")
                connection.commit()
                remaining = max(0, 3 - new_attempts)
                return render_template(
                    "verify_otp.html", csrf_token=saved_csrf,
                    error=f"Incorrect code. {remaining} attempt(s) remaining."
                ), 400

            cursor.execute("UPDATE otp_codes SET used_at=NOW() WHERE otp_id=%s", (record["otp_id"],))
            cursor.execute(
                "UPDATE users SET email_verified=1, account_status='active' WHERE id_number=%s",
                (user_id,)
            )
            _log_activity(cursor, "ACCOUNT_VERIFIED", user_id, details="Email address verified successfully.")
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub OTP verification failed.")
        return "Verification could not be completed. Please try again.", 500
    finally:
        connection.close()

    session.clear()
    return render_template("registration_success.html")


@main.route("/resend-otp", methods=["POST"])
def resend_otp():
    user_id = session.get("pending_registration_user")
    saved_csrf = session.get("otp_csrf", "")
    supplied_csrf = request.form.get("csrf_token", "")
    if not user_id or not saved_csrf or not supplied_csrf or not hmac.compare_digest(saved_csrf, supplied_csrf):
        _reject_csrf()

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT otp_id, resend_count, last_sent_at
                   FROM otp_codes
                   WHERE user_id=%s AND purpose='registration'
                   ORDER BY otp_id DESC LIMIT 1""",
                (user_id,)
            )
            record = cursor.fetchone()
            if not record:
                connection.rollback()
                return redirect(url_for("main.verify_otp"))

            now = datetime.now()
            if now < record["last_sent_at"] + timedelta(seconds=cfg.get("otp_resend_wait")):
                connection.rollback()
                return render_template("verify_otp.html", csrf_token=saved_csrf, error=f"Please wait {cfg.humanize_seconds(cfg.get('otp_resend_wait'))} between resend requests."), 429

            cursor.execute(
                """SELECT COUNT(*) AS total FROM otp_codes
                   WHERE user_id=%s AND purpose='registration'
                     AND created_at >= NOW() - INTERVAL %s MINUTE""",
                (user_id, cfg.get("otp_window_min"))
            )
            recent_count = cursor.fetchone()["total"]
            if recent_count >= cfg.get("otp_max_resends") + 1:  # initial email plus the allowed resends
                connection.rollback()
                return render_template("verify_otp.html", csrf_token=saved_csrf, error=f"You have reached the maximum of {cfg.get('otp_max_resends')} resends in {cfg.humanize_seconds(cfg.get('otp_window_min') * 60)}."), 429

            cursor.execute(
                """SELECT email FROM users WHERE id_number=%s""",
                (user_id,)
            )
            user = cursor.fetchone()
            if not user:
                connection.rollback()
                abort(404)

            otp = f"{secrets.randbelow(1_000_000):06d}"
            cursor.execute(
                """UPDATE otp_codes SET cancelled_at=NOW()
                   WHERE user_id=%s AND purpose='registration'
                     AND used_at IS NULL AND cancelled_at IS NULL""",
                (user_id,)
            )
            cursor.execute(
                """INSERT INTO otp_codes
                   (user_id, otp_hash, purpose, expires_at, attempts, resend_count, last_sent_at)
                   VALUES (%s,%s,'registration',DATE_ADD(NOW(), INTERVAL %s MINUTE),0,%s,NOW())""",
                (user_id, password_hasher.hash(otp), cfg.get("otp_min"), record["resend_count"] + 1)
            )
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub OTP resend database operation failed.")
        return "Could not request another code. Please try again later.", 500
    finally:
        connection.close()

    try:
        _send_otp_email(user["email"], otp)
    except Exception:
        current_app.logger.exception("RepairHub OTP resend email failed.")
        return "The new code could not be emailed. Please try again later.", 503

    _write_activity_event("OTP_SENT", user_id, details="Registration OTP resent.")
    return redirect(url_for("main.verify_otp"))

# ============================================================
# REPAIRHUB LOGIN SYSTEM
# ============================================================

ACTIVITY_EVENT_TYPES = {
    "REGISTERED", "ACCOUNT_VERIFIED", "LOGIN_SUCCESS", "LOGIN_FAILED",
    "OTP_SENT", "OTP_FAILED", "LOCKOUT_TIER_1", "LOCKOUT_TIER_2",
    "LOCKOUT_TIER_3", "IP_BLOCKED", "ALERT_EMAIL_SENT", "RESET_REQUESTED",
    "PASSWORD_CHANGED", "CAPTCHA_FAILED", "CSRF_REJECTED",
    "ADMIN_VIEWED_DASHBOARD", "ADMIN_ACCESS_DENIED",
    "REMEMBER_ME_SET", "REMEMBER_ME_LOGIN", "REMEMBER_ME_REVOKED", "SESSION_TIMEOUT",
    "APPOINTMENT_CREATED", "APPOINTMENT_ACCEPTED", "APPOINTMENT_DECLINED",
    "APPOINTMENT_RESCHEDULED", "APPOINTMENT_CUSTOMER_REPLY", "APPOINTMENT_CANCELLED",
    "APPOINTMENT_COMPLETED", "SETTINGS_CHANGED",
}


def _log_activity(cursor, event_type, user_id=None, username=None, details=None, ip_address=None):
    """Insert one append-only security event using the existing DB cursor."""
    if event_type not in ACTIVITY_EVENT_TYPES:
        raise ValueError(f"Unsupported activity event: {event_type}")
    cursor.execute(
        """INSERT INTO activity_logs
           (event_type, username_typed, user_id, ip_address, user_agent, details)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (event_type, (username[:255] if username is not None else None), user_id,
         (ip_address or _login_ip())[:45], request.headers.get("User-Agent", "")[:1000],
         (str(details)[:60000] if details is not None else None))
    )


def _write_activity_event(event_type, user_id=None, username=None, details=None, ip_address=None):
    """Best-effort event writer for actions that occur after their main transaction."""
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            _log_activity(cursor, event_type, user_id, username, details, ip_address)
        connection.commit()
    except Exception:
        if connection:
            connection.rollback()
        current_app.logger.exception("RepairHub activity event could not be written: %s", event_type)
    finally:
        if connection:
            connection.close()


def _reject_csrf(message="Invalid or expired form submission. Reload the page."):
    _write_activity_event("CSRF_REJECTED", session.get("authenticated_user_id"),
                          request.form.get("username") or session.get("authenticated_username"),
                          f"CSRF validation failed on {request.path}.")
    abort(400, message)


def _send_lockout_alert_for_user(user_id, tier, ip_address):
    """Send one notification when a new account lockout tier is reached."""
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT username, email FROM users WHERE id_number=%s LIMIT 1",
                (user_id,)
            )
            user = cursor.fetchone()
        if not user:
            return
        host = os.getenv("MAIL_SERVER")
        port = int(os.getenv("MAIL_PORT", "587"))
        mail_user = os.getenv("MAIL_USERNAME")
        mail_password = os.getenv("MAIL_PASSWORD")
        sender = os.getenv("MAIL_DEFAULT_SENDER")
        if not all((host, mail_user, mail_password, sender, user.get("email"))):
            raise RuntimeError("Mail settings are incomplete.")
        message = EmailMessage()
        message["Subject"] = f"RepairHub security alert: account lockout level {tier}"
        message["From"] = sender
        message["To"] = user["email"]
        message.set_content(
            f"A RepairHub account lockout level {tier} was triggered for your account.\n\n"
            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (Philippine time)\n"
            f"IP address: {ip_address}\n"
            f"Browser/device: {request.headers.get('User-Agent', 'Not available')}\n\n"
            "If this was not you, use the Forgot Password option to secure your account. "
            "Never share your password or verification codes.\n"
        )
        with smtplib.SMTP(host, port, timeout=20) as server:
            if os.getenv("MAIL_USE_TLS", "True").lower() in {"true", "1", "yes"}:
                server.starttls()
            server.login(mail_user, mail_password)
            server.send_message(message)
        _write_activity_event("ALERT_EMAIL_SENT", user_id, user["username"],
                              f"Lockout tier {tier} alert email sent.", ip_address)
    except Exception:
        current_app.logger.exception("RepairHub lockout alert email failed for user %s", user_id)
    finally:
        if connection:
            connection.close()


def _send_failed_login_alert(user, attempts_left, ip_address):
    """Email the account owner that someone entered a wrong password."""
    left_line = (
        f"Attempts left before a temporary lockout: {attempts_left}\n\n"
        if attempts_left is not None else "\n"
    )
    sent = _send_notification_email(
        user["email"],
        "RepairHub security alert: failed login attempt on your account",
        "Someone tried to log in to your RepairHub account "
        f"\"{user['username']}\" with an incorrect password.\n\n"
        f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (Philippine time)\n"
        f"IP address: {ip_address}\n"
        f"Browser/device: {request.headers.get('User-Agent', 'Not available')}\n"
        + left_line +
        "If this was you, you can ignore this message. If it was not you, use the "
        "Forgot Password option to secure your account. Never share your password "
        "or verification codes.\n"
    )
    if sent:
        _write_activity_event("ALERT_EMAIL_SENT", user["id_number"], user["username"],
                              "Failed login attempt alert email sent.", ip_address)


def _send_notification_email(recipient, subject, body):
    """Best-effort plain-text email (appointment updates). Never raises."""
    try:
        host = os.getenv("MAIL_SERVER")
        port = int(os.getenv("MAIL_PORT", "587"))
        username = os.getenv("MAIL_USERNAME")
        password = os.getenv("MAIL_PASSWORD")
        sender = os.getenv("MAIL_DEFAULT_SENDER")
        if not all((host, username, password, sender, recipient)):
            raise RuntimeError("Mail settings are incomplete.")
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = sender
        message["To"] = recipient
        message.set_content(body)
        with smtplib.SMTP(host, port, timeout=20) as server:
            if os.getenv("MAIL_USE_TLS", "True").lower() in {"true", "1", "yes"}:
                server.starttls()
            server.login(username, password)
            server.send_message(message)
        return True
    except Exception:
        current_app.logger.exception("RepairHub notification email could not be sent.")
        return False


def _login_ip():
    # Use the direct connection address. Do not trust forwarded headers.
    return request.remote_addr or "0.0.0.0"


# ============================================================
# REMEMBER ME (7 days)
# No password is ever stored. The browser keeps a random token in an
# HttpOnly cookie; the database keeps only its SHA-256 hash.
# ============================================================

REMEMBER_COOKIE = "rh_remember"          # old single cookie (still read so nobody is logged out by the upgrade)
REMEMBER_COOKIE_PREFIX = "rh_remember_"  # one cookie per account: rh_remember_<id>
REMEMBER_LAST_COOKIE = "rh_remember_last"  # which account was used last on this browser
# Set when the user presses Log out on a remembered device.  The device stays
# trusted (no email code for the rest of the remember period) but the browser
# must NOT sign straight back in: the password is required again.
SIGNED_OUT_COOKIE = "rh_signed_out"


def _hash_token(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _safe_uid(user_id):
    """Cookie-name-safe form of an account id (ids look like 2024-0001)."""
    return re.sub(r"[^A-Za-z0-9_-]", "", str(user_id or ""))[:20]


def _remember_cookie_name(user_id):
    return REMEMBER_COOKIE_PREFIX + _safe_uid(user_id)


def _remember_raw_for(user_id):
    """This browser's remember-me token for ONE account (None if it has none)."""
    uid = _safe_uid(user_id)
    if not uid:
        return None
    return request.cookies.get(_remember_cookie_name(uid)) or request.cookies.get(REMEMBER_COOKIE)


def _remember_candidate():
    """(user_id, raw_token) of the account used last on this browser, for auto-login / welcome-back."""
    uid = _safe_uid(request.cookies.get(REMEMBER_LAST_COOKIE))
    raw = request.cookies.get(_remember_cookie_name(uid)) if uid else None
    if raw:
        return uid, raw
    return None, request.cookies.get(REMEMBER_COOKIE)  # old cookie from before the upgrade


def _set_remember_cookie(response, raw_token, max_age_seconds, user_id):
    """Store this account's token WITHOUT touching other accounts' tokens."""
    kwargs = dict(httponly=True, samesite="Lax",
                  secure=bool(current_app.config.get("SESSION_COOKIE_SECURE")))
    age = max(1, int(max_age_seconds))
    response.set_cookie(_remember_cookie_name(user_id), raw_token, max_age=age, **kwargs)
    response.set_cookie(REMEMBER_LAST_COOKIE, _safe_uid(user_id), max_age=age, **kwargs)
    if request.cookies.get(REMEMBER_COOKIE):
        response.delete_cookie(REMEMBER_COOKIE, httponly=True, samesite="Lax")
    return response


def _clear_remember_cookie(response, user_id=None):
    """Remove one account's cookie (user_id given) or just the old single cookie."""
    if user_id:
        response.delete_cookie(_remember_cookie_name(user_id), httponly=True, samesite="Lax")
        if _safe_uid(request.cookies.get(REMEMBER_LAST_COOKIE)) == _safe_uid(user_id):
            response.delete_cookie(REMEMBER_LAST_COOKIE, httponly=True, samesite="Lax")
    if request.cookies.get(REMEMBER_COOKIE):
        response.delete_cookie(REMEMBER_COOKIE, httponly=True, samesite="Lax")
    return response


def _set_signed_out_cookie(response):
    response.set_cookie(
        SIGNED_OUT_COOKIE, "1", max_age=max(1, cfg.get("remember_days")) * 24 * 3600,
        httponly=True, samesite="Lax",
        secure=bool(current_app.config.get("SESSION_COOKIE_SECURE")),
    )
    return response


def _clear_signed_out_cookie(response):
    if request.cookies.get(SIGNED_OUT_COOKIE):
        response.delete_cookie(SIGNED_OUT_COOKIE, httponly=True, samesite="Lax")
    return response


def _lookup_remember(cursor, raw_token):
    """Return the active remember-me row for a cookie value, or None."""
    if not raw_token or len(raw_token) > 200 or cfg.get("remember_days") <= 0:
        return None
    cursor.execute(
        """SELECT t.token_id, t.user_id, u.username, u.role,
                  TIMESTAMPDIFF(SECOND, NOW(), t.expires_at) AS seconds_left,
                  t.expires_at
           FROM remember_tokens t
           JOIN users u ON u.id_number = t.user_id
           WHERE t.token_hash=%s AND t.expires_at > NOW()
             AND u.account_status='active' AND u.email_verified=1
           LIMIT 1""",
        (_hash_token(raw_token),)
    )
    return cursor.fetchone()


def _issue_remember_token(user_id):
    """Create a token for this browser. Returns (raw_token, seconds), or (None, 0) on failure."""
    days = cfg.get("remember_days")
    if days <= 0:
        return None, 0
    raw = secrets.token_urlsafe(32)
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM remember_tokens WHERE expires_at <= NOW()")
            cursor.execute(
                """INSERT INTO remember_tokens
                   (user_id, token_hash, expires_at, last_used_at, ip_address, user_agent)
                   VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL %s DAY), NOW(), %s, %s)""",
                (user_id, _hash_token(raw), days, _login_ip(),
                 request.headers.get("User-Agent", "")[:255])
            )
            # Keep only the newest few devices per account.
            cursor.execute(
                """DELETE FROM remember_tokens WHERE user_id=%s AND token_id NOT IN
                   (SELECT token_id FROM (SELECT token_id FROM remember_tokens
                    WHERE user_id=%s ORDER BY token_id DESC LIMIT %s) AS newest)""",
                (user_id, user_id, cfg.get("remember_max_devices"))
            )
            _log_activity(cursor, "REMEMBER_ME_SET", user_id,
                          details=f"Remember-me enabled on this device for {days} days.")
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception(
            "RepairHub could not create a remember-me token. If the error mentions "
            "'remember_tokens', restart the app so the database upgrade can run "
            "(or run database/migration_v2.sql).")
        return None, 0
    finally:
        connection.close()
    return raw, days * 24 * 3600


def _revoke_remember_token(raw_token, user_id=None):
    """Delete this device's token (logout)."""
    if not raw_token:
        return
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM remember_tokens WHERE token_hash=%s", (_hash_token(raw_token),))
            if cursor.rowcount and user_id:
                _log_activity(cursor, "REMEMBER_ME_REVOKED", user_id,
                              details="Remember-me removed on logout.")
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub could not revoke a remember-me token.")
    finally:
        connection.close()


def _start_authenticated_session(user_id, username, role):
    session.clear()
    session["authenticated_user_id"] = user_id
    session["authenticated_username"] = username
    session["authenticated_role"] = role
    session["last_activity"] = datetime.now().timestamp()
    session.permanent = True
    session["logout_csrf"] = secrets.token_urlsafe(32)


def _home_after_login(role):
    if str(role or "").lower() == "admin":
        return url_for("main.admin_security_dashboard")
    return url_for("main.dashboard")


def _try_remember_login():
    """Auto-login from a valid remember-me cookie.

    Returns (user_row, new_raw_token, seconds_left), "invalid" when the cookie
    is unknown/expired (so it can be cleared), or None when auto-login is not
    allowed right now (no cookie, account locked, IP blocked).
    """
    _uid, raw = _remember_candidate()
    if not raw:
        return None
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            row = _lookup_remember(cursor, raw)
            if not row:
                connection.rollback()
                return "invalid"
            cursor.execute(
                "SELECT 1 FROM ip_blocks WHERE ip_address=%s AND expires_at > NOW() LIMIT 1",
                (_login_ip(),)
            )
            if cursor.fetchone() or _active_account_lockout_seconds(cursor, row["user_id"]) > 0:
                connection.rollback()
                return None
            # Rotate the token on every use; the 7-day expiry date does not move.
            new_raw = secrets.token_urlsafe(32)
            cursor.execute(
                """UPDATE remember_tokens
                   SET token_hash=%s, last_used_at=NOW(), ip_address=%s, user_agent=%s
                   WHERE token_id=%s""",
                (_hash_token(new_raw), _login_ip(),
                 request.headers.get("User-Agent", "")[:255], row["token_id"])
            )
            _log_activity(cursor, "REMEMBER_ME_LOGIN", row["user_id"], row["username"],
                          "Automatic sign-in from a remembered device.")
            _log_activity(cursor, "LOGIN_SUCCESS", row["user_id"], row["username"],
                          "Signed in automatically with a remember-me token (OTP skipped).")
        connection.commit()
        return row, new_raw, row["seconds_left"]
    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub remember-me auto-login failed.")
        return None
    finally:
        connection.close()


def _remembered_username():
    """Username for the 'welcome back' prefill, or None."""
    _uid, raw = _remember_candidate()
    if not raw:
        return None
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            row = _lookup_remember(cursor, raw)
        connection.rollback()
        return row["username"] if row else None
    except Exception:
        return None
    finally:
        connection.close()


def _active_account_lockout_seconds(cursor, user_id):
    """Return remaining account-lockout seconds using the database clock."""
    cursor.execute(
        """SELECT GREATEST(TIMESTAMPDIFF(SECOND, NOW(), locked_until), 1) AS seconds_left
           FROM account_lockouts
           WHERE user_id=%s
             AND locked_until IS NOT NULL
             AND locked_until > NOW()
           LIMIT 1
           FOR UPDATE""",
        (user_id,)
    )
    record = cursor.fetchone()
    return int(record["seconds_left"]) if record else 0


def _attempts_left_before_lockout(cursor, user_id, username_typed):
    """Return how many wrong attempts remain before the next lockout level.

    The counter is per account, so switching to a different username shows
    that account's own remaining attempts instead of the previous one's.
    Returns None when there is no further lockout level to warn about.
    """
    step = int(cfg.get("lock_step"))

    if user_id:
        cursor.execute(
            """SELECT consecutive_failures, current_tier,
                      TIMESTAMPDIFF(SECOND, updated_at, NOW()) AS idle_seconds
               FROM account_lockouts WHERE user_id=%s""",
            (user_id,)
        )
        row = cursor.fetchone()
        if row and int(row["idle_seconds"] or 0) >= cfg.get("fail_reset_min") * 60:
            row = None
        failures = row["consecutive_failures"] if row else 0
        tier = row["current_tier"] if row else 0
        if tier >= 3:
            return None
        return max(step * (tier + 1) - failures, 0)

    # Unknown username: count failures typed for that same name so the counter
    # behaves like a real account and does not reveal that the name is unused.
    cursor.execute(
        """SELECT COUNT(*) AS total FROM login_attempts
           WHERE user_id IS NULL AND successful=0 AND username_typed=%s
             AND attempted_at >= NOW() - INTERVAL %s MINUTE""",
        (username_typed[:255], cfg.get("fail_reset_min"))
    )
    failures = cursor.fetchone()["total"]
    return step - (failures % step) if failures % step else step


def _render_login(error=None, success=None, status=200, lockout_seconds=0, attempts_left=None):
    remembered = _remembered_username() if request.method == "GET" else None
    token = session.get("login_csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["login_csrf"] = token

    return render_template(
        "login.html",
        csrf_token=token,
        error=error,
        success=success,
        captcha_url=url_for("main.captcha"),
        show_forgot=(int(session.get("failed_login_count", 0)) >= cfg.get("forgot_after")),
        lockout_seconds=max(0, int(lockout_seconds or 0)),
        attempts_left=attempts_left,
        username=(request.form.get("username", "") if request.method == "POST"
                  else (remembered or "")),
        remembered=remembered,
        remember_days=cfg.get("remember_days"),
    ), status


def _send_login_otp_email(recipient, otp):
    host = os.getenv("MAIL_SERVER")
    port = int(os.getenv("MAIL_PORT", "587"))
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")
    sender = os.getenv("MAIL_DEFAULT_SENDER")
    use_tls = os.getenv("MAIL_USE_TLS", "True").lower() in {"true", "1", "yes"}

    if not all((host, username, password, sender)):
        raise RuntimeError("Mail settings are incomplete.")

    message = EmailMessage()
    message["Subject"] = "Your RepairHub log-in code"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f"Your RepairHub log-in code is {otp}.\n\n"
        f"This code expires in {cfg.humanize_seconds(cfg.get('otp_min') * 60)}.\n"
        "If you did not request this code, ignore this email and consider changing your password."
    )

    with smtplib.SMTP(host, port, timeout=20) as server:
        if use_tls:
            server.starttls()
        server.login(username, password)
        server.send_message(message)


def _record_failed_login(cursor, username, user_id, ip_address, attempt_type="login"):
    """Record a failed attempt and apply account/IP lockout rules."""

    cursor.execute(
        """INSERT INTO login_attempts
           (username_typed, user_id, attempt_type, ip_address, successful)
           VALUES (%s, %s, %s, %s, 0)""",
        (username[:255] if username is not None else None, user_id, attempt_type, ip_address)
    )
    _log_activity(cursor, "LOGIN_FAILED", user_id, username,
                  f"Failed {attempt_type} authentication attempt.", ip_address)

    locked_seconds = 0
    alert_tier = None

    # Apply progressive lockout only when the username belongs to an account.
    if user_id:
        cursor.execute(
            """SELECT consecutive_failures, current_tier, locked_until,
                      TIMESTAMPDIFF(SECOND, updated_at, NOW()) AS idle_seconds
               FROM account_lockouts
               WHERE user_id=%s
               FOR UPDATE""",
            (user_id,)
        )
        lockout = cursor.fetchone()

        # No failed sign-in for a while: the counter starts over.
        if lockout and int(lockout["idle_seconds"] or 0) >= cfg.get("fail_reset_min") * 60:
            lockout = None

        if lockout:
            failures = lockout["consecutive_failures"] + 1
            tier = lockout["current_tier"]
        else:
            failures = 1
            tier = 0

        new_lock_seconds = 0
        step = cfg.get("lock_step")          # failures per level (default 3 -> 3 / 6 / 9)
        durations = cfg.lock_tiers()         # seconds for level 1 / 2 / 3

        if failures >= step * 3 and tier < 3:
            tier = 3
            new_lock_seconds = durations[3]
        elif failures >= step * 2 and tier < 2:
            tier = 2
            new_lock_seconds = durations[2]
        elif failures >= step and tier < 1:
            tier = 1
            new_lock_seconds = durations[1]

        # Use MySQL NOW() for lockout timestamps so the timestamp and every
        # later enforcement check use the same clock and timezone.
        cursor.execute(
            """INSERT INTO account_lockouts
               (user_id, consecutive_failures, current_tier, locked_until)
               VALUES (
                   %s, %s, %s,
                   IF(%s > 0, DATE_ADD(NOW(), INTERVAL %s SECOND), NULL)
               )
               ON DUPLICATE KEY UPDATE
                   consecutive_failures=VALUES(consecutive_failures),
                   current_tier=VALUES(current_tier),
                   locked_until=IF(
                       %s > 0,
                       DATE_ADD(NOW(), INTERVAL %s SECOND),
                       locked_until
                   ),
                   updated_at=NOW()""",
            (
                user_id, failures, tier,
                new_lock_seconds, new_lock_seconds,
                new_lock_seconds, new_lock_seconds
            )
        )

        if new_lock_seconds:
            locked_seconds = new_lock_seconds
            alert_tier = tier
            _log_activity(cursor, f"LOCKOUT_TIER_{tier}", user_id, username,
                          f"Account lockout tier {tier} activated for {new_lock_seconds} seconds.", ip_address)
        else:
            locked_seconds = _active_account_lockout_seconds(cursor, user_id)

    # Count failures from this IP across all accounts during the last 10 minutes.
    ip_thresh = cfg.get("ip_thresh")
    ip_window = cfg.get("ip_window_min")
    ip_block_minutes = cfg.get("ip_block_min")
    cursor.execute(
        """SELECT COUNT(*) AS total
           FROM login_attempts
           WHERE ip_address=%s
             AND successful=0
             AND attempted_at >= NOW() - INTERVAL %s MINUTE""",
        (ip_address, ip_window)
    )
    ip_failures = cursor.fetchone()["total"]

    ip_blocked = False

    if ip_failures >= ip_thresh:
        cursor.execute(
            """SELECT block_id
               FROM ip_blocks
               WHERE ip_address=%s AND expires_at > NOW()
               LIMIT 1""",
            (ip_address,)
        )
        active_block = cursor.fetchone()

        if not active_block:
            cursor.execute(
                """INSERT INTO ip_blocks
                   (ip_address, blocked_at, expires_at, reason)
                   VALUES (%s, NOW(), DATE_ADD(NOW(), INTERVAL %s MINUTE), %s)""",
                (ip_address, ip_block_minutes,
                 f"{ip_thresh} failed login attempts within {ip_window} minutes")
            )
            _log_activity(cursor, "IP_BLOCKED", user_id, username,
                          f"IP blocked for {ip_block_minutes} minutes after {ip_thresh} failed "
                          f"attempts within {ip_window} minutes.", ip_address)

        ip_blocked = True

    return locked_seconds, ip_blocked, alert_tier


@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("authenticated_user_id"):
            return redirect(_home_after_login(session.get("authenticated_role")))

        idle = request.args.get("reason") == "idle"
        signed_out = bool(request.cookies.get(SIGNED_OUT_COOKIE))
        stale_cookie = False
        # A valid remember-me cookie signs the user in automatically, except right
        # after an idle timeout or an explicit log-out (the user must then type
        # the password again; the email code is still skipped on this device).
        if not idle and not signed_out:
            outcome = _try_remember_login()
            if isinstance(outcome, tuple):
                row, new_raw, seconds_left = outcome
                _start_authenticated_session(row["user_id"], row["username"], row["role"])
                response = make_response(redirect(_home_after_login(row["role"])))
                return _set_remember_cookie(response, new_raw, seconds_left, row["user_id"])  # signed_out cookie is absent here
            stale_cookie = outcome == "invalid"

        session["login_csrf"] = secrets.token_urlsafe(32)
        success = "Your password was changed successfully." if request.args.get("password_changed") == "1" else None
        error = (f"You were signed out after {cfg.humanize_seconds(cfg.get('idle_seconds'))} of inactivity. "
                 "Please sign in again." if idle else None)
        response = make_response(*_render_login(error=error, success=success))
        return _clear_remember_cookie(response, _remember_candidate()[0]) if stale_cookie else response

    # Verify CSRF token.
    supplied_csrf = request.form.get("csrf_token", "")
    saved_csrf = session.get("login_csrf", "")

    if (
        not saved_csrf
        or not supplied_csrf
        or not hmac.compare_digest(saved_csrf, supplied_csrf)
    ):
        _write_activity_event("CSRF_REJECTED", username=_value(request.form, "username"),
                              details="Login CSRF validation failed.")
        _reject_csrf()
    # Verify login CAPTCHA.
    submitted_captcha = _value(request.form, "captcha").upper()
    expected_captcha = session.pop("captcha_answer", "")

    if (
        not expected_captcha
        or not submitted_captcha
        or not hmac.compare_digest(submitted_captcha, expected_captcha)
    ):
        _write_activity_event("CAPTCHA_FAILED", username=_value(request.form, "username"),
                              details="Login CAPTCHA validation failed.")
        return _render_login(
            "Incorrect or expired CAPTCHA. Please try again.",
            status=400
        )
    username_typed = request.form.get("username", "")
    username = username_typed.strip()
    password = request.form.get("password", "")
    ip_address = _login_ip()

    # Check whether this IP currently has an active block.
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT expires_at
                   FROM ip_blocks
                   WHERE ip_address=%s AND expires_at > NOW()
                   ORDER BY expires_at DESC
                   LIMIT 1""",
                (ip_address,)
            )
            active_block = cursor.fetchone()

            if active_block:
                connection.rollback()
                return _render_login(
                    "Login is temporarily unavailable from this network. Please try again later.",
                    status=429
                )

            # Look up the account.
            cursor.execute(
                """SELECT id_number, username, password_hash, email,
                          account_status, email_verified, role
                   FROM users
                   WHERE username=%s
                   LIMIT 1""",
                (username,)
            )
            user = cursor.fetchone()

            # Enforce account lockout BEFORE checking the password or issuing an OTP.
            # The database clock is authoritative, so refreshing the page or changing
            # browser state cannot bypass an active lockout.
            if user:
                seconds_left = _active_account_lockout_seconds(cursor, user["id_number"])
                if seconds_left > 0:
                    connection.rollback()
                    return _render_login(
                        f"Your account is temporarily locked. Please wait {seconds_left} seconds before trying again.",
                        status=429, lockout_seconds=seconds_left
                    )

            password_valid = False

            if user:
                try:
                    password_hasher.verify(user["password_hash"], password)
                    password_valid = True
                except VerificationError:
                    password_valid = False

            # Treat unknown, incorrect, unverified, and disabled accounts
            # as failed attempts with the same public error message.
            account_usable = (
                user
                and user["account_status"] == "active"
                and user["email_verified"] == 1
            )

            if not user or not password_valid or not account_usable:
                user_id = user["id_number"] if user else None

                locked_seconds, ip_blocked, alert_tier = _record_failed_login(
                    cursor, username_typed, user_id, ip_address
                )
                attempts_left = _attempts_left_before_lockout(cursor, user_id, username_typed)
                connection.commit()

                if alert_tier and user:
                    _send_lockout_alert_for_user(user["id_number"], alert_tier, ip_address)
                elif (
                    user
                    and user["email_verified"] == 1
                    and attempts_left is not None
                    and attempts_left == int(cfg.get("lock_step")) - 1
                ):
                    # First wrong attempt of a new streak: warn the owner once.
                    # (Lockouts send their own email above, so the owner is not
                    # flooded and nobody can mail-bomb an account.)
                    _send_failed_login_alert(user, attempts_left, ip_address)

                if ip_blocked:
                    return _render_login(
                        "Too many failed attempts. This network has been temporarily blocked.",
                        status=429
                    )

                if locked_seconds:
                    return _render_login(
                        f"Too many failed attempts. Please wait {locked_seconds} seconds before trying again.",
                        status=429, lockout_seconds=locked_seconds
                    )

                session["failed_login_count"] = int(session.get("failed_login_count", 0)) + 1
                return _render_login(
                    "Incorrect username or password, or the account is unavailable.",
                    status=401, attempts_left=attempts_left
                )

            # Correct password: clear the consecutive-failure prompt and create login OTP.
            session.pop("failed_login_count", None)
            cursor.execute(
                """INSERT INTO login_attempts
                   (username_typed, user_id, attempt_type, ip_address, successful)
                   VALUES (%s, %s, 'login', %s, 1)""",
                (username[:255], user["id_number"], ip_address)
            )

            # Remembered device: a valid 7-day token for THIS account lets the
            # user skip the email OTP after entering the correct password.
            remembered_row = _lookup_remember(cursor, _remember_raw_for(user["id_number"]))
            if remembered_row and remembered_row["user_id"] == user["id_number"]:
                cursor.execute(
                    """UPDATE account_lockouts
                       SET consecutive_failures=0, current_tier=0,
                           locked_until=NULL, updated_at=NOW()
                       WHERE user_id=%s""",
                    (user["id_number"],)
                )
                cursor.execute(
                    "UPDATE remember_tokens SET last_used_at=NOW() WHERE token_id=%s",
                    (remembered_row["token_id"],)
                )
                _log_activity(cursor, "LOGIN_SUCCESS", user["id_number"], user["username"],
                              "Password verified on a remembered device (OTP skipped).")
                trusted_device = True
            else:
                trusted_device = False

            if not trusted_device:
                otp = f"{secrets.randbelow(1_000_000):06d}"
                otp_hash = password_hasher.hash(otp)

                cursor.execute(
                    """UPDATE otp_codes
                       SET cancelled_at=NOW()
                       WHERE user_id=%s AND purpose='login'
                         AND used_at IS NULL AND cancelled_at IS NULL""",
                    (user["id_number"],)
                )

                cursor.execute(
                    """INSERT INTO otp_codes
                       (user_id, otp_hash, purpose, expires_at, attempts,
                        resend_count, last_sent_at)
                       VALUES (%s, %s, 'login',
                               DATE_ADD(NOW(), INTERVAL %s MINUTE), 0, 0, NOW())""",
                    (user["id_number"], otp_hash, cfg.get("otp_min"))
                )

        connection.commit()

    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub login database operation failed.")
        return _render_login(
            "Login could not be completed. Please try again later.",
            status=500
        )
    finally:
        connection.close()

    if trusted_device:
        # Remembered browser: password was correct, so no email OTP is needed.
        _start_authenticated_session(user["id_number"], user["username"], user["role"])
        return _clear_signed_out_cookie(make_response(redirect(_home_after_login(user["role"]))))

    # Send OTP after the database transaction has been committed.
    try:
        _send_login_otp_email(user["email"], otp)
    except Exception:
        current_app.logger.exception("RepairHub login OTP email delivery failed.")
        return _render_login(
            "We could not send your login code. Please try again later.",
            status=503
        )

    _write_activity_event("OTP_SENT", user["id_number"], username, "Login OTP sent.")

    # Do not authenticate the user until the login OTP is verified.
    session.clear()
    session["pending_login_user"] = user["id_number"]
    session["login_otp_csrf"] = secrets.token_urlsafe(32)
    # "Remember me for 7 days" is only honoured after the OTP is verified.
    session["pending_remember"] = request.form.get("remember", "").strip().lower() in {"1", "on", "true", "yes"}

    return redirect(url_for("main.verify_login_otp"))



def _login_otp_resend_wait(user_id):
    """Return the remaining seconds before another login OTP can be sent."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT last_sent_at
                   FROM otp_codes
                   WHERE user_id=%s AND purpose='login'
                   ORDER BY otp_id DESC
                   LIMIT 1""",
                (user_id,)
            )
            record = cursor.fetchone()

        if not record or not record["last_sent_at"]:
            return 0

        elapsed = (datetime.now() - record["last_sent_at"]).total_seconds()
        return max(0, int(cfg.get("otp_resend_wait") - elapsed))

    finally:
        connection.close()


@main.route("/verify-login-otp", methods=["GET", "POST"])
def verify_login_otp():
    user_id = session.get("pending_login_user")

    if not user_id:
        return redirect(url_for("main.login"))

    want_remember = bool(session.get("pending_remember"))
    saved_csrf = session.get("login_otp_csrf", "")

    if request.method == "GET":
        session["login_otp_csrf"] = secrets.token_urlsafe(32)

        return render_template(
            "verify_login_otp.html",
            csrf_token=session["login_otp_csrf"],
            error=None,
            resend_wait_seconds=_login_otp_resend_wait(user_id)
        )

    supplied_csrf = request.form.get("csrf_token", "")

    if (
        not saved_csrf
        or not supplied_csrf
        or not hmac.compare_digest(saved_csrf, supplied_csrf)
    ):
        _reject_csrf()

    resend_wait_seconds = _login_otp_resend_wait(user_id)
    submitted_otp = _value(request.form, "otp")

    if not re.fullmatch(r"\d{6}", submitted_otp):
        return render_template(
            "verify_login_otp.html",
            csrf_token=saved_csrf,
            error="Enter the six-digit code.",
            resend_wait_seconds=resend_wait_seconds
        ), 400

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            # A pending OTP must not bypass an account lockout activated after
            # the password was accepted. Check again before OTP verification.
            seconds_left = _active_account_lockout_seconds(cursor, user_id)
            if seconds_left > 0:
                connection.rollback()
                return render_template(
                    "verify_login_otp.html",
                    csrf_token=saved_csrf,
                    error=f"Your account is temporarily locked. Please wait {seconds_left} seconds before trying again.",
                    resend_wait_seconds=_login_otp_resend_wait(user_id)
                ), 429

            cursor.execute(
                """SELECT otp_id, otp_hash, expires_at, attempts
                   FROM otp_codes
                   WHERE user_id=%s AND purpose='login'
                     AND used_at IS NULL AND cancelled_at IS NULL
                   ORDER BY otp_id DESC
                   LIMIT 1""",
                (user_id,)
            )
            record = cursor.fetchone()

            if not record:
                connection.rollback()

                return render_template(
                    "verify_login_otp.html",
                    csrf_token=saved_csrf,
                    error="No active login code. You can use Resend Code to request another.",
                    resend_wait_seconds=resend_wait_seconds
                ), 400

            if (
                record["expires_at"] <= datetime.now()
                or record["attempts"] >= 3
            ):
                cursor.execute(
                    "UPDATE otp_codes SET cancelled_at=NOW() WHERE otp_id=%s",
                    (record["otp_id"],)
                )
                connection.commit()

                return render_template(
                    "verify_login_otp.html",
                    csrf_token=saved_csrf,
                    error="This code expired or was cancelled. You can request another code.",
                    resend_wait_seconds=resend_wait_seconds
                ), 400

            try:
                password_hasher.verify(record["otp_hash"], submitted_otp)
                valid_otp = True
            except VerificationError:
                valid_otp = False

            if not valid_otp:
                new_attempts = record["attempts"] + 1

                cursor.execute(
                    """UPDATE otp_codes
                       SET attempts=%s,
                           cancelled_at=IF(%s >= 3, NOW(), cancelled_at)
                       WHERE otp_id=%s""",
                    (new_attempts, new_attempts, record["otp_id"])
                )
                _log_activity(cursor, "OTP_FAILED", user_id, details="Incorrect login OTP.")
                connection.commit()

                remaining = max(0, 3 - new_attempts)

                error_message = (
                    "Incorrect code. The code has been cancelled after three failed attempts. "
                    "You can request another code."
                    if remaining == 0
                    else f"Incorrect code. {remaining} attempt(s) remaining."
                )

                return render_template(
                    "verify_login_otp.html",
                    csrf_token=saved_csrf,
                    error=error_message,
                    resend_wait_seconds=resend_wait_seconds
                ), 400

            # Correct OTP: mark it as used and reset account failures.
            cursor.execute(
                "UPDATE otp_codes SET used_at=NOW() WHERE otp_id=%s",
                (record["otp_id"],)
            )

            cursor.execute(
                """UPDATE account_lockouts
                   SET consecutive_failures=0,
                       current_tier=0,
                       locked_until=NULL,
                       updated_at=NOW()
                   WHERE user_id=%s""",
                (user_id,)
            )

            cursor.execute(
                """SELECT id_number, username, role
                   FROM users
                   WHERE id_number=%s AND account_status='active'
                     AND email_verified=1
                   LIMIT 1""",
                (user_id,)
            )
            user = cursor.fetchone()

            if not user:
                connection.rollback()
                session.clear()
                return redirect(url_for("main.login"))
            _log_activity(cursor, "LOGIN_SUCCESS", user_id, user["username"],
                          "Password and login OTP verified successfully.")

        connection.commit()

    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub login OTP verification failed.")

        return render_template(
            "verify_login_otp.html",
            csrf_token=saved_csrf,
            error="Verification could not be completed. Please try again.",
            resend_wait_seconds=resend_wait_seconds
        ), 500

    finally:
        connection.close()

    # Create the authenticated session only after successful OTP verification.
    _start_authenticated_session(user["id_number"], user["username"], user["role"])
    response = make_response(redirect(_home_after_login(user["role"])))

    if want_remember and cfg.get("remember_days") > 0:
        raw_token, max_age = _issue_remember_token(user["id_number"])
        if raw_token:
            _set_remember_cookie(response, raw_token, max_age, user["id_number"])
        else:
            # Tell the user instead of silently showing "Not remembered".
            session["remember_failed"] = True
    return _clear_signed_out_cookie(response)


@main.route("/resend-login-otp", methods=["POST"])
def resend_login_otp():
    user_id = session.get("pending_login_user")
    saved_csrf = session.get("login_otp_csrf", "")
    supplied_csrf = request.form.get("csrf_token", "")

    if (
        not user_id
        or not saved_csrf
        or not supplied_csrf
        or not hmac.compare_digest(saved_csrf, supplied_csrf)
    ):
        _reject_csrf()

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            seconds_left = _active_account_lockout_seconds(cursor, user_id)
            if seconds_left > 0:
                connection.rollback()
                return render_template(
                    "verify_login_otp.html",
                    csrf_token=saved_csrf,
                    error=f"Your account is temporarily locked. Please wait {seconds_left} seconds before trying again.",
                    resend_wait_seconds=seconds_left
                ), 429

            # Get the most recently issued login OTP.
            cursor.execute(
                """SELECT otp_id, resend_count, last_sent_at
                   FROM otp_codes
                   WHERE user_id=%s AND purpose='login'
                   ORDER BY otp_id DESC
                   LIMIT 1
                   FOR UPDATE""",
                (user_id,)
            )
            record = cursor.fetchone()

            if not record:
                connection.rollback()
                session.clear()
                return redirect(url_for("main.login"))

            now = datetime.now()

            # Enforce the 60-second cooldown.
            elapsed = (now - record["last_sent_at"]).total_seconds()

            resend_gap = cfg.get("otp_resend_wait")
            if elapsed < resend_gap:
                wait_seconds = max(1, int(resend_gap - elapsed))

                connection.rollback()

                return render_template(
                    "verify_login_otp.html",
                    csrf_token=saved_csrf,
                    error=f"Please wait {wait_seconds} more seconds before requesting another code.",
                    resend_wait_seconds=wait_seconds
                ), 429

            # Count the initial OTP and resends issued within 15 minutes.
            cursor.execute(
                """SELECT COUNT(*) AS total,
                          MIN(created_at) AS oldest_created_at
                   FROM otp_codes
                   WHERE user_id=%s
                     AND purpose='login'
                     AND created_at >= NOW() - INTERVAL %s MINUTE""",
                (user_id, cfg.get("otp_window_min"))
            )
            recent = cursor.fetchone()

            if recent["total"] >= cfg.get("otp_max_resends") + 1:
                oldest = recent["oldest_created_at"]
                wait_seconds = max(
                    1,
                    int((oldest + timedelta(minutes=cfg.get("otp_window_min")) - now).total_seconds())
                )

                connection.rollback()

                return render_template(
                    "verify_login_otp.html",
                    csrf_token=saved_csrf,
                    error=f"You have reached the maximum of {cfg.get('otp_max_resends')} resends within {cfg.humanize_seconds(cfg.get('otp_window_min') * 60)}. Please wait before requesting another code.",
                    resend_wait_seconds=wait_seconds
                ), 429

            # Retrieve the account email.
            cursor.execute(
                """SELECT email
                   FROM users
                   WHERE id_number=%s
                     AND account_status='active'
                     AND email_verified=1
                   LIMIT 1""",
                (user_id,)
            )
            user = cursor.fetchone()

            if not user:
                connection.rollback()
                session.clear()
                return redirect(url_for("main.login"))

            # Generate a fresh six-digit OTP and hash it.
            otp = f"{secrets.randbelow(1_000_000):06d}"
            otp_hash = password_hasher.hash(otp)

            # Cancel any previously active login OTP.
            cursor.execute(
                """UPDATE otp_codes
                   SET cancelled_at=NOW()
                   WHERE user_id=%s
                     AND purpose='login'
                     AND used_at IS NULL
                     AND cancelled_at IS NULL""",
                (user_id,)
            )

            # Store the new OTP with a five-minute expiry.
            cursor.execute(
                """INSERT INTO otp_codes
                   (user_id, otp_hash, purpose, expires_at,
                    attempts, resend_count, last_sent_at)
                   VALUES (
                       %s, %s, 'login',
                       DATE_ADD(NOW(), INTERVAL %s MINUTE),
                       0, %s, NOW()
                   )""",
                (user_id, otp_hash, cfg.get("otp_min"), record["resend_count"] + 1)
            )

        connection.commit()

    except Exception:
        connection.rollback()
        current_app.logger.exception("RepairHub login OTP resend database operation failed.")

        return render_template(
            "verify_login_otp.html",
            csrf_token=saved_csrf,
            error="Could not request another code. Please try again later.",
            resend_wait_seconds=cfg.get("otp_resend_wait")
        ), 500

    finally:
        connection.close()

    # Send the new OTP after the database transaction succeeds.
    try:
        _send_login_otp_email(user["email"], otp)

    except Exception:
        current_app.logger.exception("RepairHub login OTP resend email delivery failed.")

        return render_template(
            "verify_login_otp.html",
            csrf_token=saved_csrf,
            error="The new code could not be emailed. Please try again later.",
            resend_wait_seconds=cfg.get("otp_resend_wait")
        ), 503

    _write_activity_event("OTP_SENT", user_id, details="Login OTP resent.")
    return redirect(url_for("main.verify_login_otp"))


# ============================================================
# FORGOT PASSWORD / PASSWORD RESET
# ============================================================



def _reset_csrf():
    token = secrets.token_urlsafe(32)
    session["reset_csrf"] = token
    return token


def _reset_template(template, error=None, success=None, status=200, **context):
    """Render a recovery page as a Flask Response, never a nested tuple."""
    token = session.get("reset_csrf") or _reset_csrf()
    return make_response(
        render_template(
            template, csrf_token=token, error=error, success=success,
            captcha_url=url_for("main.captcha"), **context
        ),
        status
    )


def _send_password_reset_otp_email(recipient, otp):
    host = os.getenv("MAIL_SERVER")
    port = int(os.getenv("MAIL_PORT", "587"))
    username = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")
    sender = os.getenv("MAIL_DEFAULT_SENDER")
    use_tls = os.getenv("MAIL_USE_TLS", "True").lower() in {"true", "1", "yes"}
    if not all((host, username, password, sender)):
        raise RuntimeError("Mail settings are incomplete.")
    message = EmailMessage()
    message["Subject"] = "Your RepairHub password reset code"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f"Your RepairHub password reset code is {otp}.\n\n"
        f"This code expires in {cfg.humanize_seconds(cfg.get('otp_min') * 60)} and can be used only once. "
        "If you did not request this code, you can ignore this email."
    )
    with smtplib.SMTP(host, port, timeout=20) as server:
        if use_tls:
            server.starttls()
        server.login(username, password)
        server.send_message(message)


def _password_policy_error(password):
    return cfg.password_policy_error(password)


@main.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "GET":
        session.pop("pending_password_reset_user", None)
        session.pop("password_reset_verified", None)
        session.pop("reset_question_stage", None)
        session.pop("reset_account_valid", None)
        session["reset_csrf"] = secrets.token_urlsafe(32)
        session.pop("captcha_answer", None)
        return _reset_template("forgot_password.html", stage="identify")

    saved = session.get("reset_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf()

    # Stage 1: username + CAPTCHA.
    username = _value(request.form, "username")
    captcha = _value(request.form, "captcha").upper()
    expected = session.pop("captcha_answer", "")
    if not expected or not hmac.compare_digest(captcha, expected):
        _write_activity_event("CAPTCHA_FAILED", username=username,
                              details="Password recovery CAPTCHA validation failed.")
        session["reset_csrf"] = secrets.token_urlsafe(32)
        return _reset_template("forgot_password.html", error="Incorrect or expired CAPTCHA. Please try again.", stage="identify", username=username), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT id_number FROM users
                   WHERE username=%s AND account_status='active' AND email_verified=1
                   LIMIT 1""", (username,)
            )
            user = cursor.fetchone()
            if not user:
                connection.rollback()
                session["pending_password_reset_user"] = None
                session["reset_question_ids"] = []
                session["reset_question_stage"] = True
                session["reset_account_valid"] = False
                session["reset_csrf"] = secrets.token_urlsafe(32)
                return _reset_template(
                    "forgot_password.html",
                    stage="question", questions=SECURITY_QUESTIONS
                )
            cursor.execute(
                """SELECT question_id FROM user_auth_answers
                   WHERE user_id=%s ORDER BY question_id""", (user["id_number"],)
            )
            rows = cursor.fetchall()
            if len(rows) != 3:
                connection.rollback()
                current_app.logger.warning("Password recovery security answers incomplete for user %s", user["id_number"])
                session["pending_password_reset_user"] = None
                session["reset_question_ids"] = []
                session["reset_question_stage"] = True
                session["reset_account_valid"] = False
                session["reset_csrf"] = secrets.token_urlsafe(32)
                return _reset_template("forgot_password.html", stage="question", questions=SECURITY_QUESTIONS)
            _log_activity(cursor, "RESET_REQUESTED", user["id_number"], username,
                          "Password recovery was requested.")
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Forgot password account lookup failed.")
        return _reset_template("forgot_password.html", error="Recovery could not be started. Please try again later.", stage="identify"), 500
    finally:
        connection.close()

    session["pending_password_reset_user"] = user["id_number"]
    session["reset_question_ids"] = [row["question_id"] for row in rows]
    session["reset_question_stage"] = True
    session["reset_account_valid"] = True
    session["reset_csrf"] = secrets.token_urlsafe(32)
    session.pop("captcha_answer", None)
    return _reset_template("forgot_password.html", stage="question", questions=SECURITY_QUESTIONS)


@main.route("/verify-security-answer", methods=["POST"])
def verify_security_answer():
    user_id = session.get("pending_password_reset_user")
    reset_account_valid = bool(session.get("reset_account_valid"))
    saved = session.get("reset_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not session.get("reset_question_stage") or not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf()

    try:
        question_id = int(_value(request.form, "question_id"))
    except ValueError:
        question_id = -1
    answer = _value(request.form, "answer").lower()
    confirm = _value(request.form, "confirm_answer").lower()
    questions = SECURITY_QUESTIONS
    if question_id not in SECURITY_QUESTIONS:
        return _reset_template("forgot_password.html", error="Select a valid security question.", stage="question", questions=questions), 400
    if not answer or answer != confirm:
        return _reset_template("forgot_password.html", error="Your answers do not match. Please enter the same answer twice.", stage="question", questions=questions), 400

    # Unknown usernames receive the same question screen as valid usernames.
    # A generic answer failure avoids confirming whether the username exists.
    if not reset_account_valid or not user_id:
        session["reset_csrf"] = secrets.token_urlsafe(32)
        return _reset_template("forgot_password.html", error="The answer is incorrect. Please try again.", stage="question", questions=questions), 401

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT locked_until FROM account_lockouts WHERE user_id=%s", (user_id,))
            lockout = cursor.fetchone()
            if lockout and lockout["locked_until"] and lockout["locked_until"] > datetime.now():
                connection.rollback()
                seconds = max(1, int((lockout["locked_until"] - datetime.now()).total_seconds()))
                return _reset_template("forgot_password.html", error=f"Your account is temporarily locked. Please wait {seconds} seconds.", stage="question", questions=SECURITY_QUESTIONS), 429
            cursor.execute(
                """SELECT answer_hash FROM user_auth_answers
                   WHERE user_id=%s AND question_id=%s LIMIT 1""", (user_id, question_id)
            )
            record = cursor.fetchone()
            valid = False
            if record:
                try:
                    password_hasher.verify(record["answer_hash"], answer)
                    valid = True
                except VerificationError:
                    valid = False
            if not valid:
                locked_seconds, ip_blocked, alert_tier = _record_failed_login(
                    cursor, "password-recovery", user_id, _login_ip(), "security_answer"
                )
                connection.commit()
                if alert_tier:
                    _send_lockout_alert_for_user(user_id, alert_tier, _login_ip())
                session["reset_csrf"] = secrets.token_urlsafe(32)
                msg = "Too many failed attempts. This network has been temporarily blocked." if ip_blocked else (f"Your account is temporarily locked. Please wait {locked_seconds} seconds." if locked_seconds else "The answer is incorrect. Please try again.")
                return _reset_template("forgot_password.html", error=msg, stage="question", questions=SECURITY_QUESTIONS), 429 if (ip_blocked or locked_seconds) else 401

            cursor.execute(
                """SELECT email FROM users WHERE id_number=%s
                   AND account_status='active' AND email_verified=1 LIMIT 1""", (user_id,)
            )
            user = cursor.fetchone()
            if not user:
                connection.rollback()
                session.clear()
                return redirect(url_for("main.login"))
            otp = f"{secrets.randbelow(1_000_000):06d}"
            cursor.execute(
                """UPDATE otp_codes SET cancelled_at=NOW()
                   WHERE user_id=%s AND purpose='password_reset'
                   AND used_at IS NULL AND cancelled_at IS NULL""", (user_id,)
            )
            cursor.execute(
                """INSERT INTO otp_codes
                   (user_id, otp_hash, purpose, expires_at, attempts, resend_count, last_sent_at)
                   VALUES (%s,%s,'password_reset',DATE_ADD(NOW(), INTERVAL %s MINUTE),0,0,NOW())""",
                (user_id, password_hasher.hash(otp), cfg.get("otp_min"))
            )
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Security answer verification failed.")
        return _reset_template("forgot_password.html", error="Recovery could not be completed. Please try again.", stage="question", questions=SECURITY_QUESTIONS), 500
    finally:
        connection.close()

    try:
        _send_password_reset_otp_email(user["email"], otp)
    except Exception:
        current_app.logger.exception("Password reset OTP email delivery failed.")
        return _reset_template("forgot_password.html", error="We could not send the reset code. Please try again later.", stage="question", questions=SECURITY_QUESTIONS), 503

    _write_activity_event("OTP_SENT", user_id, details="Password reset OTP sent.")
    session["reset_stage"] = "otp"
    session["reset_csrf"] = secrets.token_urlsafe(32)
    return redirect(url_for("main.verify_reset_otp"))


@main.route("/verify-reset-otp", methods=["GET", "POST"])
def verify_reset_otp():
    user_id = session.get("pending_password_reset_user")
    if not user_id or session.get("reset_stage") != "otp":
        return redirect(url_for("main.forgot_password"))
    if request.method == "GET":
        session["reset_csrf"] = secrets.token_urlsafe(32)
        return _reset_template("verify_reset_otp.html", resend_wait_seconds=cfg.get("otp_resend_wait"))
    saved = session.get("reset_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf()
    submitted = _value(request.form, "otp")
    if not re.fullmatch(r"\d{6}", submitted):
        return _reset_template("verify_reset_otp.html", error="Enter the six-digit code.", resend_wait_seconds=0), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT otp_id, otp_hash, expires_at, attempts FROM otp_codes
                   WHERE user_id=%s AND purpose='password_reset'
                   AND used_at IS NULL AND cancelled_at IS NULL
                   ORDER BY otp_id DESC LIMIT 1""", (user_id,)
            )
            record = cursor.fetchone()
            if not record:
                connection.rollback()
                return _reset_template("verify_reset_otp.html", error="No active reset code. Start recovery again.", resend_wait_seconds=0), 400
            if record["expires_at"] <= datetime.now() or record["attempts"] >= 3:
                cursor.execute("UPDATE otp_codes SET cancelled_at=NOW() WHERE otp_id=%s", (record["otp_id"],))
                connection.commit()
                return _reset_template("verify_reset_otp.html", error="This code expired or was cancelled. Start recovery again.", resend_wait_seconds=0), 400
            try:
                password_hasher.verify(record["otp_hash"], submitted)
                valid = True
            except VerificationError:
                valid = False
            if not valid:
                attempts = record["attempts"] + 1
                cursor.execute("UPDATE otp_codes SET attempts=%s, cancelled_at=IF(%s>=3,NOW(),cancelled_at) WHERE otp_id=%s", (attempts, attempts, record["otp_id"]))
                _log_activity(cursor, "OTP_FAILED", user_id, details="Incorrect password reset OTP.")
                connection.commit()
                left = max(0, 3-attempts)
                return _reset_template("verify_reset_otp.html", error=("Code cancelled after three failed attempts. Start recovery again." if not left else f"Incorrect code. {left} attempt(s) remaining."), resend_wait_seconds=0), 400
            cursor.execute("UPDATE otp_codes SET used_at=NOW() WHERE otp_id=%s", (record["otp_id"],))
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Password reset OTP verification failed.")
        return _reset_template("verify_reset_otp.html", error="Verification failed. Please try again.", resend_wait_seconds=0), 500
    finally:
        connection.close()
    session["password_reset_verified"] = True
    session["reset_stage"] = "change"
    session["reset_csrf"] = secrets.token_urlsafe(32)
    return redirect(url_for("main.change_password"))


@main.route("/change-password", methods=["GET", "POST"])
def change_password():
    user_id = session.get("pending_password_reset_user")
    if not user_id or not session.get("password_reset_verified") or session.get("reset_stage") != "change":
        return redirect(url_for("main.forgot_password"))
    if request.method == "GET":
        session["reset_csrf"] = secrets.token_urlsafe(32)
        return _reset_template("change_password.html")
    saved = session.get("reset_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf()
    password = request.form.get("password", "")
    confirm = request.form.get("confirm_password", "")
    if password != confirm:
        return _reset_template("change_password.html", error="Mismatch Password."), 400
    policy_error = _password_policy_error(password)
    if policy_error:
        return _reset_template("change_password.html", error=policy_error), 400

    connection = get_db_connection()
    email = None
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT password_hash, email FROM users WHERE id_number=%s AND account_status='active' LIMIT 1", (user_id,))
            user = cursor.fetchone()
            if not user:
                connection.rollback()
                session.clear()
                return redirect(url_for("main.login"))
            hashes = [user["password_hash"]]
            history_keep = cfg.get("pass_history")
            if history_keep > 0:
                cursor.execute("SELECT password_hash FROM password_history WHERE user_id=%s ORDER BY created_at DESC, history_id DESC LIMIT %s", (user_id, history_keep))
                hashes.extend(row["password_hash"] for row in cursor.fetchall())
            for old_hash in hashes:
                try:
                    if password_hasher.verify(old_hash, password):
                        connection.rollback()
                        return _reset_template("change_password.html", error="You cannot reuse a recent password."), 400
                except VerificationError:
                    pass
            new_hash = password_hasher.hash(password)
            cursor.execute("INSERT INTO password_history (user_id, password_hash) VALUES (%s,%s)", (user_id, user["password_hash"]))
            cursor.execute("UPDATE users SET password_hash=%s, updated_at=NOW() WHERE id_number=%s", (new_hash, user_id))
            cursor.execute("""DELETE FROM password_history WHERE user_id=%s AND history_id NOT IN
                           (SELECT history_id FROM (SELECT history_id FROM password_history WHERE user_id=%s ORDER BY created_at DESC, history_id DESC LIMIT %s) AS recent)""", (user_id, user_id, history_keep))
            cursor.execute("UPDATE otp_codes SET cancelled_at=NOW() WHERE user_id=%s AND purpose='password_reset' AND used_at IS NULL AND cancelled_at IS NULL", (user_id,))
            cursor.execute("UPDATE account_lockouts SET consecutive_failures=0,current_tier=0,locked_until=NULL,updated_at=NOW() WHERE user_id=%s", (user_id,))
            try:
                cursor.execute("DELETE FROM remember_tokens WHERE user_id=%s", (user_id,))
            except ProgrammingError:
                # "Remember me" is optional.  If its table is missing the password
                # must still be changed (this was the cause of "Password could not
                # be changed").  The start-up upgrade creates the table.
                current_app.logger.warning("remember_tokens table is missing; skipped signing out remembered devices.")
            _log_activity(cursor, "PASSWORD_CHANGED", user_id,
                          details="Password changed through verified recovery; all remembered devices signed out.")
            email = user["email"]
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Password change database operation failed.")
        return _reset_template("change_password.html", error="Password could not be changed. Please try again later."), 500
    finally:
        connection.close()

    try:
        message = EmailMessage()
        message["Subject"] = "Your RepairHub password was changed"
        message["From"] = os.getenv("MAIL_DEFAULT_SENDER")
        message["To"] = email
        message.set_content(
            "Your RepairHub account password was successfully changed.\n\n"
            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (Philippine time)\n"
            f"IP address: {_login_ip()}\n"
            f"Browser/device: {request.headers.get('User-Agent', 'Not available')}\n\n"
            "If you did not make this change, use Forgot Password to secure your account "
            "and contact support. Never share your password or verification codes.\n"
        )
        host = os.getenv("MAIL_SERVER")
        port = int(os.getenv("MAIL_PORT", "587"))
        mail_user = os.getenv("MAIL_USERNAME")
        mail_password = os.getenv("MAIL_PASSWORD")
        if not all((host, message["From"], mail_user, mail_password)):
            raise RuntimeError("Mail settings are incomplete.")
        with smtplib.SMTP(host, port, timeout=20) as server:
            if os.getenv("MAIL_USE_TLS", "True").lower() in {"true", "1", "yes"}:
                server.starttls()
            server.login(mail_user, mail_password)
            server.send_message(message)
        _write_activity_event("ALERT_EMAIL_SENT", user_id, details="Password change notification email sent.")
    except Exception:
        current_app.logger.exception("Password change notification email failed.")

    session.clear()
    response = make_response(redirect(url_for("main.login", password_changed="1")))
    return _clear_remember_cookie(response, user_id)


@main.route("/resend-reset-otp", methods=["POST"])
def resend_reset_otp():
    user_id = session.get("pending_password_reset_user")
    saved = session.get("reset_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not user_id or session.get("reset_stage") != "otp" or not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf()
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT otp_id,resend_count,last_sent_at FROM otp_codes WHERE user_id=%s AND purpose='password_reset' ORDER BY otp_id DESC LIMIT 1 FOR UPDATE", (user_id,))
            old = cursor.fetchone()
            if not old:
                connection.rollback()
                return redirect(url_for("main.forgot_password"))
            elapsed = (datetime.now() - old["last_sent_at"]).total_seconds()
            resend_gap = cfg.get("otp_resend_wait")
            if elapsed < resend_gap:
                connection.rollback()
                wait = max(1, int(resend_gap-elapsed))
                return _reset_template("verify_reset_otp.html", error=f"Please wait {wait} seconds before requesting another code.", resend_wait_seconds=wait), 429
            cursor.execute("SELECT COUNT(*) AS total, MIN(created_at) AS oldest FROM otp_codes WHERE user_id=%s AND purpose='password_reset' AND created_at>=NOW()-INTERVAL %s MINUTE", (user_id, cfg.get("otp_window_min")))
            recent = cursor.fetchone()
            if recent["total"] >= cfg.get("otp_max_resends") + 1:
                connection.rollback()
                wait = max(1, int((recent["oldest"]+timedelta(minutes=cfg.get("otp_window_min"))-datetime.now()).total_seconds()))
                return _reset_template("verify_reset_otp.html", error=f"Maximum of {cfg.get('otp_max_resends')} resends reached. Please wait before trying again.", resend_wait_seconds=wait), 429
            cursor.execute("SELECT email FROM users WHERE id_number=%s AND account_status='active' AND email_verified=1", (user_id,))
            user = cursor.fetchone()
            if not user:
                connection.rollback()
                session.clear()
                return redirect(url_for("main.login"))
            otp = f"{secrets.randbelow(1_000_000):06d}"
            cursor.execute("UPDATE otp_codes SET cancelled_at=NOW() WHERE user_id=%s AND purpose='password_reset' AND used_at IS NULL AND cancelled_at IS NULL", (user_id,))
            cursor.execute("INSERT INTO otp_codes (user_id,otp_hash,purpose,expires_at,attempts,resend_count,last_sent_at) VALUES (%s,%s,'password_reset',DATE_ADD(NOW(),INTERVAL %s MINUTE),0,%s,NOW())", (user_id,password_hasher.hash(otp),cfg.get("otp_min"),old["resend_count"]+1))
        connection.commit()
    except Exception:
        connection.rollback()
        current_app.logger.exception("Password reset OTP resend failed.")
        return _reset_template("verify_reset_otp.html", error="Could not resend the code. Please try again later.", resend_wait_seconds=cfg.get("otp_resend_wait")), 500
    finally:
        connection.close()
    try:
        _send_password_reset_otp_email(user["email"], otp)
    except Exception:
        current_app.logger.exception("Password reset OTP resend email failed.")
        return _reset_template("verify_reset_otp.html", error="The code could not be emailed. Please try again later.", resend_wait_seconds=cfg.get("otp_resend_wait")), 503
    _write_activity_event("OTP_SENT", user_id, details="Password reset OTP resent.")
    session["reset_csrf"] = secrets.token_urlsafe(32)
    return redirect(url_for("main.verify_reset_otp"))


def _admin_access_allowed():
    """Verify the current database role; never trust a role value from a form."""
    user_id = session.get("authenticated_user_id")
    if not user_id:
        return False
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT role, account_status FROM users WHERE id_number=%s LIMIT 1",
                (user_id,)
            )
            row = cursor.fetchone()
        return bool(row and str(row["role"]).lower() == "admin" and row["account_status"] == "active")
    except Exception:
        current_app.logger.exception("Admin role verification failed.")
        return False
    finally:
        if connection:
            connection.close()


def _require_admin():
    if not session.get("authenticated_user_id"):
        _write_activity_event("ADMIN_ACCESS_DENIED", details="Unauthenticated access attempt to an admin page.")
        return redirect(url_for("main.login"))
    if not _admin_access_allowed():
        _write_activity_event("ADMIN_ACCESS_DENIED", session.get("authenticated_user_id"),
                              session.get("authenticated_username"),
                              "Non-admin access attempt to an admin page.")
        abort(403)
    return None


def _dashboard_payload():
    """Build dashboard data with bound SQL parameters and validated filters."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET time_zone = '+08:00'")
            cursor.execute("SELECT COUNT(*) AS total FROM activity_logs WHERE event_type='LOGIN_SUCCESS' AND created_at >= NOW()-INTERVAL 24 HOUR")
            successful_logins = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM login_attempts WHERE successful=0 AND attempted_at >= NOW()-INTERVAL 24 HOUR AND attempt_type='login'")
            failed_logins = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM account_lockouts WHERE locked_until > NOW()")
            locked_accounts = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(DISTINCT ip_address) AS total FROM ip_blocks WHERE expires_at > NOW()")
            blocked_ips = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM activity_logs WHERE event_type='OTP_SENT' AND created_at >= NOW()-INTERVAL 24 HOUR")
            otps_sent = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM activity_logs WHERE event_type='OTP_FAILED' AND created_at >= NOW()-INTERVAL 24 HOUR")
            otps_failed = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM activity_logs WHERE event_type='ALERT_EMAIL_SENT' AND created_at >= NOW()-INTERVAL 24 HOUR")
            alert_emails = cursor.fetchone()["total"]

            cursor.execute("""SELECT DATE_FORMAT(attempted_at, '%Y-%m-%d %H:00:00') AS hour_label, COUNT(*) AS total
                           FROM login_attempts WHERE successful=0 AND attempt_type='login'
                           AND attempted_at >= NOW()-INTERVAL 24 HOUR
                           GROUP BY DATE_FORMAT(attempted_at, '%Y-%m-%d %H:00:00')
                           ORDER BY hour_label""")
            hourly_rows = cursor.fetchall()
            cursor.execute("""SELECT ip_address, COUNT(*) AS failures,
                           EXISTS(SELECT 1 FROM ip_blocks b WHERE b.ip_address=la.ip_address AND b.expires_at>NOW()) AS is_blocked
                           FROM login_attempts la WHERE successful=0 AND attempt_type='login'
                           AND attempted_at >= NOW()-INTERVAL 24 HOUR
                           GROUP BY ip_address ORDER BY failures DESC LIMIT 5""")
            top_ips = cursor.fetchall()
            cursor.execute("SELECT pattern_type, target, details, detected_at FROM security_flags ORDER BY detected_at DESC LIMIT 20")
            flags = cursor.fetchall()

            filters = {
                "start": request.args.get("start", "").strip(),
                "end": request.args.get("end", "").strip(),
                "event_type": request.args.get("event_type", "").strip().upper(),
                "username": request.args.get("username", "").strip()[:255],
                "ip": request.args.get("ip", "").strip()[:45],
            }
            where = []
            params = []
            if filters["start"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", filters["start"]):
                where.append("created_at >= %s")
                params.append(filters["start"] + " 00:00:00")
            if filters["end"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", filters["end"]):
                where.append("created_at < DATE_ADD(%s, INTERVAL 1 DAY)")
                params.append(filters["end"] + " 00:00:00")
            if filters["event_type"] in ACTIVITY_EVENT_TYPES:
                where.append("event_type=%s")
                params.append(filters["event_type"])
            if filters["username"]:
                where.append("username_typed LIKE %s")
                params.append("%" + filters["username"] + "%")
            if filters["ip"]:
                where.append("ip_address=%s")
                params.append(filters["ip"])
            sql = "SELECT log_id,event_type,username_typed,user_id,ip_address,user_agent,details,created_at FROM activity_logs"
            if where:
                sql += " WHERE " + " AND ".join(where)
            sql += " ORDER BY created_at DESC LIMIT 50"
            cursor.execute(sql, tuple(params))
            events = cursor.fetchall()

        # Build a continuous 24-hour chart, including zero-count hours.
        chart_labels = []
        chart_values = []
        count_by_hour = {str(row["hour_label"]): int(row["total"]) for row in hourly_rows}
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        for offset in range(23, -1, -1):
            hour = now - timedelta(hours=offset)
            key = hour.strftime("%Y-%m-%d %H:00:00")
            chart_labels.append(hour.strftime("%b %d %H:%M"))
            chart_values.append(count_by_hour.get(key, 0))

        def serialise(rows):
            result = []
            for row in rows:
                result.append({k: (v.isoformat(sep=" ") if isinstance(v, datetime) else v) for k, v in row.items()})
            return result

        return {
            "summary": {"successful_logins": successful_logins, "failed_logins": failed_logins,
                        "locked_accounts": locked_accounts, "blocked_ips": blocked_ips,
                        "otps_sent": otps_sent, "otps_failed": otps_failed,
                        "alert_emails": alert_emails},
            "chart": {"labels": chart_labels, "values": chart_values},
            "top_ips": serialise(top_ips), "flags": serialise(flags),
            "events": serialise(events), "filters": filters,
            "event_types": sorted(ACTIVITY_EVENT_TYPES),
        }
    finally:
        connection.close()


@main.route("/admin/security-dashboard")
def admin_security_dashboard():
    denied = _require_admin()
    if denied is not None:
        return denied
    _write_activity_event("ADMIN_VIEWED_DASHBOARD", session.get("authenticated_user_id"),
                          session.get("authenticated_username"), "Admin viewed security dashboard.")
    try:
        data = _dashboard_payload()
    except Exception:
        current_app.logger.exception("Admin security dashboard query failed.")
        abort(500)
    from app import appointments  # imported here: appointments.py imports this module
    try:
        appt_overview = appointments.admin_overview()
    except Exception:
        current_app.logger.exception("Appointment overview failed for the admin dashboard.")
        appt_overview = None
    return render_template("admin_security_dashboard.html", data=data, appt_overview=appt_overview)


@main.route("/admin/api/security-dashboard")
def admin_security_dashboard_api():
    denied = _require_admin()
    if denied is not None:
        return denied
    _write_activity_event("ADMIN_VIEWED_DASHBOARD", session.get("authenticated_user_id"),
                          session.get("authenticated_username"), "Admin requested security dashboard API data.")
    try:
        return jsonify(_dashboard_payload())
    except Exception:
        current_app.logger.exception("Admin security dashboard API failed.")
        return jsonify({"error": "Dashboard data is temporarily unavailable."}), 500


@main.route("/dashboard")
def dashboard():
    user_id = session.get("authenticated_user_id")
    if not user_id:
        return redirect(url_for("main.login"))
    return _render_dashboard(user_id)


def _render_dashboard(user_id, appt_form=None, appt_errors=None, status=200):
    """The customer dashboard: device status, appointment form and appointment list."""
    from app import appointments  # imported here: appointments.py imports this module

    remember_until = None
    raw = _remember_raw_for(user_id)
    if raw:
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                row = _lookup_remember(cursor, raw)
            connection.rollback()
            if row and row["user_id"] == user_id:
                remember_until = row["expires_at"].strftime("%b %d, %Y %I:%M %p")
        except Exception:
            current_app.logger.exception("Could not read remember-me status.")
        finally:
            connection.close()

    context = appointments.customer_dashboard_context(user_id, appt_form, appt_errors)
    return render_template(
        "dashboard.html",
        username=session.get("authenticated_username"),
        role=session.get("authenticated_role", "customer"),
        logout_csrf=session.get("logout_csrf", ""),
        remember_until=remember_until,
        remember_failed=session.pop("remember_failed", False),
        **context,
    ), status


def _require_session_csrf():
    """CSRF check for any POST made while signed in (token lives in the session)."""
    saved = session.get("logout_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf()


@main.route("/session-activity", methods=["POST"])
def session_activity():
    """Heartbeat from the dashboard. The idle-timeout hook already refreshed last_activity."""
    if not session.get("authenticated_user_id"):
        return redirect(url_for("main.login", reason="idle"))
    saved = session.get("logout_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _reject_csrf()
    return ("", 204)


@main.route("/logout", methods=["POST"])
def logout():
    saved = session.get("logout_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not saved or not supplied or not hmac.compare_digest(saved, supplied):
        _write_activity_event("CSRF_REJECTED", session.get("authenticated_user_id"),
                              session.get("authenticated_username"), "Logout CSRF validation failed.")
        _reject_csrf()
    logged_out_user = session.get("authenticated_user_id")
    session.clear()
    response = make_response(redirect(url_for("main.login")))
    # Log out ends this session only.  The device stays "remembered" until its
    # token expires (no email code needed), but the password is required again
    # and the browser is not signed straight back in.  "Forget this device"
    # on the dashboard removes the token completely.
    if _remember_raw_for(logged_out_user):
        _set_signed_out_cookie(response)
    return response


@main.route("/forget-device", methods=["POST"])
def forget_device():
    """Remove this browser's remember-me token (use on a shared computer)."""
    user_id = session.get("authenticated_user_id")
    if not user_id:
        return redirect(url_for("main.login"))
    _require_session_csrf()
    _revoke_remember_token(_remember_raw_for(user_id), user_id)
    response = make_response(redirect(url_for("main.dashboard")))
    _clear_signed_out_cookie(response)
    return _clear_remember_cookie(response, user_id)


@main.app_context_processor
def inject_logout_csrf():
    if session.get("authenticated_user_id") and not session.get("logout_csrf"):
        session["logout_csrf"] = secrets.token_urlsafe(32)
    return {"logout_csrf_token": session.get("logout_csrf", ""), "cfg": cfg.TemplateAccessor()}


@main.after_app_request
def add_security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.endpoint != "static":
        # Stops the Back button from showing a signed-in page after logout.
        response.headers["Cache-Control"] = "no-store"
    return response