-- Event & Volunteer Management System
-- MySQL 8.0.16+ (CHECK constraints are enforced from 8.0.16).
-- Cumulative schema through Increment 3.

CREATE DATABASE IF NOT EXISTS event_volunteer_management
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE event_volunteer_management;

CREATE TABLE IF NOT EXISTS roles (
    role_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    role_name VARCHAR(30) NOT NULL,
    PRIMARY KEY (role_id),
    CONSTRAINT uq_roles_role_name UNIQUE (role_name),
    CONSTRAINT chk_roles_role_name CHECK (
        role_name IN ('Administrator', 'Event Organizer', 'Volunteer')
    )
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_full_name CHECK (CHAR_LENGTH(TRIM(full_name)) > 0),
    CONSTRAINT chk_users_email_nonempty CHECK (CHAR_LENGTH(TRIM(email)) > 0),
    CONSTRAINT chk_users_password_hash_nonempty CHECK (CHAR_LENGTH(password_hash) > 0),
    KEY ix_users_role_id (role_id),
    CONSTRAINT fk_users_role
        FOREIGN KEY (role_id) REFERENCES roles (role_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_sessions (
    session_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id BIGINT UNSIGNED NOT NULL,
    token_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    revoked_at DATETIME NULL DEFAULT NULL,
    PRIMARY KEY (session_id),
    CONSTRAINT uq_user_sessions_token_hash UNIQUE (token_hash),
    CONSTRAINT chk_user_sessions_expiry CHECK (expires_at > created_at),
    CONSTRAINT chk_user_sessions_revoked CHECK (revoked_at IS NULL OR revoked_at >= created_at),
    KEY ix_user_sessions_user_expiry (user_id, expires_at),
    KEY ix_user_sessions_active_expiry (expires_at, revoked_at),
    CONSTRAINT fk_user_sessions_user
        FOREIGN KEY (user_id) REFERENCES users (user_id)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS events (
    event_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    title VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    event_date DATE NOT NULL,
    location VARCHAR(255) NOT NULL,
    required_capacity INT UNSIGNED NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Open',
    organizer_user_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (event_id),
    CONSTRAINT chk_events_capacity CHECK (required_capacity > 0),
    CONSTRAINT chk_events_status CHECK (CAST(status AS BINARY) IN ('Open', 'Cancelled')),
    KEY ix_events_organizer (organizer_user_id),
    KEY ix_events_status_date (status, event_date, event_id),
    CONSTRAINT fk_events_organizer
        FOREIGN KEY (organizer_user_id) REFERENCES users (user_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS event_applications (
    application_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    volunteer_user_id BIGINT UNSIGNED NOT NULL,
    event_id BIGINT UNSIGNED NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (application_id),
    CONSTRAINT uq_applications_volunteer_event UNIQUE (volunteer_user_id, event_id),
    CONSTRAINT chk_applications_status CHECK (
        CAST(status AS BINARY) IN ('Pending', 'Approved', 'Rejected')
    ),
    KEY ix_applications_event (event_id),
    CONSTRAINT fk_applications_volunteer
        FOREIGN KEY (volunteer_user_id) REFERENCES users (user_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_applications_event
        FOREIGN KEY (event_id) REFERENCES events (event_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS task_assignments (
    task_assignment_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    event_id BIGINT UNSIGNED NOT NULL,
    volunteer_user_id BIGINT UNSIGNED NOT NULL,
    task_name VARCHAR(150) NOT NULL,
    task_description TEXT NOT NULL,
    PRIMARY KEY (task_assignment_id),
    KEY ix_task_assignments_event (event_id),
    KEY ix_task_assignments_volunteer (volunteer_user_id),
    CONSTRAINT fk_task_assignments_event
        FOREIGN KEY (event_id) REFERENCES events (event_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_task_assignments_volunteer
        FOREIGN KEY (volunteer_user_id) REFERENCES users (user_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attendance (
    attendance_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    event_id BIGINT UNSIGNED NOT NULL,
    volunteer_user_id BIGINT UNSIGNED NOT NULL,
    attendance_status VARCHAR(20) NOT NULL,
    hours DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    PRIMARY KEY (attendance_id),
    CONSTRAINT uq_attendance_event_volunteer UNIQUE (event_id, volunteer_user_id),
    CONSTRAINT chk_attendance_hours CHECK (hours >= 0),
    CONSTRAINT chk_attendance_status CHECK (
        CAST(attendance_status AS BINARY) IN ('Present', 'Absent')
    ),
    KEY ix_attendance_volunteer (volunteer_user_id),
    CONSTRAINT fk_attendance_event
        FOREIGN KEY (event_id) REFERENCES events (event_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_attendance_volunteer
        FOREIGN KEY (volunteer_user_id) REFERENCES users (user_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;
