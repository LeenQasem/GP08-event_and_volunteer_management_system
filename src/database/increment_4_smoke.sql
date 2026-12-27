-- Run in a fresh batch connection after schema.sql and seed.sql.
-- Read-only smoke checks for Increment 4 aggregate operations. The supplied
-- seed.sql creates roles only; event and participation checks use any existing
-- development/fixture rows and return no event row when none are present.
USE event_volunteer_management;

-- FR-19: one owned event with activity. Aggregate values and their
-- independently calculated expected values should match column by column.
SELECT e.event_id,
       app.total_applications, app.pending_count, app.approved_count, app.rejected_count,
       att.attended_count, att.absent_count, att.total_volunteer_hours,
       (SELECT COUNT(*) FROM event_applications AS a WHERE a.event_id = e.event_id) AS expected_total_applications,
       (SELECT COUNT(*) FROM event_applications AS a WHERE a.event_id = e.event_id AND a.status = 'Pending') AS expected_pending_count,
       (SELECT COUNT(*) FROM event_applications AS a WHERE a.event_id = e.event_id AND a.status = 'Approved') AS expected_approved_count,
       (SELECT COUNT(*) FROM event_applications AS a WHERE a.event_id = e.event_id AND a.status = 'Rejected') AS expected_rejected_count,
       (SELECT COUNT(*) FROM attendance AS a WHERE a.event_id = e.event_id AND a.attendance_status = 'Present') AS expected_attended_count,
       (SELECT COUNT(*) FROM attendance AS a WHERE a.event_id = e.event_id AND a.attendance_status = 'Absent') AS expected_absent_count,
       (SELECT COALESCE(SUM(a.hours), 0.00) FROM attendance AS a WHERE a.event_id = e.event_id) AS expected_total_volunteer_hours
FROM events AS e
JOIN users AS u ON u.user_id = e.organizer_user_id
JOIN roles AS r ON r.role_id = u.role_id AND r.role_name = 'Event Organizer'
JOIN (
    SELECT event_id, COUNT(*) AS total_applications,
           SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
           SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) AS approved_count,
           SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected_count
    FROM event_applications GROUP BY event_id
) AS app ON app.event_id = e.event_id
JOIN (
    SELECT event_id,
           SUM(CASE WHEN attendance_status = 'Present' THEN 1 ELSE 0 END) AS attended_count,
           SUM(CASE WHEN attendance_status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
           COALESCE(SUM(hours), 0.00) AS total_volunteer_hours
    FROM attendance GROUP BY event_id
) AS att ON att.event_id = e.event_id
ORDER BY e.event_id LIMIT 1;

-- FR-19: zero-activity fallback; all metrics must be zero, not NULL.
SELECT e.event_id,
       COALESCE(app.total_applications, 0) AS total_applications,
       COALESCE(app.pending_count, 0) AS pending_count,
       COALESCE(app.approved_count, 0) AS approved_count,
       COALESCE(app.rejected_count, 0) AS rejected_count,
       COALESCE(att.attended_count, 0) AS attended_count,
       COALESCE(att.absent_count, 0) AS absent_count,
       COALESCE(att.total_volunteer_hours, 0.00) AS total_volunteer_hours
FROM events AS e
JOIN users AS u ON u.user_id = e.organizer_user_id
JOIN roles AS r ON r.role_id = u.role_id AND r.role_name = 'Event Organizer'
LEFT JOIN (
    SELECT event_id, COUNT(*) AS total_applications,
           SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
           SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) AS approved_count,
           SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected_count
    FROM event_applications GROUP BY event_id
) AS app ON app.event_id = e.event_id
LEFT JOIN (
    SELECT event_id,
           SUM(CASE WHEN attendance_status = 'Present' THEN 1 ELSE 0 END) AS attended_count,
           SUM(CASE WHEN attendance_status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
           COALESCE(SUM(hours), 0.00) AS total_volunteer_hours
    FROM attendance GROUP BY event_id
) AS att ON att.event_id = e.event_id
WHERE app.event_id IS NULL AND att.event_id IS NULL
ORDER BY e.event_id LIMIT 1;

-- FR-21: unfiltered platform summary.
SELECT (SELECT COUNT(*) FROM users) AS total_users,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id WHERE r.role_name = 'Volunteer') AS total_volunteers,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id WHERE r.role_name = 'Event Organizer') AS total_organizers,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id WHERE r.role_name = 'Administrator') AS total_administrators,
       (SELECT COUNT(*) FROM events) AS total_events,
       (SELECT COUNT(*) FROM events WHERE status = 'Open') AS open_events,
       (SELECT COUNT(*) FROM events WHERE status = 'Cancelled') AS cancelled_events,
       (SELECT COUNT(*) FROM event_applications) AS total_applications,
       (SELECT COUNT(*) FROM event_applications WHERE status = 'Approved') AS approved_applications,
       (SELECT COALESCE(SUM(hours), 0.00) FROM attendance) AS total_volunteer_hours;

-- FR-21: explicit inclusive date bounds. Related participation follows the
-- event date; user totals remain platform-wide.
SET @start_date = '2026-01-01';
SET @end_date = '2026-12-31';
SELECT @start_date AS start_date, @end_date AS end_date,
       (SELECT COUNT(*) FROM users) AS total_users,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id WHERE r.role_name = 'Volunteer') AS total_volunteers,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id WHERE r.role_name = 'Event Organizer') AS total_organizers,
       (SELECT COUNT(*) FROM users AS u JOIN roles AS r ON r.role_id = u.role_id WHERE r.role_name = 'Administrator') AS total_administrators,
       (SELECT COUNT(*) FROM events AS e WHERE e.event_date >= @start_date AND e.event_date <= @end_date) AS total_events,
       (SELECT COUNT(*) FROM events AS e WHERE e.status = 'Open' AND e.event_date >= @start_date AND e.event_date <= @end_date) AS open_events,
       (SELECT COUNT(*) FROM events AS e WHERE e.status = 'Cancelled' AND e.event_date >= @start_date AND e.event_date <= @end_date) AS cancelled_events,
       (SELECT COUNT(*) FROM event_applications AS a JOIN events AS e ON e.event_id = a.event_id WHERE e.event_date >= @start_date AND e.event_date <= @end_date) AS total_applications,
       (SELECT COUNT(*) FROM event_applications AS a JOIN events AS e ON e.event_id = a.event_id WHERE a.status = 'Approved' AND e.event_date >= @start_date AND e.event_date <= @end_date) AS approved_applications,
       (SELECT COALESCE(SUM(a.hours), 0.00) FROM attendance AS a JOIN events AS e ON e.event_id = a.event_id WHERE e.event_date >= @start_date AND e.event_date <= @end_date) AS total_volunteer_hours;
