"""RepairHub security monitoring script.

Run it separately from the web app (by hand, Windows Task Scheduler or cron):

    python scripts/monitor.py            # scan once
    python scripts/monitor.py --loop 5   # scan every 5 minutes until stopped

It reads activity_logs / login_attempts and writes findings to security_flags,
which the admin Security Dashboard displays. The table allows one finding per
pattern + target + calendar day, so running it repeatedly never duplicates rows.

Patterns (thresholds are constants below so they are easy to tune):
  IP_OVER_THRESHOLD  an IP had 10+ failed log-ins within any 10-minute window
  ACCOUNT_TARGETED   one account had 6+ failed attempts, or failures from 3+ IPs, in 24 h
  OTP_GUESSING       6+ wrong OTP entries for one account within 1 hour
  OFF_HOURS_LOGIN    a successful log-in between 00:00 and 05:00 (Philippine time)
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db_connection  # noqa: E402

IP_FAILURES = 10            # failures ...  (defaults; replaced by Admin > Settings below)
IP_WINDOW_MINUTES = 10      # ... inside this window (matches the IP-block rule)
try:                        # use the same numbers as the IP-block rule in Admin > Settings
    from app import settings as _cfg  # noqa: E402
    IP_FAILURES = _cfg.get("ip_thresh")
    IP_WINDOW_MINUTES = _cfg.get("ip_window_min")
except Exception:
    pass
ACCOUNT_FAILURES = 6
ACCOUNT_DISTINCT_IPS = 3
OTP_FAILURES = 6
OFF_HOURS_START = 0         # 00:00 inclusive
OFF_HOURS_END = 5           # 05:00 exclusive


def _flag(cursor, pattern, target, details):
    cursor.execute(
        "INSERT IGNORE INTO security_flags (pattern_type, target, details) VALUES (%s, %s, %s)",
        (pattern, str(target)[:255], details),
    )
    return cursor.rowcount


def scan():
    created = {"IP_OVER_THRESHOLD": 0, "ACCOUNT_TARGETED": 0, "OTP_GUESSING": 0, "OFF_HOURS_LOGIN": 0}
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET time_zone = '+08:00'")

            # 1. IPs over the failed-login threshold in any rolling window.
            cursor.execute(
                """SELECT ip_address, MAX(c) AS peak FROM (
                       SELECT a.ip_address,
                              (SELECT COUNT(*) FROM login_attempts b
                               WHERE b.ip_address = a.ip_address AND b.successful = 0
                                 AND b.attempted_at BETWEEN a.attempted_at - INTERVAL %s MINUTE
                                                        AND a.attempted_at) AS c
                       FROM login_attempts a
                       WHERE a.successful = 0 AND a.attempted_at >= NOW() - INTERVAL 24 HOUR
                   ) t GROUP BY ip_address HAVING MAX(c) >= %s""",
                (IP_WINDOW_MINUTES, IP_FAILURES),
            )
            for row in cursor.fetchall():
                created["IP_OVER_THRESHOLD"] += _flag(
                    cursor, "IP_OVER_THRESHOLD", row["ip_address"],
                    f"{row['peak']} failed log-ins from this IP within {IP_WINDOW_MINUTES} minutes.",
                )

            # 2. Accounts that look targeted.
            cursor.execute(
                """SELECT u.username, COUNT(*) AS failures, COUNT(DISTINCT la.ip_address) AS ips
                   FROM login_attempts la JOIN users u ON u.id_number = la.user_id
                   WHERE la.successful = 0 AND la.attempted_at >= NOW() - INTERVAL 24 HOUR
                   GROUP BY u.username
                   HAVING failures >= %s OR ips >= %s""",
                (ACCOUNT_FAILURES, ACCOUNT_DISTINCT_IPS),
            )
            for row in cursor.fetchall():
                created["ACCOUNT_TARGETED"] += _flag(
                    cursor, "ACCOUNT_TARGETED", row["username"],
                    f"{row['failures']} failed attempts from {row['ips']} IP address(es) in the last 24 hours.",
                )

            # 3. OTP guessing.
            cursor.execute(
                """SELECT u.username, COUNT(*) AS wrong
                   FROM activity_logs l JOIN users u ON u.id_number = l.user_id
                   WHERE l.event_type = 'OTP_FAILED' AND l.created_at >= NOW() - INTERVAL 1 HOUR
                   GROUP BY u.username HAVING wrong >= %s""",
                (OTP_FAILURES,),
            )
            for row in cursor.fetchall():
                created["OTP_GUESSING"] += _flag(
                    cursor, "OTP_GUESSING", row["username"],
                    f"{row['wrong']} incorrect OTP entries within one hour.",
                )

            # 4. Off-hours successful log-ins.
            cursor.execute(
                """SELECT COALESCE(username_typed, user_id) AS who, COUNT(*) AS logins,
                          MIN(created_at) AS first_seen
                   FROM activity_logs
                   WHERE event_type = 'LOGIN_SUCCESS'
                     AND created_at >= NOW() - INTERVAL 24 HOUR
                     AND HOUR(created_at) >= %s AND HOUR(created_at) < %s
                   GROUP BY who""",
                (OFF_HOURS_START, OFF_HOURS_END),
            )
            for row in cursor.fetchall():
                created["OFF_HOURS_LOGIN"] += _flag(
                    cursor, "OFF_HOURS_LOGIN", row["who"],
                    f"{row['logins']} successful log-in(s) between "
                    f"{OFF_HOURS_START:02d}:00 and {OFF_HOURS_END:02d}:00 (first at {row['first_seen']}).",
                )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return created


def main():
    parser = argparse.ArgumentParser(description="RepairHub security monitoring scan")
    parser.add_argument("--loop", type=float, metavar="MINUTES",
                        help="repeat the scan every N minutes instead of once")
    args = parser.parse_args()

    while True:
        result = scan()
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{stamp}] new flags: " + ", ".join(f"{k}={v}" for k, v in result.items()))
        if not args.loop:
            break
        time.sleep(args.loop * 60)


if __name__ == "__main__":
    main()
