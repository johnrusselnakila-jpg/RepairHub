-- =====================================================
-- RepairHub migration: "Remember me for 7 days"
-- Run this on an EXISTING repairhub_db (it does NOT drop anything):
--     mysql -u root -p repairhub_db < database/migration_remember_me.sql
-- New installs do not need this file; schema.sql already includes it.
-- =====================================================

USE repairhub_db;

ALTER TABLE activity_logs
    MODIFY event_type ENUM(
        'REGISTERED','ACCOUNT_VERIFIED','LOGIN_SUCCESS','LOGIN_FAILED',
        'OTP_SENT','OTP_FAILED','LOCKOUT_TIER_1','LOCKOUT_TIER_2',
        'LOCKOUT_TIER_3','IP_BLOCKED','ALERT_EMAIL_SENT','RESET_REQUESTED',
        'PASSWORD_CHANGED','CAPTCHA_FAILED','CSRF_REJECTED',
        'ADMIN_VIEWED_DASHBOARD','ADMIN_ACCESS_DENIED',
        'REMEMBER_ME_SET','REMEMBER_ME_LOGIN','REMEMBER_ME_REVOKED',
        'SESSION_TIMEOUT'
    ) NOT NULL;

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
