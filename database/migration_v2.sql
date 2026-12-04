-- =====================================================
-- RepairHub migration v2  (safe to run more than once)
--
-- You normally do NOT need to run this file: the application runs the
-- same upgrade automatically every time it starts (app/db_upgrade.py).
-- It is here in case you prefer to run it yourself:
--     mysql -u root -p repairhub_db < database/migration_v2.sql
--
-- It replaces the old migration_remember_me.sql and adds:
--   * remember_tokens   ("Remember me for 7 days")
--   * system_settings   (Admin > Settings)
--   * appointments      (repair appointments)
--   * activity_logs.event_type -> VARCHAR (new events never need a migration)
--   * users.username   -> VARCHAR(50)
-- Nothing is deleted.
-- =====================================================

USE repairhub_db;

CREATE TABLE IF NOT EXISTS remember_tokens (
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
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS system_settings (
    setting_key VARCHAR(60) NOT NULL PRIMARY KEY,
    setting_value VARCHAR(1000) NOT NULL,
    updated_by CHAR(9) NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS appointments (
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
                'Declined','Cancelled','Completed') NOT NULL DEFAULT 'Pending',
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
        FOREIGN KEY (user_id) REFERENCES users(id_number) ON DELETE RESTRICT,
    CONSTRAINT fk_appt_device_owner
        FOREIGN KEY (device_id, user_id)
        REFERENCES devices(device_id, user_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- These two are no-ops when already converted.
ALTER TABLE activity_logs MODIFY event_type VARCHAR(40) NOT NULL;
ALTER TABLE users MODIFY username VARCHAR(50) NOT NULL;
