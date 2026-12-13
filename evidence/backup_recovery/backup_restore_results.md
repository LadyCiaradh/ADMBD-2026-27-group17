# Backup and restore results

- Backup id: `20261213T022730Z`
- Backup created (UTC): 2026-12-13T02:27:32.672+00:00
- Restored (UTC): 2026-12-13T02:27:38.451+00:00
- Validated (UTC): 2026-12-13T02:27:39.172+00:00
- Tools: pg_dump (PostgreSQL) 17.12 (Debian 17.12-1.pgdg13+1); mongodump version: 100.20.1
- Overall validation result: **PASSED**

## Backup and restore measurements

| DBMS | Backup file | Size (MiB) | Backup (s) | Restore tool (s) | Restore total (s) | Restored into |
|---|---|---:|---:|---:|---:|---|
| PostgreSQL | `tvde_postgres.dump` | 3.902 | 0.573 | 0.422 | 1.056 | `tvde_restore_test` |
| MongoDB | `tvde_mongodb.archive.gz` | 11.857 | 0.671 | 4.33 | 4.621 | `tvde_operations_restore_test` |

Validation took 0.72 s.

## Recovery objectives

| DBMS | Target RTO | Observed restore + validation | RTO met | Target RPO | Prototype worst-case RPO | RPO met |
|---|---:|---:|---|---:|---:|---|
| PostgreSQL | 60 min | 1.776 s | yes | 15 min | 1440 min (daily dump) | no |
| MongoDB | 120 min | 5.341 s | yes | 60 min | 1440 min (daily dump) | no |

## Record counts (source at backup time vs restored)

| DBMS | Table/collection | Source | Restored |
|---|---|---:|---:|
| PostgreSQL | audit_records | 0 | 0 |
| PostgreSQL | driver | 1000 | 1000 |
| PostgreSQL | driver_vehicle | 1000 | 1000 |
| PostgreSQL | passenger | 10000 | 10000 |
| PostgreSQL | payment | 42000 | 42000 |
| PostgreSQL | rating | 63123 | 63123 |
| PostgreSQL | trip | 50000 | 50000 |
| PostgreSQL | vehicle | 1000 | 1000 |
| MongoDB | driver_locations | 200000 | 200000 |
| MongoDB | notifications | 92000 | 92000 |
| MongoDB | trip_events | 268167 | 268167 |

## Validation checks

| DBMS | Check | Result |
|---|---|---|
| PostgreSQL | row count audit_records | PASS |
| PostgreSQL | row count driver | PASS |
| PostgreSQL | row count driver_vehicle | PASS |
| PostgreSQL | row count passenger | PASS |
| PostgreSQL | row count payment | PASS |
| PostgreSQL | row count rating | PASS |
| PostgreSQL | row count trip | PASS |
| PostgreSQL | row count vehicle | PASS |
| PostgreSQL | schema objects (constraints, triggers, indexes, functions) | PASS |
| PostgreSQL | integrity: trip without passenger | PASS |
| PostgreSQL | integrity: trip without driver | PASS |
| PostgreSQL | integrity: trip without vehicle | PASS |
| PostgreSQL | integrity: payment without trip | PASS |
| PostgreSQL | integrity: rating without trip | PASS |
| PostgreSQL | query result Q1 completed trips and revenue per month | PASS |
| PostgreSQL | query result Q2 top 5 drivers by passenger rating (min. 5 ratings) | PASS |
| PostgreSQL | query result Q3 payments per status | PASS |
| PostgreSQL | CHECK constraint enforced (amount = -1 rejected) | PASS |
| MongoDB | document count driver_locations | PASS |
| MongoDB | document count notifications | PASS |
| MongoDB | document count trip_events | PASS |
| MongoDB | indexes per collection | PASS |
| MongoDB | JSON Schema validators present | PASS |
| MongoDB | query result M-Q1 trip events per type | PASS |
| MongoDB | query result M-Q2 unread notifications per recipient type | PASS |
| MongoDB | query result M-Q3 last known location of 5 drivers | PASS |
| MongoDB | validator enforced (invalid status rejected) | PASS |
| Cross-DB | trip_events.trip_id exists in restored trip | PASS |
| Cross-DB | driver_locations.driver_id exists in restored driver | PASS |
| Cross-DB | notifications.recipient_id exists in restored passenger/driver | PASS |
