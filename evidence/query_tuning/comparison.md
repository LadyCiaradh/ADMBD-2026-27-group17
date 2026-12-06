# Query Tuning Results

Index sizes measured right after index creation (2026-12-06T16:04:46.517684+00:00).

Baseline measured at: 2026-12-06T15:56:14.024722+00:00
Indexed measured at: 2026-12-06T16:00:10.586617+00:00

Times are client-side milliseconds per execution: median of 10 measured runs after 3 warm-up runs (warm cache). Each run executes the full parameter set.

## PostgreSQL

| Query | Baseline ms | Indexed ms | Speed-up | Server ms (base → idx) | Buffers (base → idx) | Plan (baseline) | Plan (indexed) |
|---|---:|---:|---:|---|---|---|---|
| P1 | 7.311 (IQR 0.637) | 2.514 (IQR 0.070) | 2.9× | 6.116 → 0.074 | 982 → 6 | Limit > Sort > Seq Scan on trip | Limit > Sort > Bitmap Heap Scan on trip > Bitmap Index Scan using idx_trip_passenger_requested |
| P2 | 16.064 (IQR 0.934) | 11.163 (IQR 0.457) | 1.4× | 15.335 → 10.294 | 1496 → 1698 | Limit > Sort > Aggregate > Sort > Nested Loop > Seq Scan on trip > Index Scan using payment_trip_id_key | Limit > Sort > Aggregate > Sort > Nested Loop > Index Scan using idx_trip_completed_at > Index Scan using payment_trip_id_key |
| P3 | 15.543 (IQR 1.205) | 3.890 (IQR 0.092) | 4.0× | 13.131 → 1.033 | 982 → 633 | Limit > Sort > Seq Scan on trip | Limit > Sort > Bitmap Heap Scan on trip > Bitmap Index Scan using idx_trip_requested_queue |
| P4 | 40.127 (IQR 1.748) | 50.617 (IQR 2.156) | 0.8× | 47.284 → 49.731 | 1648 → 1648 | Limit > Sort > Aggregate > Hash Join > Hash Join > Seq Scan on trip > Hash > Seq Scan on rating > Hash > Seq Scan on driver | Limit > Sort > Aggregate > Hash Join > Hash Join > Seq Scan on trip > Hash > Seq Scan on rating > Hash > Seq Scan on driver |

| Write workload | Baseline ms | Indexed ms | Overhead |
|---|---:|---:|---:|
| W1 bulk: INSERT 5000 trip requests (rolled back) | 80.9 | 96.5 | +19% |

| Part 2 index | Table | Size (KiB) |
|---|---|---:|
| idx_driver_vehicle_lookup | driver_vehicle | 56.0 |
| idx_trip_completed_at | trip | 848.0 |
| idx_trip_driver_requested | trip | 1528.0 |
| idx_trip_passenger_requested | trip | 1552.0 |
| idx_trip_requested_queue | trip | 16.0 |

## MongoDB

| Query | Baseline ms | Indexed ms | Speed-up | Docs examined (base → idx) | Keys examined (idx) | Plan (baseline) | Plan (indexed) |
|---|---:|---:|---:|---|---|---|---|
| M1 | 154.919 (IQR 12.321) | 2.823 (IQR 0.171) | 54.9× | 268167 → 6 | 6 | SORT > PROJECTION_SIMPLE > COLLSCAN | PROJECTION_SIMPLE > FETCH > IXSCAN(idx_trip_timeline) |
| M2 | 56.956 (IQR 2.281) | 2.811 (IQR 0.156) | 20.3× | 92000 → 4 | 4 | PROJECTION_SIMPLE > SORT > COLLSCAN | LIMIT > PROJECTION_SIMPLE > FETCH > IXSCAN(idx_recipient_inbox) |
| M3 | 128.113 (IQR 4.033) | 2.945 (IQR 0.191) | 43.5× | 200000 → 1 | 7 | PROJECTION_SIMPLE > COLLSCAN | PROJECTION_SIMPLE > FETCH > IXSCAN(idx_available_time_location) |
| M4 | 291.931 (IQR 10.966) | 330.875 (IQR 11.254) | 0.9× | 268167 → 268167 | 0 | GROUP > COLLSCAN | GROUP > COLLSCAN |
| M5 | 108.675 (IQR 4.217) | 2.650 (IQR 0.082) | 41.0× | 200000 → 1 | 1 | PROJECTION_SIMPLE > SORT > COLLSCAN | LIMIT > PROJECTION_SIMPLE > FETCH > IXSCAN(idx_driver_latest) |

| Write workload | Baseline ms | Indexed ms | Overhead |
|---|---:|---:|---:|
| W1 bulk: insert_many driver_locations (5000 documents, removed) | 89.0 | 156.8 | +76% |
| W1 bulk: insert_many notifications (5000 documents, removed) | 76.9 | 112.9 | +47% |

| Part 2 index | Collection | Size (KiB) |
|---|---|---:|
| idx_driver_latest | driver_locations | 2788.0 |
| idx_available_time_location | driver_locations | 4552.0 |
| idx_trip_timeline | trip_events | 3708.0 |
| idx_recipient_inbox | notifications | 1512.0 |

## Server settings

| DBMS | Setting | Tested value | Default | Workload | Median ms (IQR) | Plan / notes |
|---|---|---|---|---|---:|---|
| PostgreSQL | work_mem | work_mem=64kB | 4MB | P4 | 67.099 (IQR 2.198) | hash batches max 32 |
| PostgreSQL | work_mem | work_mem=4MB | 4MB | P4 | 38.393 (IQR 1.870) | hash batches max 1 |
| PostgreSQL | work_mem | work_mem=32MB | 4MB | P4 | 38.277 (IQR 10.445) | hash batches max 1 |
| PostgreSQL | random_page_cost | random_page_cost=4 | 4 | P2_month | 12.600 (IQR 0.799) | hash batches max 1; join: hash join |
| PostgreSQL | random_page_cost | random_page_cost=1.1 | 4 | P2_month | 10.385 (IQR 1.721) | join: nested loop |
| PostgreSQL | max_parallel_workers_per_gather | max_parallel_workers_per_gather=0 | 2 | P4 | 43.142 (IQR 5.992) | hash batches max 1 |
| PostgreSQL | max_parallel_workers_per_gather | max_parallel_workers_per_gather=2 | 2 | P4 | 40.109 (IQR 17.118) | hash batches max 1 |
| PostgreSQL | max_parallel_workers_per_gather | max_parallel_workers_per_gather=4 | 2 | P4 | 39.801 (IQR 3.596) | hash batches max 1 |
| PostgreSQL | jit | jit=on | on | P4 | 38.474 (IQR 1.209) | hash batches max 1 |
| PostgreSQL | jit | jit=on, jit_above_cost=0 | on | P4 | 50.086 (IQR 15.476) | hash batches max 1; JIT 27 functions, 19.0 ms |
| PostgreSQL | jit | jit=off | on | P4 | 40.547 (IQR 4.687) | hash batches max 1 |
| MongoDB | internalQueryFrameworkControl | trySbeRestricted | trySbeRestricted | M4 | 315.599 (IQR 9.357) | GROUP > COLLSCAN |
| MongoDB | internalQueryFrameworkControl | trySbeRestricted | trySbeRestricted | M1 | 2.633 (IQR 0.069) | PROJECTION_SIMPLE > FETCH > IXSCAN(idx_trip_timeline) |
| MongoDB | internalQueryFrameworkControl | trySbeEngine | trySbeRestricted | M4 | 272.983 (IQR 12.333) | SORT > GROUP > MATCH > PROJECTION_DEFAULT > GROUP > COLLSCAN |
| MongoDB | internalQueryFrameworkControl | trySbeEngine | trySbeRestricted | M1 | 3.048 (IQR 0.075) | PROJECTION_SIMPLE > FETCH > IXSCAN(idx_trip_timeline) |
| MongoDB | internalQueryFrameworkControl | forceClassicEngine | trySbeRestricted | M4 | 335.510 (IQR 8.045) | PROJECTION_SIMPLE > COLLSCAN |
| MongoDB | internalQueryFrameworkControl | forceClassicEngine | trySbeRestricted | M1 | 2.659 (IQR 0.104) | PROJECTION_SIMPLE > FETCH > IXSCAN(idx_trip_timeline) |
| MongoDB | internalQueryMaxBlockingSortMemoryUsageBytes | 102400 KiB | 102400 KiB | S1 notifications.find({status:'UNREAD'}).sort({created_at:-1}) | 186.971 (IQR 16.082) | usedDisk=False, spills=0; SORT > PROJECTION_SIMPLE > COLLSCAN |
| MongoDB | internalQueryMaxBlockingSortMemoryUsageBytes | 1024 KiB | 102400 KiB | S1 notifications.find({status:'UNREAD'}).sort({created_at:-1}) | 203.965 (IQR 12.751) | usedDisk=True, spills=5; SORT > PROJECTION_SIMPLE > COLLSCAN |
| MongoDB | internalQueryMaxBlockingSortMemoryUsageBytes | 256 KiB | 102400 KiB | S1 notifications.find({status:'UNREAD'}).sort({created_at:-1}) | 223.612 (IQR 10.484) | usedDisk=True, spills=27; SORT > PROJECTION_SIMPLE > COLLSCAN |
| MongoDB | journal durability | journalCommitInterval=100 ms, writeConcern j=false | journalCommitInterval=100 ms, j=false | 500 x insert_one(driver_locations) | 1581.376 (IQR 75.329) | 3162.8 µs/insert |
| MongoDB | journal durability | journalCommitInterval=500 ms, writeConcern j=false | journalCommitInterval=100 ms, j=false | 500 x insert_one(driver_locations) | 1634.871 (IQR 4.725) | 3269.7 µs/insert |
| MongoDB | journal durability | journalCommitInterval=100 ms, writeConcern j=true | journalCommitInterval=100 ms, j=false | 500 x insert_one(driver_locations) | 2679.806 (IQR 215.965) | 5359.6 µs/insert |
| MongoDB | wiredTiger cache_size | cache_size=3287M | cache_size=3287M | M4 | 298.605 (IQR 15.214) | GROUP > COLLSCAN |
| MongoDB | wiredTiger cache_size | cache_size=3287M | cache_size=3287M | M3 | 2.816 (IQR 0.074) | PROJECTION_SIMPLE > FETCH > IXSCAN(idx_available_time_location) |
| MongoDB | wiredTiger cache_size | cache_size=256M | cache_size=3287M | M4 | 330.629 (IQR 17.104) | GROUP > COLLSCAN |
| MongoDB | wiredTiger cache_size | cache_size=256M | cache_size=3287M | M3 | 3.183 (IQR 0.054) | PROJECTION_SIMPLE > FETCH > IXSCAN(idx_available_time_location) |
