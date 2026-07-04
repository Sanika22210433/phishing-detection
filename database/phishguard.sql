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

-- ==========================================
-- CRM CLIENTS
-- ==========================================

CREATE TABLE IF NOT EXISTS clients (
    id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
    company_name  VARCHAR(150) NOT NULL,
    email         VARCHAR(150),
    phone         VARCHAR(30),
    plan_type     VARCHAR(30) DEFAULT 'basic',
    industry      VARCHAR(80),
    total_users   INT DEFAULT 1,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ==========================================
-- CRM INCIDENTS
-- ==========================================

CREATE TABLE IF NOT EXISTS incidents (
    id            INT UNSIGNED NOT NULL AUTO_INCREMENT,

    client_id     INT UNSIGNED,
    scan_id       INT UNSIGNED UNIQUE,

    title         VARCHAR(255),
    severity      VARCHAR(20) DEFAULT 'medium',
    status        VARCHAR(20) DEFAULT 'open',
    assigned_to   VARCHAR(120),
    source_type   VARCHAR(20),
    resolution    TEXT,

    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                  ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    CONSTRAINT fk_incident_client
        FOREIGN KEY (client_id) REFERENCES clients(id)
        ON DELETE SET NULL,

    CONSTRAINT fk_incident_scan
        FOREIGN KEY (scan_id) REFERENCES scans(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ==========================================
-- CRM NOTES
-- ==========================================

CREATE TABLE IF NOT EXISTS crm_notes (
    id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
    incident_id   INT UNSIGNED NOT NULL,
    author        VARCHAR(120),
    note          TEXT NOT NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    CONSTRAINT fk_note_incident
        FOREIGN KEY (incident_id) REFERENCES incidents(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
UPDATE users
SET role = 'admin'
WHERE email = 'admin@gmail.com';

USE phishguard_dev;

INSERT INTO scans (user_id, input_data, input_type, result, confidence)
VALUES 
(2, 'http://fake-login.com', 'url', 'phishing', 0.95),
(2, 'hello this is safe message', 'message', 'safe', 0.10),
(2, 'bank alert verify now', 'email', 'phishing', 0.88);

USE phishguard_dev;

SELECT * FROM users;
SELECT * FROM scans;

ALTER TABLE scans 
MODIFY result VARCHAR(20);
DESCRIBE scans;

USE phishguard_dev;
SHOW TABLES;

UPDATE scans SET result = LOWER(result) WHERE id > 0;
UPDATE scans SET input_type = LOWER(input_type) WHERE id > 0;

SELECT result, input_type FROM scans;