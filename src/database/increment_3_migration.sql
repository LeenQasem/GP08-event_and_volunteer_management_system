-- Upgrade an existing Increment 2 installation to the Increment 3
-- application-status domain. Run once after the Increment 3 schema is applied.
USE event_volunteer_management;

ALTER TABLE event_applications
    DROP CONSTRAINT chk_applications_status,
    ADD CONSTRAINT chk_applications_status CHECK (
        CAST(status AS BINARY) IN ('Pending', 'Approved', 'Rejected')
    );
