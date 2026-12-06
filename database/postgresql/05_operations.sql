-- ADMBD 2026/2027
-- Group 17
-- Ride-Hailing Platform (TVDE)
-- PostgreSQL Representative Operations (Part 2 - Query Testing)
-- Iteration 2
--
-- Seven representative operations (4 reads, 3 writes), each followed
-- by an independent correctness check that prints PASS or FAIL.
-- Everything runs in one transaction that is ROLLED BACK at the end,
-- so the dataset is not modified (identity sequences may advance).
--
-- Execution:
--   docker cp database/postgresql/05_operations.sql tvde_postgres:/tmp/05_operations.sql
--   docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/05_operations.sql
--
-- The read queries are identical to those measured by
-- scripts/benchmark.py (which uses 10 parameter sets per query).

\pset footer off

-- ------------------------------------------
-- Sample parameters
-- ------------------------------------------

\set passenger_id 4546
\set week_start '2026-10-01 00:00:00+00'
\set week_end '2026-10-08 00:00:00+00'
\set min_lat 41.1379
\set max_lat 41.1779
\set min_lon -8.6491
\set max_lon -8.6091
\set min_ratings 20

BEGIN;

-- ==========================================
-- P1 - Passenger trip history (read)
-- Purpose: "My trips" screen of the passenger app.
-- Parameters: passenger_id.
-- Expected: up to 20 trips of that passenger, newest first.
-- ==========================================

\echo
\echo '=== P1 - Passenger trip history ==='

SELECT trip_id, status, requested_at,
       driver_id, estimated_price, final_price
FROM trip
WHERE passenger_id = :passenger_id
ORDER BY requested_at DESC
LIMIT 20;

-- Check: row count equals min(20, total trips of the passenger) and no
-- newer trip of the passenger was left out.

WITH result AS (
    SELECT trip_id, requested_at
    FROM trip
    WHERE passenger_id = :passenger_id
    ORDER BY requested_at DESC
    LIMIT 20
)
SELECT 'P1 correctness' AS check,
       CASE WHEN
           (SELECT COUNT(*) FROM result) =
           (SELECT LEAST(20, COUNT(*)) FROM trip
            WHERE passenger_id = :passenger_id)
           AND NOT EXISTS (
               SELECT 1 FROM trip t
               WHERE t.passenger_id = :passenger_id
                 AND t.requested_at > (SELECT MIN(requested_at) FROM result)
                 AND t.trip_id NOT IN (SELECT trip_id FROM result)
           )
       THEN 'PASS' ELSE 'FAIL' END AS result;

-- ==========================================
-- P2 - Weekly driver revenue ranking (non-trivial: join + aggregation)
-- Purpose: operations dashboard, top 10 drivers by paid revenue.
-- Parameters: week_start, week_end (half-open interval).
-- Expected: 10 drivers ordered by revenue (desc).
-- ==========================================

\echo
\echo '=== P2 - Weekly driver revenue ranking ==='

SELECT t.driver_id,
       COUNT(*) AS completed_trips,
       SUM(p.amount) AS revenue,
       ROUND(AVG(p.amount), 2) AS average_fare
FROM trip t
JOIN payment p ON p.trip_id = t.trip_id
WHERE t.status = 'COMPLETED'
  AND t.completed_at >= :'week_start'
  AND t.completed_at < :'week_end'
  AND p.status = 'PAID'
GROUP BY t.driver_id
ORDER BY revenue DESC, t.driver_id
LIMIT 10;

-- Check: revenue recomputed per driver with correlated subqueries
-- (a different plan shape) and no driver outside the top 10 earns more
-- than the 10th driver.

WITH result AS (
    SELECT t.driver_id, SUM(p.amount) AS revenue
    FROM trip t
    JOIN payment p ON p.trip_id = t.trip_id
    WHERE t.status = 'COMPLETED'
      AND t.completed_at >= :'week_start'
      AND t.completed_at < :'week_end'
      AND p.status = 'PAID'
    GROUP BY t.driver_id
    ORDER BY revenue DESC, t.driver_id
    LIMIT 10
),
recomputed AS (
    SELECT d.driver_id,
           (SELECT SUM(p.amount)
            FROM payment p
            WHERE p.status = 'PAID'
              AND p.trip_id IN (
                  SELECT trip_id FROM trip
                  WHERE driver_id = d.driver_id
                    AND status = 'COMPLETED'
                    AND completed_at >= :'week_start'
                    AND completed_at < :'week_end'
              )) AS revenue
    FROM driver d
)
SELECT 'P2 correctness' AS check,
       CASE WHEN
           NOT EXISTS (
               SELECT 1 FROM result r
               JOIN recomputed c USING (driver_id)
               WHERE c.revenue IS DISTINCT FROM r.revenue
           )
           AND NOT EXISTS (
               SELECT 1 FROM recomputed c
               WHERE c.driver_id NOT IN (SELECT driver_id FROM result)
                 AND c.revenue > (SELECT MIN(revenue) FROM result)
           )
       THEN 'PASS' ELSE 'FAIL' END AS result;

-- ==========================================
-- P3 - Pending requests in an area (dispatch queue)
-- Purpose: dispatcher view, oldest unassigned requests near Porto.
-- Parameters: latitude/longitude bounding box (+/- 0.02 degrees).
-- Expected: up to 20 REQUESTED trips inside the box, oldest first.
-- ==========================================

\echo
\echo '=== P3 - Pending requests in an area ==='

SELECT trip_id, passenger_id, requested_at,
       pickup_latitude, pickup_longitude,
       estimated_price
FROM trip
WHERE status = 'REQUESTED'
  AND pickup_latitude BETWEEN :min_lat AND :max_lat
  AND pickup_longitude BETWEEN :min_lon AND :max_lon
ORDER BY requested_at
LIMIT 20;

-- Check: every row satisfies the filter, the count is
-- min(20, matching trips) and no older matching request was skipped.

WITH result AS (
    SELECT trip_id, status, requested_at,
           pickup_latitude, pickup_longitude
    FROM trip
    WHERE status = 'REQUESTED'
      AND pickup_latitude BETWEEN :min_lat AND :max_lat
      AND pickup_longitude BETWEEN :min_lon AND :max_lon
    ORDER BY requested_at
    LIMIT 20
),
matching AS (
    SELECT trip_id, requested_at
    FROM trip
    WHERE status = 'REQUESTED'
      AND pickup_latitude BETWEEN :min_lat AND :max_lat
      AND pickup_longitude BETWEEN :min_lon AND :max_lon
)
SELECT 'P3 correctness' AS check,
       CASE WHEN
           (SELECT COUNT(*) FROM result) =
           (SELECT LEAST(20, COUNT(*)) FROM matching)
           AND NOT EXISTS (
               SELECT 1 FROM matching m
               WHERE m.requested_at < (SELECT MAX(requested_at) FROM result)
                 AND m.trip_id NOT IN (SELECT trip_id FROM result)
           )
       THEN 'PASS' ELSE 'FAIL' END AS result;

-- ==========================================
-- P4 - Top-rated drivers (non-trivial: 3-table join + HAVING)
-- Purpose: driver quality report.
-- Parameters: min_ratings (minimum number of passenger ratings).
-- Expected: 10 drivers with the highest average passenger score.
-- ==========================================

\echo
\echo '=== P4 - Top-rated drivers ==='

SELECT d.driver_id, d.first_name, d.last_name,
       ROUND(AVG(r.score), 2) AS average_score,
       COUNT(*) AS ratings
FROM rating r
JOIN trip t ON t.trip_id = r.trip_id
JOIN driver d ON d.driver_id = t.driver_id
WHERE r.rater_type = 'PASSENGER'
GROUP BY d.driver_id, d.first_name, d.last_name
HAVING COUNT(*) >= :min_ratings
ORDER BY average_score DESC, ratings DESC, d.driver_id
LIMIT 10;

-- Check: each average and count recomputed independently per driver.

WITH result AS (
    SELECT d.driver_id,
           ROUND(AVG(r.score), 2) AS average_score,
           COUNT(*) AS ratings
    FROM rating r
    JOIN trip t ON t.trip_id = r.trip_id
    JOIN driver d ON d.driver_id = t.driver_id
    WHERE r.rater_type = 'PASSENGER'
    GROUP BY d.driver_id
    HAVING COUNT(*) >= :min_ratings
    ORDER BY average_score DESC, ratings DESC, d.driver_id
    LIMIT 10
)
SELECT 'P4 correctness' AS check,
       CASE WHEN COUNT(*) = 10 AND bool_and(
           r.ratings >= :min_ratings
           AND r.ratings = (
               SELECT COUNT(*) FROM rating x
               WHERE x.rater_type = 'PASSENGER'
                 AND x.trip_id IN (SELECT trip_id FROM trip
                                   WHERE driver_id = r.driver_id))
           AND r.average_score = (
               SELECT ROUND(AVG(x.score), 2) FROM rating x
               WHERE x.rater_type = 'PASSENGER'
                 AND x.trip_id IN (SELECT trip_id FROM trip
                                   WHERE driver_id = r.driver_id))
       ) THEN 'PASS' ELSE 'FAIL' END AS result
FROM result r;

-- ==========================================
-- W1 - Create a trip request (write: INSERT)
-- Purpose: passenger requests a ride.
-- Parameters: passenger, pickup/destination coordinates, price.
-- Expected: one new trip in status REQUESTED, no driver assigned.
-- ==========================================

\echo
\echo '=== W1 - Create trip request ==='

INSERT INTO trip (
    passenger_id,
    pickup_latitude, pickup_longitude,
    destination_latitude, destination_longitude,
    requested_at, status, estimated_price
)
VALUES (
    :passenger_id,
    41.157900, -8.629100,
    41.149600, -8.610900,
    CURRENT_TIMESTAMP, 'REQUESTED', 8.75
)
RETURNING trip_id AS new_trip_id
\gset

SELECT 'W1 correctness' AS check,
       CASE WHEN EXISTS (
           SELECT 1 FROM trip
           WHERE trip_id = :new_trip_id
             AND passenger_id = :passenger_id
             AND status = 'REQUESTED'
             AND driver_id IS NULL
       ) THEN 'PASS' ELSE 'FAIL' END AS result;

-- ==========================================
-- W2 - Assign a driver (write: UPDATE through assign_trip())
-- Purpose: a driver accepts the request. assign_trip() performs a
-- conditional atomic update, so a second assignment must fail.
-- Parameters: trip_id, driver_id, vehicle_id (authorized pair).
-- Expected: first call TRUE, second call FALSE, status DRIVER_ASSIGNED.
-- ==========================================

\echo
\echo '=== W2 - Assign driver ==='

SELECT driver_id AS assign_driver_id, vehicle_id AS assign_vehicle_id
FROM driver_vehicle
WHERE active = TRUE
ORDER BY driver_id, vehicle_id
LIMIT 1
\gset

SELECT assign_trip(:new_trip_id, :assign_driver_id, :assign_vehicle_id)
       AS first_assignment
\gset

SELECT assign_trip(:new_trip_id, :assign_driver_id, :assign_vehicle_id)
       AS second_assignment
\gset

SELECT 'W2 correctness' AS check,
       CASE WHEN :'first_assignment' = 't'
             AND :'second_assignment' = 'f'
             AND EXISTS (
                 SELECT 1 FROM trip
                 WHERE trip_id = :new_trip_id
                   AND status = 'DRIVER_ASSIGNED'
                   AND driver_id = :assign_driver_id
                   AND accepted_at IS NOT NULL
             )
       THEN 'PASS' ELSE 'FAIL' END AS result;

-- ==========================================
-- W3 - Complete the trip and register the payment
-- (write: UPDATE + INSERT, same transaction)
-- Purpose: end of the ride; trip lifecycle follows the transitions
-- enforced by trg_validate_trip_status.
-- Parameters: trip_id, final price, payment method.
-- Expected: trip COMPLETED and exactly one PAID payment for it.
-- ==========================================

\echo
\echo '=== W3 - Complete trip and register payment ==='

UPDATE trip SET status = 'DRIVER_ARRIVING'
WHERE trip_id = :new_trip_id;

UPDATE trip SET status = 'IN_PROGRESS', started_at = clock_timestamp()
WHERE trip_id = :new_trip_id;

UPDATE trip
SET status = 'COMPLETED',
    completed_at = clock_timestamp(),
    final_price = 9.20
WHERE trip_id = :new_trip_id;

INSERT INTO payment (
    trip_id, amount, method, status,
    provider_reference, created_at, paid_at
)
SELECT trip_id, final_price, 'CARD', 'PAID',
       'PAY-TEST-' || trip_id, completed_at, clock_timestamp()
FROM trip
WHERE trip_id = :new_trip_id;

SELECT 'W3 correctness' AS check,
       CASE WHEN EXISTS (
           SELECT 1 FROM trip t
           JOIN payment p ON p.trip_id = t.trip_id
           WHERE t.trip_id = :new_trip_id
             AND t.status = 'COMPLETED'
             AND p.status = 'PAID'
             AND p.amount = t.final_price
       ) AND (SELECT COUNT(*) FROM payment
              WHERE trip_id = :new_trip_id) = 1
       THEN 'PASS' ELSE 'FAIL' END AS result;

-- Undo every write of this script.

ROLLBACK;

\echo
\echo 'All write operations were rolled back.'
