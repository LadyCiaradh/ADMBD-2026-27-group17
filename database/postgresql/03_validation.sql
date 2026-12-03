-- ADMBD 2026/2027
-- Group 17
-- Ride-Hailing Platform (TVDE)
-- PostgreSQL Data Validation
-- Iteration 2

-- ==========================================
-- 1. Table record counts
-- ==========================================

SELECT 'passenger' AS table_name, COUNT(*) FROM passenger
UNION ALL
SELECT 'driver', COUNT(*) FROM driver
UNION ALL
SELECT 'vehicle', COUNT(*) FROM vehicle
UNION ALL
SELECT 'driver_vehicle', COUNT(*) FROM driver_vehicle
UNION ALL
SELECT 'trip', COUNT(*) FROM trip
UNION ALL
SELECT 'payment', COUNT(*) FROM payment
UNION ALL
SELECT 'rating', COUNT(*) FROM rating;

-- ==========================================
-- 2. Trip status distribution
-- ==========================================

SELECT
    status,
    COUNT(*) AS total,
    ROUND(
        COUNT(*) * 100.0 /
        (SELECT COUNT(*) FROM trip),
        2
    ) AS percentage
FROM trip
GROUP BY status
ORDER BY status;

-- ==========================================
-- 3. Minimum dataset requirement
-- ==========================================

SELECT
    COUNT(*) AS total_trips,
    CASE
        WHEN COUNT(*) >= 10000 THEN 'PASS'
        ELSE 'FAIL'
    END AS validation_result
FROM trip;

-- ==========================================
-- 4. Rating integrity
-- ==========================================

SELECT
    COUNT(*) AS invalid_ratings
FROM rating r
JOIN trip t
    ON r.trip_id = t.trip_id
WHERE t.status <> 'COMPLETED'
   OR r.created_at < t.completed_at
   OR r.score NOT BETWEEN 1 AND 5;

-- ==========================================
-- 5. Payment integrity
-- ==========================================

SELECT
    COUNT(*) AS invalid_payments
FROM payment p
JOIN trip t
    ON p.trip_id = t.trip_id
WHERE t.status <> 'COMPLETED'
   OR p.amount IS DISTINCT FROM t.final_price
   OR p.created_at < t.completed_at;

-- ==========================================
-- 6. Driver-vehicle authorization
-- ==========================================

SELECT
    COUNT(*) AS invalid_assignments
FROM trip t
WHERE t.driver_id IS NOT NULL
AND NOT EXISTS (
    SELECT 1
    FROM driver_vehicle dv
    WHERE dv.driver_id = t.driver_id
      AND dv.vehicle_id = t.vehicle_id
      AND dv.valid_from <= t.accepted_at
      AND (
          dv.valid_until IS NULL
          OR dv.valid_until >= t.accepted_at
      )
      AND (
          dv.active = TRUE
          OR dv.valid_until IS NOT NULL
      )
);

-- ==========================================
-- 7. Multiple active trips per driver
-- ==========================================

SELECT
    driver_id,
    COUNT(*) AS active_trips
FROM trip
WHERE status IN (
    'DRIVER_ASSIGNED',
    'DRIVER_ARRIVING',
    'IN_PROGRESS'
)
GROUP BY driver_id
HAVING COUNT(*) > 1;

-- ==========================================
-- 8. Overlapping driver assignments
-- ==========================================

WITH trip_intervals AS (
    SELECT
        trip_id,
        driver_id,
        accepted_at AS interval_start,
        COALESCE(
            completed_at,
            cancelled_at,
            TIMESTAMPTZ '2026-11-01 00:00:00+00'
        ) AS interval_end
    FROM trip
    WHERE driver_id IS NOT NULL
      AND accepted_at IS NOT NULL
),
ordered_trips AS (
    SELECT
        *,
        MAX(interval_end) OVER (
            PARTITION BY driver_id
            ORDER BY interval_start, trip_id
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND 1 PRECEDING
        ) AS previous_max_end
    FROM trip_intervals
)
SELECT
    COUNT(*) AS overlapping_trips
FROM ordered_trips
WHERE interval_start < previous_max_end;