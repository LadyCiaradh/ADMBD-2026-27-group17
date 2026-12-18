# Query Testing and Server Tuning

**ADMBD 2026/2027 – Group 17**

**Ride-Hailing Platform (TVDE) – Iteration 2**

## 1. Scope and Artefacts

This section documents the representative operations implemented for each DBMS, the performance analysis of selected queries before and after indexing, and the evaluation of server configuration settings.

| Artefact | Purpose |
|---|---|
| `database/postgresql/05_operations.sql` | 7 PostgreSQL operations with correctness checks (writes rolled back) |
| `database/mongodb/04_operations.js` | 8 MongoDB operations with correctness checks (writes reverted) |
| `database/postgresql/06_indexes.sql` | 5 PostgreSQL secondary indexes (final schema) |
| `database/postgresql/07_drop_indexes.sql` | Removes them to reproduce the baseline |
| `database/mongodb/05_indexes.js` | 4 MongoDB secondary indexes (final schema) |
| `database/mongodb/06_drop_indexes.js` | Removes them to reproduce the baseline |
| `scripts/benchmark.py` | Measurement tool (phases `baseline`, `sizes`, `indexed`, `settings`, `--report`) |
| `evidence/query_tuning/` | Results (JSON), query plans, environment and `comparison.md` |

Execution instructions are in `instructions.md`, steps 9 and 13.

## 2. Test Environment and Measurement Procedure

### 2.1 Environment

| Component | Value |
|---|---|
| Host CPU | AMD Ryzen 7 5700U (8 cores / 16 threads, laptop, variable boost clock) |
| Host memory | 15.3 GiB |
| Storage | SK hynix BC711 512 GB NVMe SSD |
| Host OS | Windows 11 (10.0.26200) |
| Container runtime | Docker Desktop 29.10.1, WSL 2 kernel 6.6.87.2; 16 vCPUs and 7.4 GiB available to containers |
| PostgreSQL | 17.12 (`postgres:17` image), default configuration |
| MongoDB | 8.0.38 (`mongo:8.0` image), standalone, WiredTiger |
| Client | Python 3.14.3, psycopg 3.3.9, PyMongo 4.20.2, on the host, connecting to `127.0.0.1` |

### 2.2 Dataset

The `recommended` seeding profile was used (seed 42).

| PostgreSQL table | Rows | | MongoDB collection | Documents |
|---|---:|---|---|---:|
| passenger | 10,000 | | driver_locations | 200,000 |
| driver | 1,000 | | trip_events | 268,167 |
| vehicle | 1,000 | | notifications | 92,000 |
| driver_vehicle | 1,000 | | | |
| trip | 50,000 | | | |
| payment | 42,000 | | | |
| rating | 63,123 | | | |

PostgreSQL database size: 40.3 MiB with all indexes (trip table 7.7 MiB). MongoDB: 96.8 MiB logical data, 22.1 MiB compressed storage.

The whole dataset fits in memory in both DBMSs (PostgreSQL `shared_buffers` = 128 MB, MongoDB WiredTiger cache = 3,287 MiB). This shapes several results in section 6.

### 2.3 Procedure

- **Workload.** Each query is executed with a fixed list of 10 parameter sets, drawn from the data with seed 42 (`random.Random(42 + salt)`). The same list is used before and after every change, so every comparison runs the same workload.
- **Runs.** 3 warm-up runs, then 10 measured runs of the full parameter list. The reported value is the time per execution. We report the median, interquartile range (IQR), min/max and standard deviation (all in `results.json`).
- **Cache state.** All tests use a **warm cache**, since the warm-up runs load the data into memory. A true cold-cache test is not reliable on Docker Desktop: the operating system cache inside the WSL 2 virtual machine is shared and cannot be flushed per container without privileged access. This is a stated limitation.
- **Client-side time** (Python `time.perf_counter`) includes the network round trip and result transfer. It is the main metric because it is available for both DBMSs.
- **Server-side time (PostgreSQL).** `EXPLAIN (ANALYZE, BUFFERS, SETTINGS)` gives execution and planning time plus buffers accessed. `EXPLAIN ANALYZE` adds timing overhead to every plan node, so for aggregation-heavy plans (P4) it can exceed the client time. psycopg automatic prepared statements were disabled (`prepare_threshold = None`), so each execution is planned with its actual parameters, like `EXPLAIN`.
- **Server-side diagnostics (MongoDB).** `explain("executionStats")` gives the winning plan, keys examined and documents examined. `executionTimeMillis` has whole-millisecond resolution, so it is only used for the slow queries.
- **Writes and repeatability.** Write workloads run inside a transaction that is rolled back (PostgreSQL) or are deleted afterwards (MongoDB). PostgreSQL runs `VACUUM trip` (not timed) after each batch, so every run starts from the same physical state. Record counts were checked to be unchanged after every phase.
- **Logging settings during measurements.** Default logging was in place: PostgreSQL `log_min_duration_statement = -1`, `log_statement = none`, `logging_collector = off`; MongoDB profiler level 0 (`slowms` 100). The auditing and logging configuration of Part 4 was not active.
- **Server settings** were changed one at a time, with indexes present. Changes were made per session (PostgreSQL `SET`) or at runtime (MongoDB `setParameter`), and the original values were restored automatically.

### 2.4 Measurement noise

The host is a laptop CPU with dynamic frequency scaling, running inside a virtual machine. The same unchanged query (P4: same plan, no index involved) measured a median of 40.1 ms in the baseline phase, 50.6 ms in the indexed phase and 38.4 ms in the settings phase. **Differences of up to about 25% between separate phases are therefore within environmental noise.** Only larger effects, or effects measured in the same session one after another (the settings experiments), and confirmed by plan or I/O changes, are treated as real.

## 3. Representative Operations

All operations are implemented in `05_operations.sql` / `04_operations.js`. Each script prints a `PASS`/`FAIL` line per operation. The last validation run gave **7/7 PASS (PostgreSQL)** and **8/8 PASS (MongoDB)**, with record counts unchanged afterwards.

### 3.1 PostgreSQL

| # | Operation | Type | Application purpose | Parameters | Expected result | Correctness check |
|---|---|---|---|---|---|---|
| P1 | Passenger trip history | Read (range + sort + limit) | "My trips" screen | `passenger_id` | ≤ 20 trips, newest first | Count = min(20, trips of passenger); no newer trip omitted |
| P2 | Weekly driver revenue ranking | **Non-trivial read** (join trip–payment, aggregation, date range) | Operations dashboard | `[week_start, week_end)` | Top 10 drivers by paid revenue | Revenue recomputed per driver with correlated subqueries; no driver outside the top 10 earns more |
| P3 | Pending requests in an area | Read (range + sort) | Dispatcher queue | latitude/longitude box (±0.02°) | ≤ 20 REQUESTED trips, oldest first | All rows match the filter; count = min(20, matches); no older match skipped |
| P4 | Top-rated drivers | **Non-trivial read** (3-table join, GROUP BY, HAVING) | Driver quality report | `min_ratings` (20) | 10 drivers with highest average passenger score | Average and count recomputed independently per driver |
| W1 | Create trip request | Write (INSERT) | Passenger requests a ride | passenger, coordinates, price | New trip in REQUESTED, no driver | Row exists with expected status |
| W2 | Assign driver (`assign_trip()`) | Write (conditional UPDATE) | Driver accepts the request | trip, driver, authorized vehicle | First call TRUE, second call FALSE | Status DRIVER_ASSIGNED; repeated assignment rejected |
| W3 | Complete trip and register payment | Write (UPDATE + INSERT, one transaction) | End of the ride | trip, final price, method | Trip COMPLETED, one PAID payment | Payment amount equals final price; exactly one payment |

W2 and W3 exercise the business rules of `02_constraints.sql`: the driver–vehicle authorization trigger, the status transition trigger (REQUESTED → DRIVER_ASSIGNED → DRIVER_ARRIVING → IN_PROGRESS → COMPLETED), and the timestamp CHECK constraints.

### 3.2 MongoDB

| # | Operation | Type | Application purpose | Parameters | Expected result | Correctness check |
|---|---|---|---|---|---|---|
| M1 | Trip event timeline | Read (equality + sort) | Trip detail / support view | `trip_id` | All events, chronological | Count = `countDocuments`; timestamps ascending |
| M2 | Unread notification inbox | Read (equality + sort + limit) | App notification list | `recipient_type`, `recipient_id` | ≤ 20 UNREAD, newest first | Count = min(20, unread); descending order; nothing newer omitted |
| M3 | Available drivers nearby | **Non-trivial read** (geospatial `$geoWithin` + time range) | Driver matching | point, reference time | AVAILABLE positions within 1 km in the last 30 min | Recomputed without the geo operator: time-window query plus distance filter in JavaScript |
| M4 | Average pickup time by hour | **Non-trivial read** (aggregation: `$match`, `$group`, `$arrayToObject`, `$dateDiff`) | Operations analytics | month interval | One row per hour: trips, average minutes | Total trips equals the intersection of `distinct()` trip_ids per event type |
| M5 | Last known driver location | Read (equality + sort + limit 1) | Show assigned driver on map | `driver_id` | Most recent location | Timestamp equals `$max` from an aggregation |
| W1 | Record driver location | Write (insertOne) | Periodic GPS update | location document | Accepted by validator | Document readable by `_id` |
| W2 | Mark inbox as read | Write (updateMany) | User opens notifications | recipient | All UNREAD → READ with `read_at` | No UNREAD left; modified count = previous unread count |
| W3 | Append trip event | Write (insertOne) | Trip state change | event document | Event in the timeline | Timeline count increases by one |

## 4. Index Design

### 4.1 PostgreSQL (`06_indexes.sql`)

The original schema only had primary keys and UNIQUE constraints. PostgreSQL does not index foreign-key columns automatically.

| Index | Definition | Supports | Justification |
|---|---|---|---|
| `idx_trip_passenger_requested` | `trip (passenger_id, requested_at DESC)` | P1, FK `trip.passenger_id` | Equality + sort column in index order |
| `idx_trip_driver_requested` | `trip (driver_id, requested_at DESC)` | Driver history, FK `trip.driver_id` | Avoids full scans on driver lookups and FK checks |
| `idx_trip_completed_at` | `trip (completed_at) WHERE status = 'COMPLETED'` | P2 | **Partial index**: reporting queries always filter `COMPLETED` |
| `idx_trip_requested_queue` | `trip (requested_at) WHERE status = 'REQUESTED'` | P3 | **Partial index** on the ~2% of trips still waiting (1,000 rows) |
| `idx_driver_vehicle_lookup` | `driver_vehicle (driver_id, vehicle_id, valid_from)` | W2 | Used by trigger `trg_validate_driver_vehicle` on every assignment |

After creation, `ANALYZE` refreshes the planner statistics. In production these indexes would be built with `CREATE INDEX CONCURRENTLY` so that writes are not blocked.

### 4.2 MongoDB (`05_indexes.js`)

| Index | Key | Supports | Justification |
|---|---|---|---|
| `idx_trip_timeline` | `{trip_id: 1, timestamp: 1}` | M1, W3, cross-DB checks | Equality + sort |
| `idx_recipient_inbox` | `{recipient_type: 1, recipient_id: 1, status: 1, created_at: -1}` | M2, W2 | ESR rule: Equality fields, then Sort field |
| `idx_driver_latest` | `{driver_id: 1, timestamp: -1}` | M5, cross-DB checks | Equality + sort + limit 1 |
| `idx_available_time_location` | `{availability: 1, timestamp: 1, location: "2dsphere"}` | M3 | Equality → Range → Geo; also enables `$near` |

The M3 index was chosen by comparing three designs (`evidence/query_tuning/m3_index_design_comparison.txt`):

| Candidate | Keys examined | Docs examined | ms / execution |
|---|---:|---:|---:|
| A `{location: "2dsphere", availability, timestamp}` (geo first) | 8,864 | 1 | 21.6 |
| **B `{availability, timestamp, location: "2dsphere"}`** | **7** | **1** | **3.2** |
| C `{timestamp: 1}` only | 12.5 | 12.5 | 3.2 |

A 1 km radius around a city centre still contains thousands of historical observations, so a geo-first index is not selective. B narrows by availability and time first. C has similar latency at this data volume, but it fetches every document in the time window and filters afterwards, so its cost grows with fleet density. B examines only the matching documents.

## 5. Results Before and After Indexing

Full results: `evidence/query_tuning/comparison.md`. Plans: `evidence/query_tuning/baseline/plans/` and `evidence/query_tuning/indexed/plans/`.

### 5.1 PostgreSQL

| Query | Baseline ms (IQR) | Indexed ms (IQR) | Speed-up (client) | Server execution ms | Buffers | Plan change |
|---|---:|---:|---:|---|---|---|
| **P1** | 7.31 (0.64) | 2.51 (0.07) | 2.9× | 6.116 → **0.074** (83×) | 982 → 6 | Seq Scan → Bitmap Index Scan `idx_trip_passenger_requested` |
| **P2** | 16.06 (0.93) | 11.16 (0.46) | 1.4× | 15.34 → 10.29 | 1,496 → 1,698 | Seq Scan on trip → Index Scan `idx_trip_completed_at` |
| **P3** | 15.54 (1.21) | 3.89 (0.09) | 4.0× | 13.13 → **1.03** (13×) | 982 → 633 | Seq Scan → Bitmap Index Scan `idx_trip_requested_queue` |
| P4 (control) | 40.13 (1.75) | 50.62 (2.16) | — | 47.28 → 49.73 | 1,648 → 1,648 | Unchanged (hash joins over full tables) |

Interpretation:

- **P1.** The server work fell from scanning all 982 pages of `trip` to 6 pages. The client time only fell 2.9× because about **2.4 ms per call is network round trip** through Docker Desktop's port forwarding, which no index can remove. The planner chose a bitmap scan plus a small sort instead of an ordered index scan, which is cheaper for about 5 rows per passenger.
- **P2.** This is the moderate case. A week holds about 7% of completed trips, so the index replaces the scan, but the nested loop into `payment` still reads about 1,700 pages (random access). Buffers *increase* while time decreases: fewer rows are processed, even though more individual pages are touched.
- **P3.** The partial index holds only the 1,000 REQUESTED trips (16 KiB), so the dispatch queue no longer depends on the 50,000-row table size.
- **P4** reads every passenger rating and joins all trips. No selective predicate exists, so a sequential scan with hash joins is the correct plan and **indexes do not help**. The 26% difference is the between-phase noise described in section 2.4, with an identical plan and buffer count.

### 5.2 MongoDB

| Query | Baseline ms (IQR) | Indexed ms (IQR) | Speed-up | Docs examined | Keys examined | Plan change |
|---|---:|---:|---:|---|---:|---|
| **M1** | 154.92 (12.32) | 2.82 (0.17) | **54.9×** | 268,167 → 6 | 6 | COLLSCAN + SORT → IXSCAN, no sort |
| **M2** | 56.96 (2.28) | 2.81 (0.16) | **20.3×** | 92,000 → 4 | 4 | COLLSCAN + SORT → IXSCAN + LIMIT |
| **M3** | 128.11 (4.03) | 2.95 (0.19) | **43.5×** | 200,000 → 1 | 7 | COLLSCAN → IXSCAN (2dsphere compound) |
| M4 (control) | 291.93 (10.97) | 330.88 (11.25) | — | 268,167 → 268,167 | 0 | Unchanged |
| **M5** | 108.68 (4.22) | 2.65 (0.08) | **41.0×** | 200,000 → 1 | 1 | COLLSCAN + SORT → IXSCAN + LIMIT 1 |

Interpretation:

- Every selective query moved from reading the whole collection to examining exactly the documents returned (keys examined ≈ documents returned). The in-memory `SORT` stage disappeared because the index provides the order.
- Indexed latencies converge to about **2.7–3 ms**, which is the client round-trip floor of this environment (section 6.2 shows the same floor for single inserts). Server time is below `executionTimeMillis` resolution (0 ms).
- **M4** matches two event types over a month (about 10% of the collection) and then groups by trip. An index on `{event_type, timestamp}` could reduce the documents read, but the `$group` over about 30,000 events would still dominate. We chose not to add a fifth index whose write cost applies to every event insert. The 13% difference is within between-phase noise.

### 5.3 Storage Cost

Index sizes were measured right after index creation (`--phase sizes`, `evidence/query_tuning/index_sizes.json`).

| PostgreSQL index | KiB | | MongoDB index | KiB |
|---|---:|---|---|---:|
| idx_trip_passenger_requested | 1,552 | | idx_available_time_location | 4,552 |
| idx_trip_driver_requested | 1,528 | | idx_trip_timeline | 3,708 |
| idx_trip_completed_at (partial) | 848 | | idx_driver_latest | 2,788 |
| idx_trip_requested_queue (partial) | **16** | | idx_recipient_inbox | 1,512 |
| idx_driver_vehicle_lookup | 56 | | | |
| **Total** | **4,000 (3.9 MiB)** | | **Total** | **12,560 (12.3 MiB)** |

- In PostgreSQL the new indexes add about **51% of the size of the `trip` table** (7.7 MiB). The partial queue index is 97 times smaller than a full-table index on the same column, because it only stores pending trips.
- In MongoDB the new indexes (12.3 MiB) add about 56% to the compressed collection data (22.1 MiB for all three collections; `driver_locations` alone is 7.3 MiB of storage). WiredTiger compresses documents heavily, but index keys much less, so the indexes are a large share of the total.
- **Free space after writes.** Rolled-back inserts (PostgreSQL) and deleted documents (MongoDB) leave free space inside index files. `VACUUM` and WiredTiger make it reusable but do not return it to the operating system. During testing, indexes measured after repeated write benchmarks were up to 50% larger (for example 2,312 KiB instead of 1,552 KiB). This is why sizes are measured on freshly built indexes. Operationally, `REINDEX` / `compact` would be needed to reclaim the space.

### 5.4 Effect on Write Operations

| Workload | Baseline ms | Indexed ms | Overhead |
|---|---:|---:|---:|
| PostgreSQL: INSERT 5,000 trip requests (rolled back) | 80.9 | 96.5 | **+19%** |
| MongoDB: insert_many 5,000 driver_locations | 89.0 | 156.8 | **+76%** |
| MongoDB: insert_many 5,000 notifications | 76.9 | 112.9 | **+47%** |

- PostgreSQL maintains 3 of the 4 trip indexes for each new request: passenger, driver (NULL keys are indexed too) and the REQUESTED queue. The partial `idx_trip_completed_at` is skipped because the inserted rows are not COMPLETED, which is a further benefit of partial indexes.
- `driver_locations` has the highest write volume of the platform (periodic GPS updates) and now carries two indexes, including a 2dsphere index. Computing geospatial index keys is the main cost. This trade-off is acceptable: matching (M3) and driver tracking (M5) became 40× faster. For a production fleet, the alternatives would be a TTL or capped collection for recent positions, or keeping only the latest position per driver in a separate collection.

## 6. Server Configuration Settings

All settings were measured in the same session, one after another, with indexes present (`evidence/query_tuning/settings/`).

### 6.1 PostgreSQL

| Setting | Original | Tested | Workload | Median ms (IQR) | Observation |
|---|---|---|---|---:|---|
| `work_mem` | 4MB | 64kB | P4 | 67.10 (2.20) | Hash join split into **32 batches** (spilled to disk): **+75%** |
| | | 4MB | P4 | 38.39 (1.87) | 1 batch, in memory |
| | | 32MB | P4 | 38.28 (10.45) | No change: peak hash memory is 2.2 MB, already below 4MB |
| `random_page_cost` | 4 | 4 | P2, 30-day windows | 12.60 (0.80) | Hash join + Seq Scan on payment |
| | | 1.1 | P2, 30-day windows | 10.39 (1.72) | Planner switches to **nested loop with index scans**: −18% |
| `max_parallel_workers_per_gather` | 2 | 0 / 2 / 4 | P4 | 43.14 / 40.11 / 39.80 | **No parallel plan in any case**: tables are below `min_parallel_table_scan_size` (8MB; trip = 7.7 MiB); differences are noise |
| `jit` | on (`jit_above_cost` 100000) | on (default) | P4 | 38.47 (1.21) | JIT not triggered (plan cost below threshold) |
| | | on, `jit_above_cost` = 0 | P4 | 50.09 (15.48) | JIT compiled 27 functions in **19 ms**: **+30%** |
| | | off | P4 | 40.55 (4.69) | Same as default |

Conclusions:

- **`work_mem`**: the default is sufficient for this dataset. Too small a value causes disk spills and a 75% slowdown, while a larger value gives nothing because the hash tables already fit. Since `work_mem` applies to each sort/hash operation in each connection, raising it globally is risky. The recommendation is to raise it only for a reporting role or session when the data grows.
- **`random_page_cost`**: the default (4) models spinning disks. On the NVMe SSD, 1.1 led the planner to prefer index access and gave a consistent 18% improvement. **Recommended change** for SSD storage.
- **`max_parallel_workers_per_gather`**: **no effect.** The planner does not consider parallel scans for tables below 8 MB. Parallel query only becomes relevant at the `extended` profile (250,000 trips).
- **`jit`**: **no benefit.** JIT compilation costs more than it saves for short OLTP and reporting queries at this size. The default threshold already prevents it, so keeping the default (or `jit = off` for the OLTP workload) is justified.
- `shared_buffers` was not tested because it requires a server restart and the whole database (40 MiB) fits in the default 128 MB. A restart-based experiment (for example 16MB vs 128MB with cold-cache runs) is proposed for a larger dataset.

### 6.2 MongoDB

| Setting | Original | Tested | Workload | Median ms (IQR) | Observation |
|---|---|---|---|---:|---|
| `internalQueryFrameworkControl` (query engine) | trySbeRestricted | trySbeRestricted | M4 | 315.60 (9.36) | `$group` pushed into the SBE engine |
| | | trySbeEngine | M4 | 272.98 (12.33) | Whole pipeline in SBE: **−14%** |
| | | forceClassicEngine | M4 | 335.51 (8.05) | Classic engine: +6% |
| | | all three | M1 | 2.63 / 3.05 / 2.66 | No relevant difference (index point lookup, round-trip bound) |
| `internalQueryMaxBlockingSortMemoryUsageBytes` | 100 MiB | 100 MiB | blocking sort of 19,817 UNREAD notifications | 186.97 (16.08) | Sort in memory, 0 spills |
| | | 1 MiB | same | 203.97 (12.75) | `usedDisk: true`, **5 spills**: +9% |
| | | 256 KiB | same | 223.61 (10.48) | **27 spills**: +20% |
| Journal durability (`journalCommitInterval` + write concern `j`) | 100 ms, j:false | 100 ms, j:false | 500 × insert_one | 3,163 µs/insert | Acknowledged before the journal flush |
| | | 500 ms, j:false | same | 3,270 µs/insert | No latency change (+3%, noise) |
| | | 100 ms, j:true | same | 5,360 µs/insert | Waits for the journal: **+69%** |
| WiredTiger `cache_size` | 3,287 MiB | 3,287 MiB | M4 / M3 | 298.61 / 2.82 | — |
| | | 256 MiB | M4 / M3 | 330.63 / 3.18 | +11% / +13%, within noise (IQR 15–17 ms on M4); no eviction because the data fits |

Conclusions:

- **Query engine.** Running the whole M4 pipeline in the newer SBE engine was 14% faster, and the classic engine was the slowest. However, `internalQueryFrameworkControl` is an internal parameter, and in 8.0 the default (`trySbeRestricted`) deliberately limits SBE to selected query shapes. Enabling it for everything could cause regressions in queries that were not tested. The default is kept; the result supports upgrading or testing broader SBE use for analytics queries.
- **Sort memory limit.** Lowering the limit forces disk spills and slows the sort in proportion to the number of spills. The query is a full scan of the UNREAD notifications, which `idx_recipient_inbox` cannot serve because the query does not specify a recipient. The proper fix for a frequent query of this kind is an index that provides the order, not more memory. The default limit is kept.
- **Durability.** Waiting for the journal (`j:true`) costs 69% per insert. `journalCommitInterval` does not change latency for `j:false` writes, but it widens the window of possible data loss after a crash (up to 100 ms by default, up to 500 ms when raised). Driver locations are high-volume, replaceable operational data (PostgreSQL is authoritative), so `w:1, j:false` with the default interval is justified. `j:true` would be appropriate for data that cannot be regenerated.
- **Cache size.** The compressed data (22 MiB) fits even in a 256 MiB cache, so the cache size has no measurable effect at this volume. The test would become meaningful once the working set exceeds the cache (`extended` profile or a much smaller cache).

## 7. Summary and Limitations

- Selective lookups benefited the most: **20–55× faster in MongoDB** (from full collection scans to examining only the matching documents) and **13–83× less server execution time for the PostgreSQL lookups P1 and P3**. The weekly revenue report (P2) improved 1.4× on the client side (1.5× in server execution time). Client-side gains are smaller because about 2.5 ms of each call is a fixed round-trip cost.
- Queries that read most of the data (P4, M4) did not improve with indexes. This was expected and confirmed by unchanged plans.
- The cost is **+19% (PostgreSQL) and +47–76% (MongoDB) on bulk inserts**, and 3.9 MiB / 12.3 MiB of extra storage.
- Two configuration changes gave measurable improvements: `random_page_cost = 1.1` (PostgreSQL, −18%) and the SBE engine for aggregations (MongoDB, −14%, internal parameter, not applied). Too-small memory settings were shown to cause disk spills. Parallel query, JIT and the cache size had **no benefit** at this dataset size, for the documented reasons.
- **Limitations:**
  - Measurements use a warm cache on a single laptop running Docker Desktop. CPU frequency scaling causes up to about 25% variation between phases (section 2.4).
  - Server-side MongoDB timings have millisecond resolution.
  - Settings were tested with a single client, so the effects of concurrency (for example `work_mem` multiplied by many connections, or lock contention while building indexes) were not measured.
  - Results should be repeated at the `extended` profile before production sizing.
