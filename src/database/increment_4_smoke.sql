-- Read-only Increment 4 aggregate smoke checks.
-- seed.sql creates role rows only; event-level checks need existing fixtures.
USE event_volunteer_management;

-- FR-19: owned event with application and attendance activity. Compare each
-- aggregate with a direct event-scoped count/sum from the source tables.
SELECT e.event_id,
       (SELECT COUNT(*) FROM event_applications a WHERE a.event_id = e.event_id) AS total_applications,
       (SELECT COUNT(*) FROM event_applications a WHERE a.event_id = e.event_id AND a.status = 'Pending') AS pending_count,
       (SELECT COUNT(*) FROM event_applications a WHERE a.event_id = e.event_id AND a.status = 'Approved') AS approved_count,
       (SELECT COUNT(*) FROM event_applications a WHERE a.event_id = e.event_id AND a.status = 'Rejected') AS rejected_count,
       (SELECT COUNT(*) FROM attendance a WHERE a.event_id = e.event_id AND a.attendance_status = 'Present') AS attended_count,
       (SELECT COUNT(*) FROM attendance a WHERE a.event_id = e.event_id AND a.attendance_status = 'Absent') AS absent_count,
       (SELECT COALESCE(SUM(a.hours), 0.00) FROM attendance a WHERE a.event_id = e.event_id) AS total_volunteer_hours
FROM events e JOIN users u ON u.user_id = e.organizer_user_id
JOIN roles r ON r.role_id = u.role_id AND r.role_name = 'Event Organizer'
WHERE EXISTS (SELECT 1 FROM event_applications a WHERE a.event_id = e.event_id)
  AND EXISTS (SELECT 1 FROM attendance a WHERE a.event_id = e.event_id)
ORDER BY e.event_id LIMIT 1;

-- FR-19: event with no applications and no attendance must return zeroes.
SELECT e.event_id,
       COALESCE(app.total_applications, 0) AS total_applications,
       COALESCE(app.pending_count, 0) AS pending_count,
       COALESCE(app.approved_count, 0) AS approved_count,
       COALESCE(app.rejected_count, 0) AS rejected_count,
       COALESCE(att.attended_count, 0) AS attended_count,
       COALESCE(att.absent_count, 0) AS absent_count,
       COALESCE(att.total_volunteer_hours, 0.00) AS total_volunteer_hours
FROM events e
JOIN users u ON u.user_id = e.organizer_user_id
JOIN roles r ON r.role_id = u.role_id AND r.role_name = 'Event Organizer'
LEFT JOIN (SELECT event_id, COUNT(*) AS total_applications,
                  SUM(status = 'Pending') AS pending_count,
                  SUM(status = 'Approved') AS approved_count,
                  SUM(status = 'Rejected') AS rejected_count
           FROM event_applications GROUP BY event_id) app ON app.event_id = e.event_id
LEFT JOIN (SELECT event_id, SUM(attendance_status = 'Present') AS attended_count,
                  SUM(attendance_status = 'Absent') AS absent_count,
                  COALESCE(SUM(hours), 0.00) AS total_volunteer_hours
           FROM attendance GROUP BY event_id) att ON att.event_id = e.event_id
WHERE app.event_id IS NULL AND att.event_id IS NULL
ORDER BY e.event_id LIMIT 1;

-- FR-21: unfiltered platform-wide totals from all seeded/current rows.
SELECT (SELECT COUNT(*) FROM users) AS total_users,
       (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Volunteer') AS total_volunteers,
       (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Event Organizer') AS total_organizers,
       (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Administrator') AS total_administrators,
       (SELECT COUNT(*) FROM events) AS total_events,
       (SELECT COUNT(*) FROM events WHERE status = 'Open') AS open_events,
       (SELECT COUNT(*) FROM events WHERE status = 'Cancelled') AS cancelled_events,
       (SELECT COUNT(*) FROM event_applications) AS total_applications,
       (SELECT COUNT(*) FROM event_applications WHERE status = 'Approved') AS approved_applications,
       (SELECT COALESCE(SUM(hours), 0.00) FROM attendance) AS total_volunteer_hours;

-- FR-21: explicit inclusive date-bounded summary. Participation follows its
-- event_date; user totals remain platform-wide.
SET @start_date = '2032-01-01';
SET @end_date = '2032-12-31';
SELECT @start_date AS start_date, @end_date AS end_date,
       (SELECT COUNT(*) FROM users) AS total_users,
       (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Volunteer') AS total_volunteers,
       (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Event Organizer') AS total_organizers,
       (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Administrator') AS total_administrators,
       (SELECT COUNT(*) FROM events e WHERE e.event_date BETWEEN @start_date AND @end_date) AS total_events,
       (SELECT COUNT(*) FROM events e WHERE e.status = 'Open' AND e.event_date BETWEEN @start_date AND @end_date) AS open_events,
       (SELECT COUNT(*) FROM events e WHERE e.status = 'Cancelled' AND e.event_date BETWEEN @start_date AND @end_date) AS cancelled_events,
       (SELECT COUNT(*) FROM event_applications a JOIN events e ON e.event_id = a.event_id WHERE e.event_date BETWEEN @start_date AND @end_date) AS total_applications,
       (SELECT COUNT(*) FROM event_applications a JOIN events e ON e.event_id = a.event_id WHERE a.status = 'Approved' AND e.event_date BETWEEN @start_date AND @end_date) AS approved_applications,
       (SELECT COALESCE(SUM(a.hours), 0.00) FROM attendance a JOIN events e ON e.event_id = a.event_id WHERE e.event_date BETWEEN @start_date AND @end_date) AS total_volunteer_hours;
