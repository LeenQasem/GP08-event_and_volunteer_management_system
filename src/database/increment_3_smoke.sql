-- Run in a fresh batch connection after schema.sql and seed.sql.
-- Checks Increment 3 database constraints and rolls fixture rows back.
USE event_volunteer_management;

DELIMITER //
CREATE PROCEDURE run_increment_3_smoke()
SQL SECURITY INVOKER
BEGIN
    DECLARE organizer_id, volunteer_id, probe_event, probe_application BIGINT UNSIGNED;
    DECLARE rejected BOOLEAN DEFAULT FALSE;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    INSERT INTO users (full_name, email, password_hash, role_id)
    VALUES ('Increment 3 organizer probe', CONCAT(UUID(), '@example.invalid'), 'SMOKE_FIXTURE',
            (SELECT role_id FROM roles WHERE role_name = 'Event Organizer'));
    SET organizer_id = LAST_INSERT_ID();
    INSERT INTO users (full_name, email, password_hash, role_id)
    VALUES ('Increment 3 volunteer probe', CONCAT(UUID(), '@example.invalid'), 'SMOKE_FIXTURE',
            (SELECT role_id FROM roles WHERE role_name = 'Volunteer'));
    SET volunteer_id = LAST_INSERT_ID();
    INSERT INTO events (title, description, event_date, location, required_capacity, organizer_user_id)
    VALUES ('Increment 3 probe', 'Smoke test', CURRENT_DATE, 'Test location', 1, organizer_id);
    SET probe_event = LAST_INSERT_ID();
    INSERT INTO event_applications (volunteer_user_id, event_id)
    VALUES (volunteer_id, probe_event);
    SET probe_application = LAST_INSERT_ID();

    UPDATE event_applications SET status = 'Approved' WHERE application_id = probe_application;
    IF ROW_COUNT() <> 1 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: application approval';
    END IF;
    UPDATE event_applications SET status = 'Rejected' WHERE application_id = probe_application;
    IF ROW_COUNT() <> 1 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: application rejection';
    END IF;

    INSERT INTO task_assignments (event_id, volunteer_user_id, task_name, task_description)
    VALUES (probe_event, volunteer_id, 'Welcome desk', 'Greet attendees');
    IF NOT EXISTS (
        SELECT 1 FROM task_assignments
        WHERE event_id = probe_event AND volunteer_user_id = volunteer_id
          AND task_name = 'Welcome desk'
    ) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: task assignment relationships';
    END IF;

    INSERT INTO attendance (event_id, volunteer_user_id, attendance_status, hours)
    VALUES (probe_event, volunteer_id, 'Present', 2.50);
    IF NOT EXISTS (
        SELECT 1 FROM attendance
        WHERE event_id = probe_event AND volunteer_user_id = volunteer_id AND hours = 2.50
    ) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: attendance relationships';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 1062 SET rejected = TRUE;
        INSERT INTO attendance (event_id, volunteer_user_id, attendance_status, hours)
        VALUES (probe_event, volunteer_id, 'Present', 1.00);
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: duplicate attendance accepted';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 3819 SET rejected = TRUE;
        UPDATE attendance SET hours = -0.01
        WHERE event_id = probe_event AND volunteer_user_id = volunteer_id;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: negative attendance hours accepted';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 3819 SET rejected = TRUE;
        UPDATE event_applications SET status = 'Invalid'
        WHERE application_id = probe_application;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: invalid application status accepted';
    END IF;

    ROLLBACK;
    SELECT 'PASS: Increment 3 status, task, attendance, uniqueness and hours constraints' AS result;
END//
DELIMITER ;

CALL run_increment_3_smoke();
DROP PROCEDURE run_increment_3_smoke;
