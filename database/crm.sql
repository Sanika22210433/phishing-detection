CREATE DATABASE phishingcrm;

USE phishingcrm;

CREATE TABLE scans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255),
    url TEXT,
    result VARCHAR(255),
    scan_time VARCHAR(100)
);

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) UNIQUE,
    password VARCHAR(255)
);

CREATE TABLE history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    input TEXT,
    result VARCHAR(100),
    time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

USE phishguard_dev;

INSERT INTO scans (user_id, input_data, input_type, result, confidence)
VALUES 
(2, 'http://fake-login.com', 'url', 'phishing', 0.95),
(2, 'hello this is safe message', 'message', 'safe', 0.10),
(2, 'bank alert verify now', 'email', 'phishing', 0.88);