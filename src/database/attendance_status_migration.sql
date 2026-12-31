-- v1.0.1: limit attendance.attendance_status to the values the application writes.
-- New installations get this constraint from schema.sql. Run this file once on an
-- existing database. The first query must return no rows before the ALTER can succeed.
USE event_volunteer_management;

SELECT attendance_id, attendance_status FROM attendance
WHERE CAST(attendance_status AS BINARY) NOT IN ('Present', 'Absent');

ALTER TABLE attendance
    ADD CONSTRAINT chk_attendance_status CHECK (
        CAST(attendance_status AS BINARY) IN ('Present', 'Absent')
    );
