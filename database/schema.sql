-- =====================================================
-- REPAIRHUB
-- Computer Repair Request and Tracking System
-- Database: repairhub_db
--
-- IMPORTANT:
-- This script deletes the existing repairhub_db database.
-- Back up any data you need before running this script.
--
-- Recommended: MySQL 8.0.16+ or a compatible MariaDB
-- version supplied with XAMPP.
-- =====================================================

DROP DATABASE IF EXISTS repairhub_db;

CREATE DATABASE repairhub_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE repairhub_db;


-- =====================================================
-- 1. USERS
-- Customer, technician, and administrator accounts
-- =====================================================

CREATE TABLE users (
    id_number CHAR(9) PRIMARY KEY,

    first_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50) NULL,
    family_name VARCHAR(50) NOT NULL,
    name_extension VARCHAR(10) NULL,

    birthdate DATE NOT NULL,

    purok_street VARCHAR(50) NOT NULL,
    barangay VARCHAR(50) NOT NULL,
    municipality_city VARCHAR(50) NOT NULL,
    province VARCHAR(50) NOT NULL,
    country VARCHAR(50) NOT NULL,
    zip_code CHAR(4) NOT NULL,

    email VARCHAR(100) NOT NULL UNIQUE,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,

    contact_number CHAR(11) NOT NULL,
    preferred_contact_method ENUM(
        'Email',
        'Contact Number'
    ) NOT NULL,

    role ENUM(
        'customer',
        'technician',
        'admin'
    ) NOT NULL DEFAULT 'customer',

    email_verified BOOLEAN NOT NULL DEFAULT FALSE,

    privacy_consent BOOLEAN NOT NULL DEFAULT FALSE,
    privacy_consent_at DATETIME NULL,

    account_status ENUM(
        'pending',
        'active',
        'disabled'
    ) NOT NULL DEFAULT 'pending',

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT chk_id_number
        CHECK (id_number REGEXP '^[0-9]{4}-[0-9]{4}$'),

    CONSTRAINT chk_zip_code
        CHECK (zip_code REGEXP '^[0-9]{4}$'),

    CONSTRAINT chk_contact_number
        CHECK (contact_number REGEXP '^09[0-9]{9}$')
) ENGINE=InnoDB;


-- =====================================================
-- 2. DEVICES
-- A customer can have multiple devices. A device is added when the
-- customer books an appointment (it is no longer asked at registration).
-- Serial numbers are encrypted by the Flask application.
-- AES-256-GCM ciphertext includes its authentication tag.
-- =====================================================

CREATE TABLE devices (
    device_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    user_id CHAR(9) NOT NULL,

    device_type ENUM(
        'Laptop',
        'Desktop'
    ) NOT NULL,

    brand VARCHAR(50) NOT NULL,
    purchase_date DATE NULL,

    serial_ciphertext LONGBLOB NULL,
    serial_nonce VARBINARY(12) NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_device_owner (
        device_id,
        user_id
    ),

    INDEX idx_devices_user (user_id),

    CONSTRAINT fk_devices_user
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT,

    CONSTRAINT chk_serial_encryption
        CHECK (
            (serial_ciphertext IS NULL AND serial_nonce IS NULL)
            OR
            (serial_ciphertext IS NOT NULL AND serial_nonce IS NOT NULL)
        )
) ENGINE=InnoDB;


-- =====================================================
-- 3. AUTHENTICATION QUESTIONS
-- Official question bank from the project handout
-- =====================================================

CREATE TABLE auth_questions (
    question_id TINYINT UNSIGNED PRIMARY KEY,
    question_text VARCHAR(255) NOT NULL UNIQUE
) ENGINE=InnoDB;

INSERT INTO auth_questions (question_id, question_text)
VALUES
(1, 'What was the name of your first pet?'),
(2, 'Who was your best friend in elementary school?'),
(3, 'Who was your favorite teacher in high school?'),
(4, 'What is your mother''s maiden first name?'),
(5, 'What street did you live on in Grade 1?'),
(6, 'What was the first song you learned by heart?'),
(7, 'What was the name of your elementary school?'),
(8, 'What dish did you cook for the first time?');


-- =====================================================
-- 4. USER AUTHENTICATION ANSWERS
-- Store answer hashes, never plain-text answers.
-- Flask must require exactly three distinct questions.
-- =====================================================

CREATE TABLE user_auth_answers (
    answer_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    user_id CHAR(9) NOT NULL,
    question_id TINYINT UNSIGNED NOT NULL,

    answer_hash VARCHAR(255) NOT NULL,

    UNIQUE KEY uq_user_question (
        user_id,
        question_id
    ),

    INDEX idx_auth_answers_user (user_id),

    CONSTRAINT fk_answers_user
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT,

    CONSTRAINT fk_answers_question
        FOREIGN KEY (question_id)
        REFERENCES auth_questions(question_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;


-- =====================================================
-- 5. REPAIR REQUESTS
-- Each ticket belongs to a customer and one of their
-- registered devices.
-- =====================================================

CREATE TABLE repair_requests (
    ticket_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    user_id CHAR(9) NOT NULL,
    device_id BIGINT UNSIGNED NOT NULL,

    assigned_technician_id CHAR(9) NULL,

    issue_category VARCHAR(60) NOT NULL,
    issue_description TEXT NOT NULL,

    status ENUM(
        'Pending',
        'Assigned',
        'Diagnosing',
        'In Repair',
        'Waiting for Parts',
        'Completed',
        'Released',
        'Cancelled'
    ) NOT NULL DEFAULT 'Pending',

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_repair_customer (user_id),
    INDEX idx_repair_technician (assigned_technician_id),
    INDEX idx_repair_status (status),

    CONSTRAINT fk_repair_customer
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT,

    CONSTRAINT fk_repair_device_owner
        FOREIGN KEY (device_id, user_id)
        REFERENCES devices(device_id, user_id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_repair_technician
        FOREIGN KEY (assigned_technician_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT
) ENGINE=InnoDB;


-- =====================================================
-- 6. REPAIR UPDATES
-- Repair diagnosis, notes, and status history.
-- =====================================================

CREATE TABLE repair_updates (
    update_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    ticket_id BIGINT UNSIGNED NOT NULL,
    technician_id CHAR(9) NOT NULL,

    status VARCHAR(40) NOT NULL,
    diagnosis TEXT NULL,
    repair_notes TEXT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_updates_ticket (ticket_id),
    INDEX idx_updates_technician (technician_id),

    CONSTRAINT fk_updates_ticket
        FOREIGN KEY (ticket_id)
        REFERENCES repair_requests(ticket_id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_updates_technician
        FOREIGN KEY (technician_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT
) ENGINE=InnoDB;


-- =====================================================
-- 7. OTP CODES
-- Registration, login, and password-reset OTPs.
-- OTP values are hashed by Flask before storage.
-- =====================================================

CREATE TABLE otp_codes (
    otp_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    user_id CHAR(9) NOT NULL,

    otp_hash VARCHAR(255) NOT NULL,

    purpose ENUM(
        'registration',
        'login',
        'password_reset'
    ) NOT NULL,

    expires_at DATETIME NOT NULL,

    attempts TINYINT UNSIGNED NOT NULL DEFAULT 0,

    used_at DATETIME NULL,
    cancelled_at DATETIME NULL,

    resend_count TINYINT UNSIGNED NOT NULL DEFAULT 0,
    last_sent_at DATETIME NOT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_otp_user_purpose (
        user_id,
        purpose
    ),

    INDEX idx_otp_expiry (expires_at),

    CONSTRAINT fk_otp_user
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT,

    CONSTRAINT chk_otp_attempts
        CHECK (attempts <= 3)
) ENGINE=InnoDB;


-- =====================================================
-- 8. PASSWORD HISTORY
-- Flask retains only the latest three password hashes.
-- =====================================================

CREATE TABLE password_history (
    history_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    user_id CHAR(9) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_password_history_user (
        user_id,
        created_at
    ),

    CONSTRAINT fk_password_history_user
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT
) ENGINE=InnoDB;


-- =====================================================
-- 9. LOGIN ATTEMPTS
-- Tracks failures by account and IP address.
-- Also tracks failed security-question answers.
-- Unknown usernames can have a NULL user_id.
-- =====================================================

CREATE TABLE login_attempts (
    attempt_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    username_typed VARCHAR(255) NULL,
    user_id CHAR(9) NULL,

    attempt_type ENUM(
        'login',
        'security_answer'
    ) NOT NULL DEFAULT 'login',

    ip_address VARCHAR(45) NOT NULL,

    successful BOOLEAN NOT NULL DEFAULT FALSE,

    attempted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_ip_attempt_time (
        ip_address,
        attempted_at
    ),

    INDEX idx_user_attempt_time (
        user_id,
        attempted_at
    ),

    INDEX idx_attempt_type_time (
        attempt_type,
        attempted_at
    ),

    CONSTRAINT fk_attempt_user
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT
) ENGINE=InnoDB;


-- =====================================================
-- 10. ACCOUNT LOCKOUTS
-- Progressive lockout:
-- 3 failures = 15 seconds
-- 6 failures = 30 seconds
-- 9 failures = 60 seconds
--
-- Flask applies the durations and resets the counter
-- following a successful authentication.
-- =====================================================

CREATE TABLE account_lockouts (
    user_id CHAR(9) PRIMARY KEY,

    consecutive_failures INT UNSIGNED NOT NULL DEFAULT 0,

    current_tier TINYINT UNSIGNED NOT NULL DEFAULT 0,

    locked_until DATETIME NULL,

    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_lockout_user
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT,

    CONSTRAINT chk_lockout_tier
        CHECK (current_tier <= 3)
) ENGINE=InnoDB;


-- =====================================================
-- 11. IP BLOCKS
-- Blocks an IP for 10 minutes after the global
-- threshold of 10 failures in 10 minutes is reached.
-- =====================================================

CREATE TABLE ip_blocks (
    block_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    ip_address VARCHAR(45) NOT NULL,

    blocked_at DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,

    reason VARCHAR(255) NOT NULL,

    INDEX idx_ip_block_expiry (
        ip_address,
        expires_at
    )
) ENGINE=InnoDB;


-- =====================================================
-- 12. ACTIVITY LOGS
-- Append-only security event history.
-- Application must never UPDATE or DELETE these rows.
-- =====================================================

CREATE TABLE activity_logs (
    log_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    -- VARCHAR (not ENUM) so a new kind of event never needs a schema change.
    event_type VARCHAR(40) NOT NULL,

    username_typed VARCHAR(255) NULL,
    user_id CHAR(9) NULL,

    ip_address VARCHAR(45) NOT NULL,
    user_agent TEXT NULL,
    details TEXT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_event_time (
        event_type,
        created_at
    ),

    INDEX idx_log_ip_time (
        ip_address,
        created_at
    ),

    INDEX idx_log_username_time (
        username_typed,
        created_at
    ),

    INDEX idx_log_user_time (
        user_id,
        created_at
    ),

    CONSTRAINT fk_activity_user
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT
) ENGINE=InnoDB;


-- =====================================================
-- 13. SECURITY FLAGS
-- Findings generated by the separate monitoring script.
-- One finding per pattern, target, and calendar day.
-- =====================================================

CREATE TABLE security_flags (
    flag_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    pattern_type ENUM(
        'IP_OVER_THRESHOLD',
        'ACCOUNT_TARGETED',
        'OTP_GUESSING',
        'OFF_HOURS_LOGIN'
    ) NOT NULL,

    target VARCHAR(255) NOT NULL,

    details TEXT NOT NULL,

    detected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    detected_date DATE GENERATED ALWAYS AS (
        DATE(detected_at)
    ) STORED,

    UNIQUE KEY uq_daily_security_flag (
        pattern_type,
        target,
        detected_date
    ),

    INDEX idx_flags_detected_at (detected_at)
) ENGINE=InnoDB;


-- =====================================================
-- 14. REMEMBER-ME TOKENS ("Remember me for 7 days")
-- Passwords are NEVER stored for auto-login. Instead the
-- browser keeps a random 256-bit token in an HttpOnly cookie
-- and only the SHA-256 hash of that token is stored here.
-- A valid token lets the same browser skip the email OTP
-- (and sign in automatically) until expires_at.
-- =====================================================

CREATE TABLE remember_tokens (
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
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE CASCADE
) ENGINE=InnoDB;


-- =====================================================
-- 15. SYSTEM SETTINGS
-- Values the administrator edits in Admin > Settings.
-- Only values that differ from the defaults in
-- app/settings.py (SEED) are stored here.
-- =====================================================

CREATE TABLE system_settings (
    setting_key VARCHAR(60) NOT NULL PRIMARY KEY,
    setting_value VARCHAR(1000) NOT NULL,
    updated_by CHAR(9) NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;


-- =====================================================
-- 16. APPOINTMENTS
-- A customer books a repair appointment from the dashboard
-- (the device is chosen or added at that moment). The admin
-- accepts it, declines it, or proposes another date which
-- the customer then approves.
--
-- requested_* = what the customer first asked for
-- scheduled_* = the slot currently on the table
-- =====================================================

CREATE TABLE appointments (
    appointment_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,

    user_id CHAR(9) NOT NULL,
    device_id BIGINT UNSIGNED NOT NULL,

    issue_category VARCHAR(60) NOT NULL,
    issue_description TEXT NOT NULL,

    requested_date DATE NOT NULL,
    requested_time CHAR(5) NOT NULL,
    scheduled_date DATE NOT NULL,
    scheduled_time CHAR(5) NOT NULL,

    status ENUM(
        'Pending',
        'Accepted',
        'Reschedule Proposed',
        'Declined',
        'Cancelled',
        'Completed'
    ) NOT NULL DEFAULT 'Pending',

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
        FOREIGN KEY (user_id)
        REFERENCES users(id_number)
        ON DELETE RESTRICT,

    CONSTRAINT fk_appt_device_owner
        FOREIGN KEY (device_id, user_id)
        REFERENCES devices(device_id, user_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;


-- =====================================================
-- END OF REPAIRHUB DATABASE SCHEMA
-- =====================================================
