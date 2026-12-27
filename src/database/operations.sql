-- Increment 1 user management operations. Application values use ? placeholders.
-- The Python backend must hash passwords with a strong salted one-way
-- password-hashing algorithm before INSERT/UPDATE. Never pass plaintext here.

-- USER REGISTRATION
-- Roles are seeded by seed.sql. The backend must not accept a role from the
-- public registration request. The scalar subquery yields NULL if the required
-- Volunteer role is missing; users.role_id is NOT NULL, so MySQL raises an
-- error instead of reporting a successful zero-row INSERT.

INSERT INTO users (full_name, email, password_hash, role_id)
VALUES (?, ?, ?, (SELECT role_id FROM roles WHERE role_name = 'Volunteer'));

-- AUTHENTICATION LOOKUP
-- Find a user by email for backend password-hash verification.
SELECT user_id, full_name, email, password_hash, role_id, created_at, updated_at
FROM users
WHERE email = ?;

-- USER MANAGEMENT (administrator authorization is enforced by the backend)
SELECT u.user_id, u.full_name, u.email, r.role_name, u.created_at, u.updated_at
FROM users AS u
JOIN roles AS r ON r.role_id = u.role_id
ORDER BY u.user_id;

-- Retrieve one account by its key.
SELECT u.user_id, u.full_name, u.email, r.role_name, u.created_at, u.updated_at
FROM users AS u
JOIN roles AS r ON r.role_id = u.role_id
WHERE u.user_id = ?;

-- Update permitted profile fields. Role assignment is a separate admin action.
UPDATE users SET full_name = ?, email = ? WHERE user_id = ?;

-- Assign a role only after backend administrator authorization. Run these
-- statements in one transaction: verify the account exists, resolve the
-- allowlisted role, then update. Checking existence separately avoids treating
-- an unchanged role (0 changed rows) as a missing account.
SELECT user_id FROM users WHERE user_id = ? FOR UPDATE;
SELECT role_id FROM roles WHERE role_name = ?;
UPDATE users SET role_id = ? WHERE user_id = ?;

-- Delete an account when permitted. Related persisted sessions cascade-delete.
DELETE FROM users WHERE user_id = ?;

-- Persist a session using the application-selected 64-character token digest.
-- Store only the digest, never the bearer token itself. The ERD does not
-- specify a digest algorithm or encoding; agree on these at backend integration.
INSERT INTO user_sessions (user_id, token_hash, expires_at)
VALUES (?, ?, ?);

-- Validate a session at request time.
SELECT s.session_id, u.user_id, u.full_name, u.email, r.role_name
FROM user_sessions AS s
JOIN users AS u ON u.user_id = s.user_id
JOIN roles AS r ON r.role_id = u.role_id
WHERE s.token_hash = ?
  AND s.revoked_at IS NULL
  AND s.expires_at > CURRENT_TIMESTAMP;

-- Revoke a session on logout; do not physically delete it.
UPDATE user_sessions
SET revoked_at = CURRENT_TIMESTAMP
WHERE token_hash = ? AND revoked_at IS NULL;

-- Clean up expired/revoked session history under an application retention
-- policy. No retention duration is specified by the approved requirements.
DELETE FROM user_sessions
WHERE expires_at <= CURRENT_TIMESTAMP
   OR revoked_at < ?;

-- Increment 2. Bind actor IDs from authenticated sessions after backend
-- role checks (Event Organizer for FR-05/06, Volunteer for FR-10).
-- Each Pending application reserves one place.

-- FR-05: create an Open event.
INSERT INTO events (title, description, event_date, location, required_capacity, organizer_user_id)
VALUES (?, ?, ?, ?, ?, ?);

-- FR-06: lock first in the same transaction. Check owner and Open status.
SELECT event_id, title, description, event_date, location, required_capacity,
       status, organizer_user_id FROM events WHERE event_id = ? FOR UPDATE;

-- On reduction reject capacity below this current count. Roll back on failure.
SELECT COUNT(*) AS pending_count FROM event_applications
WHERE event_id = ? AND status = 'Pending' FOR UPDATE;

-- Execute only the requested action, then commit.
UPDATE events
SET title = ?, description = ?, event_date = ?, location = ?, required_capacity = ?
WHERE event_id = ? AND organizer_user_id = ? AND status = 'Open';

UPDATE events SET status = 'Cancelled'
WHERE event_id = ? AND organizer_user_id = ? AND status = 'Open';

-- FR-07/08: bind date twice, location twice, then keyword twice.
-- Use NULL for absent filters and an empty keyword for browsing.
-- Available places = required_capacity - pending_count.
SELECT * FROM (
    SELECT e.event_id, e.title, e.description, e.event_date, e.location,
           e.required_capacity, e.status, e.organizer_user_id,
           (SELECT COUNT(*) FROM event_applications AS a
            WHERE a.event_id = e.event_id AND a.status = 'Pending') AS pending_count
    FROM events AS e
    WHERE e.status = 'Open'
      AND (? IS NULL OR e.event_date = ?)
      AND (? IS NULL OR LOCATE(?, e.location) > 0)
      AND (LOCATE(?, e.title) > 0 OR LOCATE(?, e.description) > 0)
) AS candidates
WHERE pending_count < required_capacity
ORDER BY event_date, event_id;

-- FR-09: retain full and cancelled events. Cancelled events offer zero places.
SELECT e.event_id, e.title, e.description, e.event_date, e.location,
       e.required_capacity, e.status, e.organizer_user_id,
       (SELECT COUNT(*) FROM event_applications AS a
        WHERE a.event_id = e.event_id AND a.status = 'Pending') AS pending_count
FROM events AS e
WHERE e.event_id = ?;

-- FR-10: run in one transaction. Lock the event first to serialize submissions
-- with other submissions, edits and cancellation. Roll back on any failure.
SELECT status, required_capacity FROM events WHERE event_id = ? FOR UPDATE;

-- Stop if missing (404) or not Open (409). Use a locking read for a current count
-- even if a prior session lookup established a repeatable-read snapshot.
-- Bind volunteer ID, event ID. Reject a duplicate or a consumed
-- capacity >= the locked event's required_capacity before inserting.
SELECT COUNT(*) AS consumed_capacity,
       COUNT(CASE WHEN volunteer_user_id = ? THEN 1 END) AS already_applied
FROM event_applications WHERE event_id = ? AND status = 'Pending' FOR UPDATE;

-- Bind authenticated volunteer and the same locked event. Require one
-- inserted row before committing. The unique key also rejects duplicates.
INSERT INTO event_applications (volunteer_user_id, event_id) VALUES (?, ?);

-- Bind the insert cursor's lastrowid. Validate Pending and the generated
-- timestamp in the same transaction, then commit.
SELECT application_id, volunteer_user_id, event_id, status, submitted_at
FROM event_applications WHERE application_id = ?;

-- Increment 3. Actor IDs are supplied by the authenticated session. Enforce
-- role, event ownership, approved capacity, and volunteer eligibility in the
-- service layer; the foreign keys below only enforce row existence.

-- FR-11: organizer views applications for an owned event.
SELECT a.application_id, a.volunteer_user_id, u.full_name, u.email,
       a.event_id, a.status, a.submitted_at
FROM event_applications AS a
JOIN events AS e ON e.event_id = a.event_id
JOIN users AS u ON u.user_id = a.volunteer_user_id
WHERE e.event_id = ? AND e.organizer_user_id = ?
ORDER BY a.submitted_at, a.application_id;

-- FR-12: lock the event first in one transaction and verify ownership.
SELECT event_id, required_capacity, organizer_user_id
FROM events WHERE event_id = ? FOR UPDATE;
SELECT COUNT(*) AS approved_count
FROM event_applications
WHERE event_id = ? AND status = 'Approved' FOR UPDATE;
-- For approval, proceed only when approved_count < required_capacity.
UPDATE event_applications AS a
JOIN events AS e ON e.event_id = a.event_id
SET a.status = ?
WHERE a.application_id = ? AND a.status = 'Pending'
  AND e.organizer_user_id = ?;
-- Bind status as Approved only after the capacity check above; for rejection,
-- bind Rejected without a capacity check. Require one affected row.

-- FR-13: volunteer sees only their applications.
SELECT a.application_id, a.event_id, e.title, e.event_date,
       a.status, a.submitted_at
FROM event_applications AS a
JOIN events AS e ON e.event_id = a.event_id
WHERE a.volunteer_user_id = ?
ORDER BY a.submitted_at DESC, a.application_id DESC;

-- FR-14: before INSERT, verify an Approved application for this volunteer
-- and event and verify that the actor owns the event.
INSERT INTO task_assignments (event_id, volunteer_user_id, task_name, task_description)
VALUES (?, ?, ?, ?);

-- FR-15: volunteer sees only their own assignments.
SELECT task_assignment_id, event_id, task_name, task_description
FROM task_assignments
WHERE volunteer_user_id = ?
ORDER BY event_id, task_assignment_id;

-- FR-16/17: organizer ownership is checked by the service. One row per
-- volunteer/event is enforced by uq_attendance_event_volunteer.
INSERT INTO attendance (event_id, volunteer_user_id, attendance_status, hours)
VALUES (?, ?, ?, ?)
ON DUPLICATE KEY UPDATE attendance_status = VALUES(attendance_status),
                        hours = VALUES(hours);

-- FR-18: attendance details and total recorded hours; no total is persisted.
SELECT attendance_id, event_id, attendance_status, hours
FROM attendance
WHERE volunteer_user_id = ?
ORDER BY event_id, attendance_id;
SELECT COALESCE(SUM(hours), 0.00) AS total_hours
FROM attendance WHERE volunteer_user_id = ?;

-- Increment 4: Event Participation & Platform Statistics (FR-19, FR-21)
-- Bind values through MySQL Connector/Python prepared cursors using ? markers.
-- Actor role checks remain in the service layer. Event ownership is enforced
-- in the FR-19 query itself; platform-wide access requires Administrator.

-- FR-19: exactly one row for an existing event owned by the organizer,
-- including zero-valued metrics when either child table has no rows.
SELECT e.event_id,
       COALESCE(app.total_applications, 0) AS total_applications,
       COALESCE(app.pending_count, 0) AS pending_count,
       COALESCE(app.approved_count, 0) AS approved_count,
       COALESCE(app.rejected_count, 0) AS rejected_count,
       COALESCE(att.attended_count, 0) AS attended_count,
       COALESCE(att.absent_count, 0) AS absent_count,
       COALESCE(att.total_volunteer_hours, 0.00) AS total_volunteer_hours
FROM events AS e
LEFT JOIN (
    SELECT event_id,
           COUNT(*) AS total_applications,
           SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
           SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) AS approved_count,
           SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected_count
    FROM event_applications
    GROUP BY event_id
) AS app ON app.event_id = e.event_id
LEFT JOIN (
    SELECT event_id,
           SUM(CASE WHEN attendance_status = 'Present' THEN 1 ELSE 0 END) AS attended_count,
           SUM(CASE WHEN attendance_status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
           COALESCE(SUM(hours), 0.00) AS total_volunteer_hours
    FROM attendance
    GROUP BY event_id
) AS att ON att.event_id = e.event_id
WHERE e.event_id = ? AND e.organizer_user_id = ?;

-- FR-21: bind start_date and end_date once each, in that order. Pass NULL for an
-- unbounded side. User totals are platform-wide; events, applications, and
-- attendance are scoped by the related event_date when bounds are supplied.
-- The caller must verify the authenticated actor has Administrator role.
WITH date_bounds AS (SELECT ? AS start_date, ? AS end_date)
SELECT (SELECT COUNT(*) FROM users) AS total_users,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id
        WHERE r.role_name = 'Volunteer') AS total_volunteers,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id
        WHERE r.role_name = 'Event Organizer') AS total_organizers,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id
        WHERE r.role_name = 'Administrator') AS total_administrators,
       (SELECT COUNT(*) FROM events AS e
        WHERE (b.start_date IS NULL OR e.event_date >= b.start_date)
          AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS total_events,
       (SELECT COUNT(*) FROM events AS e
        WHERE e.status = 'Open'
          AND (b.start_date IS NULL OR e.event_date >= b.start_date)
          AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS open_events,
       (SELECT COUNT(*) FROM events AS e
        WHERE e.status = 'Cancelled'
          AND (b.start_date IS NULL OR e.event_date >= b.start_date)
          AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS cancelled_events,
       (SELECT COUNT(*) FROM event_applications AS a
        JOIN events AS e ON e.event_id = a.event_id
        WHERE (b.start_date IS NULL OR e.event_date >= b.start_date)
          AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS total_applications,
       (SELECT COUNT(*) FROM event_applications AS a
        JOIN events AS e ON e.event_id = a.event_id
        WHERE a.status = 'Approved'
          AND (b.start_date IS NULL OR e.event_date >= b.start_date)
          AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS approved_applications,
       (SELECT COALESCE(SUM(a.hours), 0.00) FROM attendance AS a
        JOIN events AS e ON e.event_id = a.event_id
        WHERE (b.start_date IS NULL OR e.event_date >= b.start_date)
          AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS total_volunteer_hours
FROM date_bounds AS b;
