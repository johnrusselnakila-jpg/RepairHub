"""End-to-end checks for the RepairHub login rules (needs a MySQL/MariaDB test DB).

Run from the project root with the schema loaded into a SCRATCH database:

    set DB_NAME=repairhub_db  (or any scratch DB)   &&  python tests/test_auth_flow.py

WARNING: it empties login_attempts, ip_blocks, account_lockouts, otp_codes,
remember_tokens, activity_logs and creates/deletes one user called "testuser1". Do not run it
against a database holding data you care about.
"""
import os
import re
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("SERIAL_ENCRYPTION_KEY", "00" * 32)

from argon2 import PasswordHasher  # noqa: E402

from app import create_app  # noqa: E402
from app import routes  # noqa: E402
from database import get_db_connection  # noqa: E402

app = create_app()
app.config["TESTING"] = True
ph = PasswordHasher()
PASSWORD = "Str0ng!Pass"
SENT = {}
routes._send_login_otp_email = lambda to, otp: SENT.__setitem__("login", otp)
routes._send_lockout_alert_for_user = lambda *a, **k: None

passed = 0


def check(label, condition):
    global passed
    assert condition, "FAILED: " + label
    passed += 1
    print("  ok  -", label)


def sql(query, args=()):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, args)
            rows = cur.fetchall()
        conn.commit()
        return rows
    finally:
        conn.close()


def reset():
    for t in ("login_attempts", "ip_blocks", "account_lockouts", "otp_codes", "remember_tokens", "activity_logs"):
        sql(f"DELETE FROM {t}")


def make_user():
    reset()
    sql("DELETE FROM users WHERE id_number='9999-0001'")
    sql("""INSERT INTO users (id_number, first_name, family_name, birthdate, purok_street,
           barangay, municipality_city, province, country, zip_code, email, username,
           password_hash, contact_number, preferred_contact_method, role, email_verified,
           privacy_consent, account_status)
           VALUES ('9999-0001','Test','User','2000-01-01','Street','Brgy','City','Prov','Philippines',
           '8600','t@example.com','testuser1',%s,'09123456789','Email','customer',1,1,'active')""",
        (ph.hash(PASSWORD),))


def login(client, remember=False, password=PASSWORD, user="testuser1", url="/login"):
    client.get(url)
    with client.session_transaction() as s:
        s["captcha_answer"] = "ABC234"
        csrf = s["login_csrf"]
    data = {"csrf_token": csrf, "username": user, "password": password, "captcha": "ABC234"}
    if remember:
        data["remember"] = "1"
    return client.post("/login", data=data)


def submit_otp(client, otp=None):
    client.get("/verify-login-otp")
    with client.session_transaction() as s:
        csrf = s["login_otp_csrf"]
    return client.post("/verify-login-otp", data={"csrf_token": csrf, "otp": otp or SENT["login"]})


def cookie_value(resp):
    for header in resp.headers.getlist("Set-Cookie"):
        if header.startswith("rh_remember=") or (
                header.startswith("rh_remember_") and not header.startswith("rh_remember_last=")):
            return header
    return None


make_user()

print("Pages")
c = app.test_client()
r = c.get("/")
check("landing page renders", r.status_code == 200 and b"made <span>simple" in r.data)
check("aura layers present (5)", all(f"aura-layer-{i}".encode() in r.data for i in range(1, 6)))
r = c.get("/login")
check("login page has Remember me for 7 days", b"Remember me for 7 days" in r.data)
check("register page renders", c.get("/register").status_code == 200)
check("404 page themed", b"aura-bg" in c.get("/nope").data)

print("Seed values: lockouts, forgot-password link, IP block")
reset()
c = app.test_client()
r = login(c, password="wrong")
check("1st failure -> 401, no Forgot Password yet", r.status_code == 401 and b"Forgot Password?" not in r.data)
r = login(c, password="wrong")
r = c.get("/login")
check("Forgot Password appears after 2 failures", b"Forgot Password?" in r.data)
r = login(c, password="wrong")
check("3rd failure -> 15 s lockout (tier 1)", r.status_code == 429 and b"15 seconds" in r.data)
lock = sql("SELECT TIMESTAMPDIFF(SECOND, NOW(), locked_until) AS s, current_tier FROM account_lockouts")[0]
check("tier 1 stored (15 s)", lock["current_tier"] == 1 and 12 <= lock["s"] <= 15)
sql("UPDATE account_lockouts SET locked_until=NULL")
for _ in range(3):
    r = login(c, password="wrong")
lock = sql("SELECT TIMESTAMPDIFF(SECOND, NOW(), locked_until) AS s, current_tier FROM account_lockouts")[0]
check("6th failure -> 30 s lockout (tier 2)", lock["current_tier"] == 2 and 27 <= lock["s"] <= 30)
sql("UPDATE account_lockouts SET locked_until=NULL")
for _ in range(3):
    r = login(c, password="wrong")
lock = sql("SELECT TIMESTAMPDIFF(SECOND, NOW(), locked_until) AS s, current_tier FROM account_lockouts")[0]
check("9th failure -> 60 s lockout (tier 3)", lock["current_tier"] == 3 and 57 <= lock["s"] <= 60)
sql("UPDATE account_lockouts SET locked_until=NULL")
r = login(c, password="wrong")
r = login(c, password="wrong")
blocked = sql("SELECT COUNT(*) AS n FROM ip_blocks")[0]["n"]
check("IP blocked after 10 failures in 10 minutes", blocked == 1)
r = login(c)
check("blocked IP cannot log in even with the right password", r.status_code == 429)

print("OTP login without Remember me")
reset()
c = app.test_client()
r = login(c)
check("correct password -> OTP page", r.status_code == 302 and "/verify-login-otp" in r.headers["Location"])
exp = sql("SELECT TIMESTAMPDIFF(MINUTE, NOW(), expires_at) AS m FROM otp_codes")[0]["m"]
check("OTP expires in 5 minutes", exp in (4, 5))
r = submit_otp(c)
check("OTP accepted -> dashboard", r.status_code == 302 and r.headers["Location"].endswith("/dashboard"))
check("no remember cookie when box unchecked", cookie_value(r) is None)
check("dashboard loads", c.get("/dashboard").status_code == 200)
c.get("/dashboard")
with c.session_transaction() as s:
    s["last_activity"] = datetime.now().timestamp() - 16 * 60
r = c.get("/dashboard")
check("16 min idle -> redirected to login (idle timeout 15 min)", r.status_code == 302 and "reason=idle" in r.headers["Location"])
check("idle timeout logged", sql("SELECT COUNT(*) n FROM activity_logs WHERE event_type='SESSION_TIMEOUT'")[0]["n"] == 1)

print("Remember me for 7 days")
reset()
c = app.test_client()
login(c, remember=True)
r = submit_otp(c)
ck = cookie_value(r)
check("remember cookie set after OTP", ck is not None)
check("cookie is HttpOnly + SameSite", "HttpOnly" in ck and "SameSite=Lax" in ck)
check("cookie lasts 7 days", "Max-Age=604800" in ck)
raw = re.search(r"rh_remember(?:_[0-9-]+)?=([^;]+)", ck).group(1)
row = sql("SELECT token_hash, TIMESTAMPDIFF(HOUR, NOW(), expires_at) AS h FROM remember_tokens")[0]
check("only a hash is stored in the DB (not the token)", row["token_hash"] != raw and len(row["token_hash"]) == 64)
check("token expires in ~7 days", 166 <= row["h"] <= 168)
check("dashboard shows device remembered", b"Remembered" in c.get("/dashboard").data)

c2 = app.test_client()
c2.set_cookie("rh_remember", raw)
r = c2.get("/login")
check("new browser session auto-logs in (no password, no OTP)", r.status_code == 302 and r.headers["Location"].endswith("/dashboard"))
rotated = re.search(r"rh_remember(?:_[0-9-]+)?=([^;]+)", cookie_value(r)).group(1)
check("token is rotated on use", rotated != raw)
c3 = app.test_client()
c3.set_cookie("rh_remember", raw)
r = c3.get("/login")
check("old (rotated-out) token no longer works", r.status_code == 200)
check("stale cookie is cleared", cookie_value(r) is not None and "Max-Age=0" in cookie_value(r) or "Expires=Thu, 01 Jan 1970" in (cookie_value(r) or ""))
check("auto-login recorded in logs", sql("SELECT COUNT(*) n FROM activity_logs WHERE event_type='REMEMBER_ME_LOGIN'")[0]["n"] == 1)

print("Idle timeout on a remembered device: password needed, OTP skipped")
c2.get("/dashboard")
with c2.session_transaction() as s:
    s["last_activity"] = datetime.now().timestamp() - 16 * 60
r = c2.get("/dashboard")
check("idle -> login?reason=idle", "reason=idle" in r.headers["Location"])
r = c2.get("/login?reason=idle")
check("no silent auto-login after idle", r.status_code == 200 and b"15 minutes of inactivity" in r.data)
check("username pre-filled + welcome back", b'value="testuser1"' in r.data and b"Welcome back, testuser1" in r.data)
SENT.clear()
r = login(c2, url="/login?reason=idle")
check("password only (no OTP) on remembered device", r.status_code == 302 and r.headers["Location"].endswith("/dashboard") and "login" not in SENT)
with c2.session_transaction() as s:
    s.clear()
r = login(c2, password="wrong", url="/login?reason=idle")
check("wrong password still rejected on remembered device", r.status_code == 401)

print("Safety limits on remember me")
reset()
c4 = app.test_client()
c4.set_cookie("rh_remember", rotated)
sql("UPDATE users SET account_status='disabled'")
check("disabled account is not auto-logged-in", c4.get("/login").status_code == 200)
sql("UPDATE users SET account_status='active'")
sql("INSERT INTO account_lockouts (user_id, consecutive_failures, current_tier, locked_until) VALUES ('9999-0001',3,1,DATE_ADD(NOW(), INTERVAL 30 SECOND))")
check("locked account is not auto-logged-in", c4.get("/login").status_code == 200)
sql("DELETE FROM account_lockouts")
sql("UPDATE remember_tokens SET expires_at = DATE_SUB(NOW(), INTERVAL 1 MINUTE)")
check("expired (>7 days) token is rejected", c4.get("/login").status_code == 200)
reset()
c5 = app.test_client()
login(c5, remember=True)
r = submit_otp(c5)
raw5 = re.search(r"rh_remember(?:_[0-9-]+)?=([^;]+)", cookie_value(r)).group(1)
with c5.session_transaction() as s:
    csrf = s["logout_csrf"]
r = c5.post("/logout", data={"csrf_token": csrf})
check("logout redirects to login", r.status_code == 302)
check("logout keeps the device trusted (token still stored)", sql("SELECT COUNT(*) n FROM remember_tokens")[0]["n"] == 1)
check("logout sets the signed-out marker cookie", any(h.startswith("rh_signed_out=") for h in r.headers.getlist("Set-Cookie")))
c6 = app.test_client()
c6.set_cookie("rh_remember", raw5)
c6.set_cookie("rh_signed_out", "1")
check("no automatic sign-in right after logout", c6.get("/login").status_code == 200)
SENT.clear()
r = login(c6)
check("after logout: password only, NO email code", r.status_code == 302 and r.headers["Location"].endswith("/dashboard") and "login" not in SENT)
check("signed-out marker cleared by the new login", any(h.startswith("rh_signed_out=;") for h in r.headers.getlist("Set-Cookie")))
with c6.session_transaction() as s:
    csrf6 = s["logout_csrf"]
r = c6.post("/forget-device", data={"csrf_token": csrf6})
check("forget device removes the token", r.status_code == 302 and sql("SELECT COUNT(*) n FROM remember_tokens")[0]["n"] == 0)
c8 = app.test_client()
c8.set_cookie("rh_remember", raw5)
check("forgotten token is unusable", c8.get("/login").status_code == 200)

print("Registration no longer asks for a device")
r = app.test_client().get("/register")
check("register page has no device section", b"Primary Device" not in r.data and b"device_brand" not in r.data)

print("Appointments")
from datetime import date, timedelta  # noqa: E402
from app import settings as cfg  # noqa: E402
reset()
sql("DELETE FROM appointments")
sql("DELETE FROM devices WHERE user_id='9999-0001'")
sql("DELETE FROM system_settings")
cfg.invalidate()


def next_open_day(after=1):
    d = date.today() + timedelta(days=after)
    while d.weekday() == 6:      # default: closed on Sunday
        d += timedelta(days=1)
    return d


def customer_session():
    cl = app.test_client()
    login(cl)
    submit_otp(cl)
    with cl.session_transaction() as sess:
        return cl, sess["logout_csrf"]


def admin_session():
    cl = app.test_client()
    with cl.session_transaction() as sess:
        sess["authenticated_user_id"] = "9999-0002"
        sess["authenticated_username"] = "testadmin1"
        sess["authenticated_role"] = "admin"
        sess["last_activity"] = datetime.now().timestamp()
        sess["logout_csrf"] = "adm-csrf"
    return cl, "adm-csrf"


sql("DELETE FROM users WHERE id_number='9999-0002'")
sql("""INSERT INTO users (id_number, first_name, family_name, birthdate, purok_street,
       barangay, municipality_city, province, country, zip_code, email, username,
       password_hash, contact_number, preferred_contact_method, role, email_verified,
       privacy_consent, account_status)
       VALUES ('9999-0002','Test','Admin','1990-01-01','Street','Brgy','City','Prov','Philippines',
       '8600','a@example.com','testadmin1',%s,'09123456780','Email','admin',1,1,'active')""", (ph.hash(PASSWORD),))

cust, ccsrf = customer_session()
day = next_open_day(2)
form = {"csrf_token": ccsrf, "device_choice": "new", "device_type": "Laptop", "device_brand": "Acer Aspire",
        "serial_number": "SN12345", "issue_category": "Slow performance",
        "issue_description": "It takes ten minutes to start.", "appt_date": day.isoformat(), "appt_time": "10:00"}
r = cust.post("/appointments/new", data=form)
check("customer can book an appointment", r.status_code == 302)
row = sql("SELECT * FROM appointments")[0]
check("new appointment is Pending", row["status"] == "Pending" and row["scheduled_time"] == "10:00")
check("device was created at booking time", sql("SELECT COUNT(*) n FROM devices WHERE user_id='9999-0001'")[0]["n"] == 1)
check("serial stored encrypted", sql("SELECT serial_ciphertext FROM devices")[0]["serial_ciphertext"] not in (None, b"SN12345"))
appt_id = row["appointment_id"]

r = cust.post("/appointments/new", data=dict(form, appt_date=(date.today() - timedelta(days=1)).isoformat()))
check("past date is rejected", r.status_code == 400)
sunday = date.today() + timedelta(days=(6 - date.today().weekday()) % 7 or 7)
r = cust.post("/appointments/new", data=dict(form, appt_date=sunday.isoformat()))
check("closed day (Sunday) is rejected", r.status_code == 400)
r = cust.post("/appointments/new", data=dict(form, csrf_token="bad"))
check("bad CSRF rejected", r.status_code == 400)
check("dashboard lists the appointment", b"Acer Aspire" in cust.get("/dashboard").data)

adm, acsrf = admin_session()
check("admin sees the pending request", b"Acer Aspire" in adm.get("/admin/appointments").data)
check("customer cannot open admin appointments", cust.get("/admin/appointments").status_code in (302, 403))

new_day = next_open_day(5)
r = adm.post(f"/admin/appointments/{appt_id}/decide", data={"csrf_token": acsrf, "action": "reschedule",
             "appt_date": new_day.isoformat(), "appt_time": "14:00", "note": "Shop is fully booked"})
row = sql("SELECT * FROM appointments")[0]
check("admin can propose another date", row["status"] == "Reschedule Proposed" and row["scheduled_time"] == "14:00")
check("reschedule needs a reason", adm.post(f"/admin/appointments/{appt_id}/decide", data={"csrf_token": acsrf,
      "action": "reschedule", "appt_date": new_day.isoformat(), "appt_time": "15:00", "note": ""}).status_code == 302
      and sql("SELECT scheduled_time FROM appointments")[0]["scheduled_time"] == "14:00")
check("customer sees the proposal", b"Approve new time" in cust.get("/dashboard").data)
r = cust.post(f"/appointments/{appt_id}/respond", data={"csrf_token": ccsrf, "action": "accept"})
check("customer approves -> Accepted", sql("SELECT status FROM appointments")[0]["status"] == "Accepted")
check("customer cannot approve twice", cust.post(f"/appointments/{appt_id}/respond",
      data={"csrf_token": ccsrf, "action": "accept"}).status_code == 302)

# capacity: with capacity 1 the day is busy, a second Pending cannot be accepted without "Accept anyway"
sql("REPLACE INTO system_settings (setting_key, setting_value) VALUES ('appt_max_per_day','1')")
cfg.invalidate()
cust.post("/appointments/new", data=dict(form, appt_date=new_day.isoformat(), appt_time="09:00"))
second = sql("SELECT appointment_id FROM appointments WHERE status='Pending'")[0]["appointment_id"]
adm.post(f"/admin/appointments/{second}/decide", data={"csrf_token": acsrf, "action": "accept"})
check("busy day blocks plain accept", sql("SELECT status FROM appointments WHERE appointment_id=%s", (second,))[0]["status"] == "Pending")
adm.post(f"/admin/appointments/{second}/decide", data={"csrf_token": acsrf, "action": "accept", "force": "1"})
check("'Accept anyway' overrides", sql("SELECT status FROM appointments WHERE appointment_id=%s", (second,))[0]["status"] == "Accepted")

r = cust.post(f"/appointments/{second}/respond", data={"csrf_token": ccsrf, "action": "cancel"})
check("customer can cancel", sql("SELECT status FROM appointments WHERE appointment_id=%s", (second,))[0]["status"] == "Cancelled")

print("Admin settings")
check("settings page opens for admin", adm.get("/admin/settings").status_code == 200)
check("settings page closed to customers", cust.get("/admin/settings").status_code in (302, 403))
data = {"csrf_token": acsrf}
for key, spec in cfg.SEED.items():
    v = cfg.get(key)
    if spec["type"] == "weekdays":
        continue
    data[key] = ("1" if v else "0") if spec["type"] == "bool" else (",".join(v) if isinstance(v, list) else str(v))
data["pass_min"] = "10"
data["appt_closed_days"] = ["sat", "sun"]
r = adm.post("/admin/settings", data=data)
cfg.invalidate()
check("saving settings works", r.status_code == 302 and cfg.get("pass_min") == 10 and cfg.get("appt_closed_days") == ["sat", "sun"])
data["pass_min"] = "99"
check("invalid value is refused", adm.post("/admin/settings", data=data).status_code == 400)
adm.post("/admin/settings/reset", data={"csrf_token": acsrf})
cfg.invalidate()
check("reset restores defaults", cfg.get("pass_min") == 8 and cfg.get("appt_closed_days") == ["sun"])

sql("DELETE FROM appointments")
sql("DELETE FROM devices WHERE user_id='9999-0001'")
sql("DELETE FROM system_settings")
sql("DELETE FROM users WHERE id_number='9999-0002'")
cfg.invalidate()

print("Monitoring script")
reset()
sql("DELETE FROM security_flags")
c7 = app.test_client()
for _ in range(10):
    login(c7, password="wrong", user="nosuchuser")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import monitor  # noqa: E402
res = monitor.scan()
check("monitor flags the IP over threshold", res["IP_OVER_THRESHOLD"] == 1)
check("monitor is idempotent per day", monitor.scan()["IP_OVER_THRESHOLD"] == 0)

reset()
sql("DELETE FROM security_flags")
sql("DELETE FROM users WHERE id_number='9999-0001'")
print(f"\nALL {passed} CHECKS PASSED")
