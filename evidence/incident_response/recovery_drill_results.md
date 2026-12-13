# Controlled data-loss and recovery drill

- Run id: `6cb84a97db66`
- Backup used: `20261213T022730Z` (created 2026-12-13T02:27:32.672+00:00)
- Scenario: Accidental bulk deletion of recent payments (PostgreSQL) and related trip events (MongoDB) in a disposable environment
- Disposable databases: tvde_drill, tvde_drill_staging (PostgreSQL); tvde_operations_drill, tvde_operations_drill_staging (MongoDB)
- Incident → validated: **6.15 s**
- Detection → validated: **5.625 s**
- Result: **PASSED**

## Timeline (UTC)

| Time | Elapsed (s) | Phase | What happened |
|---|---:|---|---|
| 2026-12-13T02:27:47.661+00:00 | 0.013 | 0. Preparation | Build disposable environment from backup 20261213T022730Z |
| 2026-12-13T02:27:53.954+00:00 | 6.306 | 0. Preparation | Disposable copies ready: tvde_drill, tvde_operations_drill |
| 2026-12-13T02:27:54.105+00:00 | 6.457 | 1. Baseline | Payments since 2026-10-01: 14395; trip events of those trips: 86370 |
| 2026-12-13T02:27:54.106+00:00 | 6.458 | 1. Baseline | 3 trip events written after the backup (not protected by it) |
| 2026-12-13T02:27:54.106+00:00 | 6.458 | 2. Incident | Operator runs a clean-up meant for a test database against the drill database: DELETE FROM payment WHERE created_at >= period start; trip_events of the same trips deleted in MongoDB |
| 2026-12-13T02:27:54.576+00:00 | 6.928 | 2. Incident | Deleted 14395 payments and 86373 trip events |
| 2026-12-13T02:27:54.631+00:00 | 6.983 | 3. Detection | PostgreSQL audit trail shows bulk DELETE on payment; payment count 42000 -> 27605; MongoDB trip_events count 268170 -> 181797 |
| 2026-12-13T02:27:54.631+00:00 | 6.983 | 4. Assessment | Scope: payments created since 2026-10-01 and the trip events of those trips. Source for recovery: backup 20261213T022730Z. Changes made after the backup cannot come from it. |
| 2026-12-13T02:27:54.640+00:00 | 6.992 | 5. Containment | Application writes to payment suspended in the drill database (REVOKE INSERT, UPDATE FROM tvde_app_rw). MongoDB: the trip_events writer would be stopped at the application level |
| 2026-12-13T02:27:54.640+00:00 | 6.992 | 6. Recovery | Restore the backup into staging copies |
| 2026-12-13T02:27:59.967+00:00 | 12.319 | 6. Recovery | Re-inserted 14395 payments and 86370 trip events from the backup; original privileges restored |
| 2026-12-13T02:28:00.256+00:00 | 12.608 | 7. Validation | 5/5 checks passed. Lost (written after the backup): 3 of 3 post-backup trip events |
| 2026-12-13T02:28:00.780+00:00 | 13.132 | 8. Clean-up | Disposable databases dropped |

## Validation

| Check | Expected | Observed | Result |
|---|---|---|---|
| Payments of the period equal the baseline (count, total, md5) | `{'rows': 14395, 'total_amount': '372848.43', 'md5': '4807629838dbeb053ff7fae3eb5fe162'}` | `{'rows': 14395, 'total_amount': '372848.43', 'md5': '4807629838dbeb053ff7fae3eb5fe162'}` | PASS |
| Total payment count equals the baseline | `42000` | `42000` | PASS |
| Payments without trip | `0` | `0` | PASS |
| Trip events of the affected trips equal the backup state | `86370` | `86370` | PASS |
| trip_events.trip_id exists in drill trip table | `0` | `0` | PASS |

## Audit trail during the drill (PostgreSQL `audit_records`)

| Actor | Operation | Rows | First | Last |
|---|---|---:|---|---|
| tvde_admin | DELETE | 14395 | 2026-12-13T02:27:54.126+00:00 | 2026-12-13T02:27:54.218+00:00 |
| tvde_admin | INSERT | 14395 | 2026-12-13T02:27:58.221+00:00 | 2026-12-13T02:27:58.696+00:00 |
