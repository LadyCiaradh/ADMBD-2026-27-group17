-- ADMBD 2026/2027
-- Group 17
-- Ride-Hailing Platform (TVDE)
-- PostgreSQL Additional Integrity Constraints
-- Iteration 2

BEGIN;

-- ==========================================
-- Rule 1: Automatic updated_at
-- ==========================================

CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_passenger_updated_at
BEFORE UPDATE ON passenger
FOR EACH ROW
EXECUTE FUNCTION update_timestamp();


CREATE TRIGGER trg_driver_updated_at
BEFORE UPDATE ON driver
FOR EACH ROW
EXECUTE FUNCTION update_timestamp();

-- ==========================================
-- Rule 2: Ratings only for completed trips
-- ==========================================

CREATE OR REPLACE FUNCTION validate_rating_trip()
RETURNS TRIGGER AS $$
DECLARE
    trip_status VARCHAR(30);
BEGIN
    SELECT status INTO trip_status
    FROM trip
    WHERE trip_id = NEW.trip_id
    FOR SHARE;

    IF trip_status IS DISTINCT FROM 'COMPLETED' THEN
        RAISE EXCEPTION
            'Ratings are only allowed for completed trips';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_validate_rating_trip
BEFORE INSERT OR UPDATE ON rating
FOR EACH ROW
EXECUTE FUNCTION validate_rating_trip();

-- ==========================================
-- Rule 3: Validate driver-vehicle assignment
-- ==========================================

CREATE OR REPLACE FUNCTION validate_driver_vehicle()
RETURNS TRIGGER AS $$
DECLARE
    assignment_time TIMESTAMPTZ;
BEGIN
    IF NEW.driver_id IS NULL
       AND NEW.vehicle_id IS NULL THEN

        RETURN NEW;

    END IF;

    assignment_time := COALESCE(
        NEW.accepted_at,
        NEW.requested_at
    );

    PERFORM 1
    FROM driver_vehicle
    WHERE driver_id = NEW.driver_id
      AND vehicle_id = NEW.vehicle_id
      AND valid_from <= assignment_time
      AND (
          valid_until IS NULL
          OR valid_until >= assignment_time
      )
      AND (
          active = TRUE
          OR valid_until IS NOT NULL
      )
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Driver % is not authorized to use vehicle % at the trip assignment time',
            NEW.driver_id,
            NEW.vehicle_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_validate_driver_vehicle
BEFORE INSERT OR UPDATE OF
    driver_id,
    vehicle_id,
    accepted_at,
    requested_at
ON trip
FOR EACH ROW
EXECUTE FUNCTION validate_driver_vehicle();

-- ==========================================
-- Rule 4: Validate trip status transitions
-- ==========================================

CREATE OR REPLACE FUNCTION validate_trip_status()
RETURNS TRIGGER AS $$
BEGIN

    IF OLD.status = NEW.status THEN
        RETURN NEW;
    END IF;

    IF OLD.status = 'REQUESTED'
       AND NEW.status IN (
           'DRIVER_ASSIGNED',
           'CANCELLED'
       ) THEN

        RETURN NEW;

    ELSIF OLD.status = 'DRIVER_ASSIGNED'
       AND NEW.status IN (
           'DRIVER_ARRIVING',
           'CANCELLED'
       ) THEN

        RETURN NEW;

    ELSIF OLD.status = 'DRIVER_ARRIVING'
       AND NEW.status IN (
           'IN_PROGRESS',
           'CANCELLED'
       ) THEN

        RETURN NEW;

    ELSIF OLD.status = 'IN_PROGRESS'
       AND NEW.status = 'COMPLETED' THEN

        RETURN NEW;

    ELSE

        RAISE EXCEPTION
            'Invalid trip status transition: % -> %',
            OLD.status,
            NEW.status;

    END IF;

END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_validate_trip_status
BEFORE UPDATE OF status ON trip
FOR EACH ROW
EXECUTE FUNCTION validate_trip_status();

-- ==========================================
-- Rule 5: Validate trip timestamps
-- ==========================================

ALTER TABLE trip
ADD CONSTRAINT chk_trip_status_timestamps
CHECK (

    (
        status = 'REQUESTED'
        AND driver_id IS NULL
        AND vehicle_id IS NULL
        AND accepted_at IS NULL
        AND started_at IS NULL
        AND completed_at IS NULL
        AND cancelled_at IS NULL
    )

    OR

    (
        status IN (
            'DRIVER_ASSIGNED',
            'DRIVER_ARRIVING'
        )
        AND accepted_at IS NOT NULL
        AND started_at IS NULL
        AND completed_at IS NULL
        AND cancelled_at IS NULL
    )

    OR

    (
        status = 'IN_PROGRESS'
        AND accepted_at IS NOT NULL
        AND started_at IS NOT NULL
        AND completed_at IS NULL
        AND cancelled_at IS NULL
    )

    OR

    (
        status = 'COMPLETED'
        AND accepted_at IS NOT NULL
        AND started_at IS NOT NULL
        AND completed_at IS NOT NULL
        AND cancelled_at IS NULL
    )

    OR

    (
        status = 'CANCELLED'
        AND cancelled_at IS NOT NULL
        AND started_at IS NULL
        AND completed_at IS NULL
        AND (
            accepted_at IS NULL
            OR cancelled_at >= accepted_at
        )
    )
);

ALTER TABLE trip
ADD CONSTRAINT chk_trip_assignment_timestamp
CHECK (
    (accepted_at IS NULL AND driver_id IS NULL)
    OR
    (accepted_at IS NOT NULL AND driver_id IS NOT NULL)
);

-- ==========================================
-- Rule 6: Protect trip participants
-- ==========================================

CREATE OR REPLACE FUNCTION protect_trip_participants()
RETURNS TRIGGER AS $$
BEGIN

    IF OLD.driver_id IS NOT NULL
       AND (
           NEW.driver_id IS DISTINCT FROM OLD.driver_id
           OR
           NEW.vehicle_id IS DISTINCT FROM OLD.vehicle_id
       ) THEN

        RAISE EXCEPTION
            'An assigned trip cannot be reassigned';

    END IF;

    IF OLD.status = 'COMPLETED'
       AND (
           NEW.passenger_id IS DISTINCT FROM OLD.passenger_id
           OR
           NEW.driver_id IS DISTINCT FROM OLD.driver_id
           OR
           NEW.vehicle_id IS DISTINCT FROM OLD.vehicle_id
       ) THEN

        RAISE EXCEPTION
            'Cannot modify participants of a completed trip';

    END IF;

    IF NEW.status <> 'COMPLETED'
       AND EXISTS (
           SELECT 1
           FROM rating
           WHERE trip_id = OLD.trip_id
       ) THEN

        RAISE EXCEPTION
            'Cannot invalidate existing trip ratings';

    END IF;

    RETURN NEW;

END;
$$ LANGUAGE plpgsql;


CREATE TRIGGER trg_protect_trip_participants
BEFORE UPDATE ON trip
FOR EACH ROW
EXECUTE FUNCTION protect_trip_participants();

-- ==========================================
-- Rule 7: Concurrent trip assignment
-- ==========================================

CREATE OR REPLACE FUNCTION assign_trip(
    p_trip_id BIGINT,
    p_driver_id BIGINT,
    p_vehicle_id BIGINT
)
RETURNS BOOLEAN AS $$
BEGIN

    UPDATE trip
    SET
        driver_id = p_driver_id,
        vehicle_id = p_vehicle_id,
        accepted_at = CURRENT_TIMESTAMP,
        status = 'DRIVER_ASSIGNED'
    WHERE trip_id = p_trip_id
      AND status = 'REQUESTED'
      AND driver_id IS NULL
      AND vehicle_id IS NULL;

    RETURN FOUND;

END;
$$ LANGUAGE plpgsql;

COMMIT;