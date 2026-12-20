-- Run with mysql in a fresh batch connection (no --force), after schema
-- and role initialization. Requires CREATE ROUTINE, EXECUTE and ALTER ROUTINE.
-- Rollback preserves rows but auto-increment counters may advance.
USE event_volunteer_management;

DELIMITER //
CREATE PROCEDURE run_increment_2_smoke()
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
    VALUES ('Organizer probe', CONCAT(UUID(), '@example.invalid'), 'SMOKE_FIXTURE',
            (SELECT role_id FROM roles WHERE role_name = 'Event Organizer'));
    SET organizer_id = LAST_INSERT_ID();
    INSERT INTO users (full_name, email, password_hash, role_id)
    VALUES ('Volunteer probe', CONCAT(UUID(), '@example.invalid'), 'SMOKE_FIXTURE',
            (SELECT role_id FROM roles WHERE role_name = 'Volunteer'));
    SET volunteer_id = LAST_INSERT_ID();

    INSERT INTO events (title, description, event_date, location, required_capacity, organizer_user_id)
    VALUES ('Probe', 'Smoke test', CURRENT_DATE, 'Test location', 2, organizer_id);
    SET probe_event = LAST_INSERT_ID();
    INSERT INTO event_applications (volunteer_user_id, event_id)
    VALUES (volunteer_id, probe_event);
    SET probe_application = LAST_INSERT_ID();

    IF NOT EXISTS (
        SELECT 1 FROM events AS e
        JOIN event_applications AS a ON a.event_id = e.event_id
        JOIN users AS o ON o.user_id = e.organizer_user_id
        JOIN users AS v ON v.user_id = a.volunteer_user_id
        WHERE e.event_id = probe_event AND a.application_id = probe_application
          AND o.user_id = organizer_id AND v.user_id = volunteer_id
          AND e.status = 'Open' AND a.status = 'Pending' AND a.submitted_at IS NOT NULL
    ) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: relationships or defaults';
    END IF;

    -- Choose absent keys without relying on a particular auto-increment range.
    IF EXISTS (SELECT 1 FROM users WHERE user_id = 0)
       OR EXISTS (SELECT 1 FROM events WHERE event_id = 0) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cannot use zero as a missing key';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 1062 SET rejected = TRUE;
        INSERT INTO event_applications (volunteer_user_id, event_id) VALUES (volunteer_id, probe_event);
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: accepted duplicate application';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 3819 SET rejected = TRUE;
        UPDATE events SET required_capacity = 0 WHERE event_id = probe_event;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: accepted zero capacity';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 3819 SET rejected = TRUE;
        UPDATE events SET status = 'Invalid' WHERE event_id = probe_event;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: accepted invalid event status';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 3819 SET rejected = TRUE;
        UPDATE event_applications SET status = 'Invalid' WHERE application_id = probe_application;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: accepted invalid application status';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 1452 SET rejected = TRUE;
        UPDATE events SET organizer_user_id = 0 WHERE event_id = probe_event;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: accepted missing organizer';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 1452 SET rejected = TRUE;
        UPDATE event_applications SET volunteer_user_id = 0 WHERE application_id = probe_application;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: accepted missing volunteer';
    END IF;

    SET rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 1452 SET rejected = TRUE;
        UPDATE event_applications SET event_id = 0 WHERE application_id = probe_application;
    END;
    IF NOT rejected THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: accepted missing event';
    END IF;

    UPDATE events SET status = 'Cancelled'
    WHERE event_id = probe_event AND organizer_user_id = organizer_id;
    IF ROW_COUNT() <> 1 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'FAIL: cancellation';
    END IF;

    ROLLBACK;
    SELECT 'PASS: Increment 2 relationships, defaults, constraints and cancellation' AS result;
END//
DELIMITER ;

CALL run_increment_2_smoke();
DROP PROCEDURE run_increment_2_smoke;
