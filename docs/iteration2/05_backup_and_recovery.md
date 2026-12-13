# Backup and Recovery

**ADMBD 2026/2027 – Group 17**

**Ride-Hailing Platform (TVDE) – Iteration 2**

## 1. Scope and Artefacts

This section shows how both databases are backed up, restored into separate test databases and checked after the restore. It follows the policy from Iteration 1 ([Backup Policy Specification](../iteration1/05-backup-policy.md)) and records the measured times and sizes.

| Artefact | Purpose |
|---|---|
| `scripts/backup_restore.py` | Backup, restore, validation, listing and pruning of backups |
| `backups/<backup_id>/` | Backup files and `manifest.json` (local only, ignored by Git) |
| `evidence/backup_recovery/backup_restore_results.md` | Results of the last run: sizes, times, counts, checks, RTO/RPO |
| `evidence/backup_recovery/backup_restore_results.json` | Same results in JSON (copy of the manifest) |
| `evidence/backup_recovery/backup_history.csv` | One line per validated run, to compare runs |

Execution instructions are in `instructions.md`, step 16.

## 2. What Was Implemented Compared to Iteration 1

| Iteration 1 policy | Iteration 2 prototype | Status |
|---|---|---|
| PostgreSQL logical backup with `pg_dump -Fc` | `pg_dump --format=custom` with the `tvde_backup` account | Implemented |
| MongoDB logical backup with `mongodump` | `mongodump --archive --gzip` with the `tvde_backup` account | Implemented |
| Restore with `pg_restore` / `mongorestore` into an isolated database | Restore into `tvde_restore_test` and `tvde_operations_restore_test` | Implemented |
| Validation by counts, constraints, indexes and queries | About 30 automatic checks (section 6) | Implemented |
| Backups kept apart from the database volumes | Files copied out of the containers to `backups/` on the host | Implemented (same physical disk, see limitations) |
| Daily / weekly / monthly retention | `prune --keep N` keeps the last N backups; no scheduler | Partly (manual or cron) |
| PostgreSQL WAL archiving and PITR (target production) | Not implemented | Proposed only |
| MongoDB snapshots or continuous backup (target production) | Not implemented (no replica set in the prototype) | Proposed only |
| Encrypted, off-site backup storage | Not implemented | Proposed only |

The only change from the Iteration 1 plan is that MongoDB is backed up to a single compressed archive (`--archive --gzip`) instead of a folder (`--out`). One file is easier to copy, hash and restore with a different database name.

## 3. Backup Procedure

### 3.1 Commands

```bash
python scripts/backup_restore.py backup      # create a backup
python scripts/backup_restore.py restore     # restore the latest backup into the test databases
python scripts/backup_restore.py validate    # check the restored data
python scripts/backup_restore.py all         # the three steps above, in order
python scripts/backup_restore.py list        # list local backups
python scripts/backup_restore.py prune --keep 7
```

The script calls the native tools inside the containers. The equivalent manual commands are:

```bash
# PostgreSQL (password in PGPASSWORD, not on the command line)
docker exec -e PGPASSWORD tvde_postgres pg_dump -U tvde_backup -d tvde \
  --format=custom --compress=6 --no-password -f /tmp/tvde_postgres.dump
docker cp tvde_postgres:/tmp/tvde_postgres.dump backups/<backup_id>/

# MongoDB (password read from a temporary config file with mode 600)
docker exec tvde_mongodb mongodump --config=/tmp/cfg.yaml --username=tvde_backup \
  --authenticationDatabase=admin --db=tvde_operations \
  --excludeCollection=system.profile --archive=/tmp/tvde_mongodb.archive.gz --gzip
docker cp tvde_mongodb:/tmp/tvde_mongodb.archive.gz backups/<backup_id>/
```

### 3.2 Scope, format, accounts and location

| | PostgreSQL | MongoDB |
|---|---|---|
| Tool | `pg_dump` 17 | `mongodump` (MongoDB Database Tools shipped with `mongo:8.0`) |
| Scope | Database `tvde`: schema, data, constraints, triggers, functions, indexes, privileges, `audit_records` | Database `tvde_operations`: all collections, indexes, JSON Schema validators, `audit_records` |
| Not included | Roles and passwords (cluster level; recreated by `security_setup.py`) | Users and roles; `system.profile` |
| Format | Custom archive, compressed (level 6) | BSON archive, gzip |
| Account | `tvde_backup` (`pg_read_all_data`, read-only sessions) | `tvde_backup` (built-in `backup` role) |
| Location | `backups/<backup_id>/tvde_postgres.dump` | `backups/<backup_id>/tvde_mongodb.archive.gz` |

The backup account can only read. A stolen backup password cannot change or delete data. Restores use `tvde_admin`, as decided in [Security and Access Management](03_security_and_access_management.md).

Each backup folder has a `manifest.json` with:

- the backup id (UTC timestamp) and tool versions;
- size, duration and SHA-256 hash of each file;
- the number of entries in the PostgreSQL archive (`pg_restore --list`);
- row and document counts of the source just before the backup;
- the number of constraints, triggers, indexes and functions, and the MongoDB indexes and validators.

The hash is checked again before every restore, so a changed or damaged file is refused.

## 4. Consistency Between the Two Databases

There is no shared snapshot across PostgreSQL and MongoDB, and the project does not use distributed transactions. The two backups are taken one after the other. The order was chosen on purpose:

1. **MongoDB first, then PostgreSQL.** MongoDB documents point to PostgreSQL rows (`trip_id`, `driver_id`, `passenger_id`). The application never deletes PostgreSQL rows (see the permissions matrix), so every id saved in the MongoDB backup already exists when the PostgreSQL backup starts a moment later.
2. **Restore PostgreSQL first, then MongoDB.** This follows section 5.7.3 of the policy: the business data is restored and checked before the operational data that depends on it.
3. **Cross-database check after restore.** The validation confirms that every `trip_id`, `driver_id` and `recipient_id` in the restored MongoDB copy exists in the restored PostgreSQL copy.

The gap between the two dumps is a few seconds. A trip created in that gap is in the PostgreSQL backup but its first events are not in the MongoDB backup. This is accepted: missing events are less harmful than events that point to a trip that does not exist. In the prototype the backups run without other writers, so the gap is empty.

## 5. Restore Procedure

The restore never touches the main databases. The script refuses a target named `tvde` or `tvde_operations`.

**PostgreSQL.** The test database is dropped and created again, `CONNECT` is revoked from `PUBLIC`, and the dump is restored in one transaction:

```bash
docker exec tvde_postgres psql -U tvde_admin -d postgres -c 'DROP DATABASE IF EXISTS "tvde_restore_test" WITH (FORCE)'
docker exec tvde_postgres psql -U tvde_admin -d postgres -c 'CREATE DATABASE "tvde_restore_test"'
docker exec tvde_postgres pg_restore -U tvde_admin -d tvde_restore_test \
  --exit-on-error --single-transaction /tmp/restore.dump
```

`--single-transaction` means the restore is all or nothing. `--exit-on-error` stops at the first error instead of leaving a half-restored database. `ANALYZE` runs afterwards so the restored copy has statistics.

**MongoDB.** The archive is restored under another database name:

```bash
docker exec tvde_mongodb mongorestore --config=/tmp/cfg.yaml --username=tvde_admin \
  --authenticationDatabase=admin --archive=/tmp/restore.archive.gz --gzip \
  --nsInclude='tvde_operations.*' \
  --nsFrom='tvde_operations.*' --nsTo='tvde_operations_restore_test.*' --drop
```

Collections are created with their validators and indexes, then filled.

## 6. Validation of the Restored Data

A successful backup alone does not prove anything. `validate` runs these checks and stops with exit code 1 if any fails:

| Area | PostgreSQL | MongoDB |
|---|---|---|
| Counts | Rows per table equal the source counts at backup time | Documents per collection equal the source counts at backup time |
| Structure | Same number of constraints, triggers, indexes and functions | Same index names per collection; validators present |
| Integrity | No trip without passenger, driver or vehicle; no payment or rating without trip | Validator rejects an invalid notification (code 121) |
| Rules still active | A payment with `amount = -1` is rejected (`CHECK`) | – |
| Queries | Q1 revenue per month, Q2 top-rated drivers, Q3 payments per status: same result as the source | M-Q1 events per type, M-Q2 unread notifications, M-Q3 last driver locations: same result as the source |
| Cross-database | – | Every `trip_id`, `driver_id` and `recipient_id` exists in the restored PostgreSQL copy |

The query checks compare the restored copy with the live source. They are only valid when nothing writes to the source between the backup and the validation, which is the case in the test.

## 7. Results

The full output of the last run is in [`evidence/backup_recovery/backup_restore_results.md`](../../evidence/backup_recovery/backup_restore_results.md). Summary for the `recommended` profile:

Backup id `20261213T022730Z`, PostgreSQL 17.12 (`pg_dump` 17.12), MongoDB Database Tools 100.20.1. Overall validation result: **PASSED** (30 of 30 checks).

| DBMS | Records in backup | Backup size (MiB) | Backup (s) | Restore tool (s) | Restore total (s) |
|---|---:|---:|---:|---:|---:|
| PostgreSQL | 168,123 rows in 8 tables | 3.902 | 0.573 | 0.422 | 1.056 |
| MongoDB | 560,167 documents in 3 collections | 11.857 | 0.671 | 4.330 | 4.621 |

Validation of both restored databases took 0.72 s. `mongorestore` reported 560,167 documents restored and 0 failed. The PostgreSQL archive has 101 entries (`pg_restore --list`).

MongoDB is slower to restore than PostgreSQL even though the data is similar in size: it has more records (560k vs 168k) and rebuilds its indexes, including the `2dsphere` index, after loading the documents.

Environment: same machine and Docker setup as Part 2 (see `evidence/query_tuning/baseline/environment.json`). Warm cache. No other workload during the test. Logging settings as in Part 4.

## 8. Comparison with RTO and RPO

| DBMS | Target RTO | Target RPO | Prototype RTO | Prototype worst-case RPO |
|---|---:|---:|---|---|
| PostgreSQL | 1 hour | 15 minutes | 1.8 s (restore 1.06 s + validation 0.72 s) | 24 hours (one dump per day) |
| MongoDB | 2 hours | 1 hour | 5.3 s (restore 4.62 s + validation 0.72 s) | 24 hours (one dump per day) |

**RTO.** The measured restore time is far below the target. This is expected with a dataset of tens of MiB. The measurement does not include work that a real incident needs: noticing the problem, deciding what to restore, and reconnecting the application. Those steps are timed in the recovery drill ([Incident Response Plan](06_incident_response_plan.md), section 9). With the `extended` profile or real production volumes the restore time grows roughly with the data size, and index builds become the slow part.

**RPO.** The prototype does **not** meet the RPO. With one logical backup per day, up to 24 hours of changes can be lost. Running `pg_dump` every 15 minutes is possible at this size, but it does not scale: each dump reads the whole database. As planned in Iteration 1, the RPO targets need:

- PostgreSQL: continuous WAL archiving plus a base backup, which allows point-in-time recovery (loss limited to the last archived WAL segment, normally under a minute);
- MongoDB: a replica set with oplog-based continuous backup or frequent snapshots.

The recovery drill shows this gap in practice: data written after the last backup cannot be recovered from it.

**Measurement limitations.**

- Times include `docker exec` and `docker cp` overhead.
- Only a small dataset and a warm cache were used.
- The backup and the database are on the same physical disk.
- Each value comes from a single run; `backup_history.csv` keeps every run so that more runs can be compared.

## 9. Backup Security and Retention

- **Least privilege.** Backups use `tvde_backup` (read only). Restores use `tvde_admin`.
- **No secrets in commands.** The PostgreSQL password is passed through the `PGPASSWORD` environment variable. The MongoDB password is written to a temporary file with mode `600` inside the container and deleted at the end. Neither appears in process lists, shell history or `docker inspect`.
- **Not in Git.** `backups/` and `*.dump` are in `.gitignore`. Backup files contain personal data (synthetic here, but treated as real).
- **Integrity.** SHA-256 hashes in the manifest are checked before every restore.
- **Retention.** `prune --keep 7` keeps the seven most recent backups, which matches the 7 daily backups of the policy. Weekly and monthly copies are not automated in the prototype. A daily run could be scheduled with cron, for example:

  ```cron
  30 3 * * * cd /path/to/repo && .venv/bin/python scripts/backup_restore.py all && .venv/bin/python scripts/backup_restore.py prune --keep 7
  ```

## 10. Limitations

- Backups are not encrypted and stay on the same machine. The target design stores them encrypted in separate object storage with deletion protection.
- No point-in-time recovery. The RPO targets are not met by the prototype (section 8).
- PostgreSQL roles and MongoDB users are not in the backups. After a full rebuild, run `scripts/security_setup.py` before using the application accounts.
- The script assumes no writers during the backup. With an active application, `pg_dump` is still consistent on its own (it uses one snapshot), but MongoDB `mongodump` without `--oplog` is not a point-in-time copy. `--oplog` needs a replica set.
- The restore test uses the same PostgreSQL and MongoDB servers as the main databases, in separate databases. A full test of a lost server is covered by scenario S3 of the incident response plan.
