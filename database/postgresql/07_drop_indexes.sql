-- ADMBD 2026/2027
-- Group 17
-- Ride-Hailing Platform (TVDE)
-- PostgreSQL - Remove Part 2 Indexes
-- Iteration 2
--
-- Returns the database to the no-secondary-index baseline used for
-- the "before" measurements of Part 2 (Query Testing and Tuning).
-- Only the indexes created by 06_indexes.sql are removed; primary
-- keys and UNIQUE constraints from 01_schema.sql are kept.
-- Re-apply the final schema with 06_indexes.sql.

BEGIN;

DROP INDEX IF EXISTS idx_trip_passenger_requested;
DROP INDEX IF EXISTS idx_trip_driver_requested;
DROP INDEX IF EXISTS idx_trip_completed_at;
DROP INDEX IF EXISTS idx_trip_requested_queue;
DROP INDEX IF EXISTS idx_driver_vehicle_lookup;

ANALYZE trip;
ANALYZE driver_vehicle;

COMMIT;

SELECT tablename, indexname
FROM pg_indexes
WHERE schemaname = 'public'
ORDER BY tablename, indexname;
