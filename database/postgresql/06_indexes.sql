-- ADMBD 2026/2027
-- Group 17
-- Ride-Hailing Platform (TVDE)
-- PostgreSQL Secondary Indexes (Part 2 - Query Tuning)
-- Iteration 2
--
-- Run after 01_schema.sql, 02_constraints.sql and data seeding.
-- Safe to run more than once (IF NOT EXISTS).
-- Revert with 07_drop_indexes.sql.
--
-- Note: in production these would be created with
-- CREATE INDEX CONCURRENTLY (outside a transaction) to avoid blocking
-- writes. A plain CREATE INDEX is used here because the local dataset
-- is small and the script runs as one atomic transaction.

BEGIN;

-- ==========================================
-- Index 1: Passenger trip history (P1)
-- Equality on passenger_id + ORDER BY requested_at DESC LIMIT 20.
-- The index returns rows already sorted, so no Sort node is needed.
-- Also supports the trip.passenger_id foreign key.
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_trip_passenger_requested
ON trip (passenger_id, requested_at DESC);

-- ==========================================
-- Index 2: Driver trip history / foreign key (P4, driver lookups)
-- Supports joins and lookups by trip.driver_id and the FK check
-- performed when a driver row is deleted or its key is updated.
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_trip_driver_requested
ON trip (driver_id, requested_at DESC);

-- ==========================================
-- Index 3: Completed trips by completion time (P2)
-- Partial index: only COMPLETED trips have completed_at, and the
-- reporting queries always filter on status = 'COMPLETED'.
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_trip_completed_at
ON trip (completed_at)
WHERE status = 'COMPLETED';

-- ==========================================
-- Index 4: Dispatch queue of pending requests (P3)
-- Partial index on the ~2% of trips that are still REQUESTED,
-- ordered by request time (oldest request served first).
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_trip_requested_queue
ON trip (requested_at)
WHERE status = 'REQUESTED';

-- ==========================================
-- Index 5: Driver-vehicle authorization lookup (W2)
-- Used by trigger trg_validate_driver_vehicle on every trip
-- assignment (driver_id = ? AND vehicle_id = ? AND validity period).
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_driver_vehicle_lookup
ON driver_vehicle (driver_id, vehicle_id, valid_from);

-- Refresh planner statistics after creating the indexes.

ANALYZE trip;
ANALYZE driver_vehicle;

COMMIT;

SELECT
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexname::regclass)) AS size
FROM pg_indexes
WHERE schemaname = 'public'
  AND indexname IN (
      'idx_trip_passenger_requested',
      'idx_trip_driver_requested',
      'idx_trip_completed_at',
      'idx_trip_requested_queue',
      'idx_driver_vehicle_lookup'
  )
ORDER BY tablename, indexname;
