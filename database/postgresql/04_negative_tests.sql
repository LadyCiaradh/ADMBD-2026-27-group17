-- ADMBD 2026/2027
-- Group 17
-- TVDE - PostgreSQL Negative Integrity Tests

BEGIN;

CREATE OR REPLACE FUNCTION pg_temp.expect_error(
    p_test TEXT,
    p_query TEXT,
    p_expected_state TEXT
)
RETURNS BOOLEAN AS $$
DECLARE
    actual_state TEXT;
    actual_message TEXT;
BEGIN
    BEGIN

        EXECUTE p_query;

    EXCEPTION
        WHEN OTHERS THEN

            GET STACKED DIAGNOSTICS
                actual_state = RETURNED_SQLSTATE,
                actual_message = MESSAGE_TEXT;

            IF actual_state = p_expected_state THEN

                RAISE NOTICE
                    '% | PASS | SQLSTATE: % | %',
                    p_test,
                    actual_state,
                    actual_message;

                RETURN TRUE;

            ELSE

                RAISE NOTICE
                    '% | FAIL | Unexpected SQLSTATE: % | %',
                    p_test,
                    actual_state,
                    actual_message;

                RETURN FALSE;

            END IF;

    END;

    RAISE NOTICE
        '% | FAIL | Invalid operation was accepted',
        p_test;

    RETURN FALSE;

END;
$$ LANGUAGE plpgsql;

SELECT pg_temp.expect_error(
    'T01 - Duplicate passenger email',
    $test$
        INSERT INTO passenger (
            first_name,
            last_name,
            email,
            phone_number
        )
        SELECT
            'Integrity',
            'Test',
            email,
            'NEG-TEST-PHONE-01'
        FROM passenger
        ORDER BY passenger_id
        LIMIT 1
    $test$,
    '23505'
);

SELECT pg_temp.expect_error(
    'T02 - Non-existent passenger',
    $test$
        INSERT INTO trip (
            passenger_id,
            pickup_latitude,
            pickup_longitude,
            destination_latitude,
            destination_longitude,
            requested_at,
            estimated_price
        )
        VALUES (
            -1,
            41.15,
            -8.62,
            41.16,
            -8.60,
            CURRENT_TIMESTAMP,
            15.00
        )
    $test$,
    '23503'
);

DELETE FROM rating
WHERE rater_type = 'PASSENGER'
AND trip_id = (
    SELECT trip_id
    FROM trip
    WHERE status = 'COMPLETED'
    ORDER BY trip_id
    LIMIT 1
);

SELECT pg_temp.expect_error(
    'T03 - Rating score above maximum',
    $test$
        INSERT INTO rating (
            trip_id,
            rater_type,
            score
        )
        SELECT
            trip_id,
            'PASSENGER',
            6
        FROM trip
        WHERE status = 'COMPLETED'
        ORDER BY trip_id
        LIMIT 1
    $test$,
    '23514'
);

SELECT pg_temp.expect_error(
    'T04 - Negative vehicle capacity',
    $test$
        INSERT INTO vehicle (
            registration_number,
            make,
            model,
            manufacture_year,
            capacity
        )
        VALUES (
            'NEG-TEST-V04',
            'Toyota',
            'Corolla',
            2024,
            -4
        )
    $test$,
    '23514'
);

SELECT pg_temp.expect_error(
    'T05 - Duplicate trip payment',
    $test$
        INSERT INTO payment (
            trip_id,
            amount,
            method,
            status
        )
        SELECT
            trip_id,
            amount,
            'CARD',
            'PENDING'
        FROM payment
        ORDER BY payment_id
        LIMIT 1
    $test$,
    '23505'
);

SELECT pg_temp.expect_error(
    'T06 - Rating a non-completed trip',
    $test$
        INSERT INTO rating (
            trip_id,
            rater_type,
            score
        )
        SELECT
            trip_id,
            'PASSENGER',
            5
        FROM trip
        WHERE status = 'REQUESTED'
        ORDER BY trip_id
        LIMIT 1
    $test$,
    'P0001'
);

SELECT pg_temp.expect_error(
    'T07 - Negative trip price',
    $test$
        INSERT INTO trip (
            passenger_id,
            pickup_latitude,
            pickup_longitude,
            destination_latitude,
            destination_longitude,
            requested_at,
            estimated_price
        )
        SELECT
            passenger_id,
            41.15,
            -8.62,
            41.16,
            -8.60,
            CURRENT_TIMESTAMP,
            -15.00
        FROM passenger
        ORDER BY passenger_id
        LIMIT 1
    $test$,
    '23514'
);

SELECT pg_temp.expect_error(
    'T08 - Invalid trip timestamps',
    $test$
        INSERT INTO trip (
            passenger_id,
            pickup_latitude,
            pickup_longitude,
            destination_latitude,
            destination_longitude,
            requested_at,
            cancelled_at,
            estimated_price,
            status
        )
        SELECT
            passenger_id,
            41.15,
            -8.62,
            41.16,
            -8.60,
            TIMESTAMPTZ '2026-10-01 14:00:00+00',
            TIMESTAMPTZ '2026-10-01 13:00:00+00',
            15.00,
            'CANCELLED'
        FROM passenger
        ORDER BY passenger_id
        LIMIT 1
    $test$,
    '23514'
);

ROLLBACK;