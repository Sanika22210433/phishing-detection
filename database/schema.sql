-- ═══════════════════════════════════════════════════════════════════════════
--  PhishGuard  ·  MySQL Database Schema
--  Run this file once to initialise the database.
--  mysql -u root -p < database/schema.sql
-- ═══════════════════════════════════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS phishguard_dev
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE phishguard_dev;

-- ── users ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id            INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    email         VARCHAR(255)     NOT NULL,
    password_hash VARCHAR(255)     NOT NULL,
    role          ENUM('user','admin') NOT NULL DEFAULT 'user',
    full_name     VARCHAR(100)     DEFAULT NULL,
    is_active     TINYINT(1)       NOT NULL DEFAULT 1,
    created_at    DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login    DATETIME         DEFAULT NULL,

    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email),
    INDEX idx_users_role (role),
    INDEX idx_users_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ── scans ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS scans (
    id            INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    user_id       INT UNSIGNED     NOT NULL,
    input_data    TEXT             NOT NULL,
    input_type    ENUM('url','email','message') NOT NULL,
    result        ENUM('safe','phishing')       NOT NULL,
    confidence    DECIMAL(6,4)     NOT NULL COMMENT '0.0000 – 1.0000',
    features_json JSON             DEFAULT NULL COMMENT 'Extracted ML features for debugging',
    ip_address    VARCHAR(45)      DEFAULT NULL,
    timestamp     DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    CONSTRAINT fk_scans_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_scans_user_id   (user_id),
    INDEX idx_scans_result    (result),
    INDEX idx_scans_timestamp (timestamp),
    INDEX idx_scans_type      (input_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ── alerts ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS alerts (
    id           INT UNSIGNED    NOT NULL AUTO_INCREMENT,
    scan_id      INT UNSIGNED    NOT NULL,
    alert_status ENUM('open','reviewed','dismissed') NOT NULL DEFAULT 'open',
    severity     ENUM('low','medium','high','critical') NOT NULL,
    notes        TEXT            DEFAULT NULL,
    created_at   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                 ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_alerts_scan_id (scan_id),
    CONSTRAINT fk_alerts_scan
        FOREIGN KEY (scan_id) REFERENCES scans (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_alerts_status   (alert_status),
    INDEX idx_alerts_severity (severity),
    INDEX idx_alerts_created  (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ── Seed: default admin account ────────────────────────────────────────────
-- Password: Admin@1234  (bcrypt hash — change immediately in production!)
INSERT IGNORE INTO users (email, password_hash, role, full_name)
VALUES (
    'admin@phishguard.local',
    '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW',
    'admin',
    'System Administrator'
);
