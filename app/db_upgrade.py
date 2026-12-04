"""Automatic, safe database upgrade that runs every time the app starts.

Why this exists
---------------
Older copies of ``repairhub_db`` were created before some tables existed
(``remember_tokens``).  Code that needs a missing table fails silently: the
"Remember me" tick box did nothing and the final step of "Forgot password"
ended with "Password could not be changed".  Instead of asking you to remember
to run a .sql file, the app now checks the database on start-up and adds
whatever is missing.

Everything here is idempotent (running it twice changes nothing) and never
deletes data.  The same statements are available as plain SQL in
``database/migration_v2.sql`` if you prefer to run them by hand.
"""
import logging

from database import get_db_connection

log = logging.getLogger(__name__)

CREATE_STATEMENTS = [
    # "Remember me" tokens (only a hash of the token is stored).
    """CREATE TABLE IF NOT EXISTS remember_tokens (
        token_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        user_id CHAR(9) NOT NULL,
        token_hash CHAR(64) NOT NULL UNIQUE,
        expires_at DATETIME NOT NULL,
        last_used_at DATETIME NULL,
        ip_address VARCHAR(45) NOT NULL,
        user_agent VARCHAR(255) NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_remember_user (user_id),
        INDEX idx_remember_expiry (expires_at),
        CONSTRAINT fk_remember_user
            FOREIGN KEY (user_id) REFERENCES users(id_number)
            ON DELETE CASCADE
    ) ENGINE=InnoDB""",

    # Admin-editable settings (only values that differ from the defaults are stored).
    """CREATE TABLE IF NOT EXISTS system_settings (
        setting_key VARCHAR(60) NOT NULL PRIMARY KEY,
        setting_value VARCHAR(1000) NOT NULL,
        updated_by CHAR(9) NULL,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB""",

    # Repair appointments booked by customers and reviewed by the admin.
    """CREATE TABLE IF NOT EXISTS appointments (
        appointment_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        user_id CHAR(9) NOT NULL,
        device_id BIGINT UNSIGNED NOT NULL,
        issue_category VARCHAR(60) NOT NULL,
        issue_description TEXT NOT NULL,
        requested_date DATE NOT NULL,
        requested_time CHAR(5) NOT NULL,
        scheduled_date DATE NOT NULL,
        scheduled_time CHAR(5) NOT NULL,
        status ENUM('Pending','Accepted','Reschedule Proposed',
                    'Declined','Cancelled','Completed')
            NOT NULL DEFAULT 'Pending',
        admin_note VARCHAR(500) NULL,
        customer_note VARCHAR(500) NULL,
        reviewed_by CHAR(9) NULL,
        reviewed_at DATETIME NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            ON UPDATE CURRENT_TIMESTAMP,
        INDEX idx_appt_user (user_id),
        INDEX idx_appt_status_date (status, scheduled_date),
        CONSTRAINT fk_appt_user
            FOREIGN KEY (user_id) REFERENCES users(id_number)
            ON DELETE RESTRICT,
        CONSTRAINT fk_appt_device_owner
            FOREIGN KEY (device_id, user_id)
            REFERENCES devices(device_id, user_id)
            ON DELETE RESTRICT
    ) ENGINE=InnoDB""",
]


def _column(cursor, table, column):
    cursor.execute(
        """SELECT DATA_TYPE AS data_type, CHARACTER_MAXIMUM_LENGTH AS max_len
           FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s""",
        (table, column),
    )
    return cursor.fetchone()


def run_upgrades(app=None):
    """Bring an existing database up to date.  Never raises: a problem is logged."""
    logger = app.logger if app is not None else log
    try:
        connection = get_db_connection()
    except Exception:
        logger.warning("Database upgrade skipped: cannot connect to MySQL.", exc_info=True)
        return False

    try:
        with connection.cursor() as cursor:
            for statement in CREATE_STATEMENTS:
                cursor.execute(statement)

            # activity_logs.event_type used to be an ENUM, so every new kind of
            # event needed a schema change (a missing one made inserts fail).
            col = _column(cursor, "activity_logs", "event_type")
            if col and str(col["data_type"]).lower() == "enum":
                cursor.execute("ALTER TABLE activity_logs MODIFY event_type VARCHAR(40) NOT NULL")
                logger.info("Upgraded activity_logs.event_type from ENUM to VARCHAR(40).")

            # Usernames may now be up to 50 characters (limit is editable in Settings).
            col = _column(cursor, "users", "username")
            if col and (col["max_len"] or 0) < 50:
                cursor.execute("ALTER TABLE users MODIFY username VARCHAR(50) NOT NULL")
                logger.info("Upgraded users.username to VARCHAR(50).")
        connection.commit()
        return True
    except Exception:
        connection.rollback()
        logger.exception("Database upgrade failed. The app will run, but newer features may not work "
                         "until the problem is fixed (see database/migration_v2.sql).")
        return False
    finally:
        connection.close()
