# Incident Response and Data Recovery Plan

**ADMBD 2026/2027 – Group 17**

**Ride-Hailing Platform (TVDE) – Iteration 2**

## 1. Purpose and Scope

This plan says what the team does when something goes wrong with the PostgreSQL or MongoDB data of the TVDE platform. It covers four scenarios, the people responsible, the evidence to keep, and a controlled recovery drill that was run on disposable copies of the databases.

It builds on the other parts of the project:

- [Security and Access Management](03_security_and_access_management.md): accounts, roles, permissions matrix;
- [Logging and Auditing](04_logging_and_auditing.md): server logs, `audit_records`, search commands;
- [Backup and Recovery](05_backup_and_recovery.md): backup, restore and validation scripts.

## 2. Roles and Responsibilities

In the prototype the team plays every role. In production each role would be a named person with a deputy.

| Role | Who (team) | Main tasks |
|---|---|---|
| Incident lead / DBA on call | Element 5 | Opens the incident, sets severity, decides on restore, runs recovery, writes the report |
| Security lead | Element 3 | Account lockout, password rotation, privilege review |
| Audit and evidence | Element 4 | Collects and preserves logs and audit records, builds the timeline |
| Data owner | Element 1 | Confirms which data is affected and what "correct" looks like; checks integrity rules |
| Application and performance | Element 2 | Stops or reconnects the application, runs the representative queries after recovery |

## 3. Severity Levels

| Level | Meaning | Example | First response |
|---|---|---|---|
| SEV1 | Business data lost or exposed, or platform down | Payments deleted; credentials leaked | Immediately |
| SEV2 | Partial loss or wrong data, platform still runs | Notifications corrupted | Within 1 hour |
| SEV3 | No data impact yet, risk found | Backup failed once; many failed logins | Next working day |

The recovery targets come from the Iteration 1 policy: PostgreSQL RTO 1 h / RPO 15 min, MongoDB RTO 2 h / RPO 1 h. The prototype meets the RTO but not the RPO (see [Backup and Recovery](05_backup_and_recovery.md), section 8).

## 4. Common Steps for Every Incident

1. **Detect.** Alert, failed check, or user report. Write down the time in UTC.
2. **Assess.** Which DBMS, which tables or collections, which period, which accounts. Set the severity.
3. **Contain.** Stop the damage from growing. Do not delete or overwrite evidence.
4. **Preserve evidence.** Save logs and audit records **before** any restore (commands in section 4.1).
5. **Recover.** Restore into a separate database first, then copy back or switch over.
6. **Validate.** Counts, integrity checks, representative queries, cross-database references.
7. **Communicate.** Short updates at the start, after containment and at the end.
8. **Follow up.** Short blameless report within 5 working days, with actions and owners.

### 4.1 Evidence collection commands

```bash
EVIDENCE=incident/$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$EVIDENCE" && cd "$EVIDENCE"

# Server logs (PostgreSQL connections, DDL, errors, slow statements; MongoDB auth and commands)
docker logs --timestamps --since 24h tvde_postgres > postgresql.log 2>&1
docker logs --timestamps --since 24h tvde_mongodb  > mongodb.log 2>&1

# PostgreSQL audit trail
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "\copy (SELECT * FROM audit_records WHERE occurred_at >= now() - interval '24 hours' ORDER BY occurred_at) TO STDOUT WITH CSV HEADER" > pg_audit_records.csv

# MongoDB audit collection and slow operations
docker exec tvde_mongodb mongoexport -u tvde_admin --authenticationDatabase admin -p \
  --db tvde_operations --collection audit_records --out /tmp/audit.json
docker cp tvde_mongodb:/tmp/audit.json mongo_audit_records.json

# Current privileges, to compare with the expected matrix
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "\dp" > pg_privileges.txt

sha256sum * > SHA256SUMS
```

The evidence folder is kept outside Git and outside the database volumes. Its hash list shows that the files were not changed later.

## 5. Scenario S1 – Accidental Deletion or Corruption of Transactional Data (PostgreSQL)

**Example.** An administrator runs a clean-up script against the wrong database and deletes the last month of payments. A wrong `UPDATE` without `WHERE` has the same handling.

| Phase | Actions |
|---|---|
| Detection | Audit trigger rows with `operation = 'DELETE'` on `payment` (the application account has no `DELETE`, so any `DELETE` is unusual); sudden drop in `SELECT count(*)`; failed nightly validation; user reports of missing receipts. |
| Assessment | Query `audit_records` for actor, session, time window and number of rows. Find the last backup taken **before** the first bad statement. List changes made after that backup, because the backup cannot bring them back. |
| Containment | Stop the job or session (`SELECT pg_terminate_backend(pid)` with the `session_id` from the audit record). Suspend writes on the affected table: `REVOKE INSERT, UPDATE ON payment FROM tvde_app_rw`. Do **not** restore over `tvde`. |
| Recovery | Restore the backup into a staging database (`restore_postgresql(..., "tvde_recovery")`). Copy only the missing rows back with `INSERT ... SELECT` keyed on `payment_id`. Re-apply the original grants from `08_security_roles.sql`. Changes after the backup are rebuilt from other sources (payment provider, MongoDB `trip_events`) or reported as lost. |
| Validation | Count, total amount and hash of the period equal the backup values; no payment without trip; Q3 "payments per status" gives the expected result; the application account can write again. |
| Communication | Internal: team channel at detection, containment and end. External (production): finance team, and the data protection officer if personal data was lost. |
| Follow-up | Run maintenance scripts with a read-only account by default; require `BEGIN` + check + `COMMIT`; add a row-count alarm; reduce the RPO with WAL archiving. |
| Responsible | Lead: Element 5. Evidence: Element 4. Data checks: Element 1. |
| Evidence | `audit_records` rows of the incident, PostgreSQL log lines with the session PID and `application_name`, backup id and manifest, validation output. |

This scenario is the one demonstrated in the controlled drill (section 8).

## 6. Scenario S2 – Credential Compromise or Access-Control Incident

**Example.** The `tvde_app` password from a developer's `.env` file is pushed to a public repository, or someone tries many passwords against the support account.

| Phase | Actions |
|---|---|
| Detection | Secret scanning alert; many `password authentication failed` lines in the PostgreSQL log or `Authentication failed` in the MongoDB log; logins from an unknown `application_name` or host; `permission denied` errors from the application account. |
| Assessment | Which account and which DBMS. Search the logs for its sessions since the leak (`docker logs tvde_postgres 2>&1 \| grep "user=tvde_app"`). Check the audit records for writes by that account. Compare current privileges with the permissions matrix. The account's permissions set the worst case: `tvde_app` can read and write but not delete; `tvde_backup` can read everything. |
| Containment | Block new logins: `ALTER ROLE tvde_app NOLOGIN;` and in MongoDB `db.updateUser("tvde_app", {roles: []})`. End open sessions: `SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE usename = 'tvde_app';`. Rotate the password in `.env` and run `python scripts/security_setup.py` (it updates both DBMSs). Remove the secret from Git history. |
| Recovery | Re-enable the account (`ALTER ROLE tvde_app LOGIN`) with the new password and re-run `security_setup.py` so the MongoDB role comes back. If the audit trail shows unwanted changes, treat them as scenario S1. |
| Validation | `python scripts/security_tests.py` passes; the old password is refused (failed login appears in the log); `\dp` matches the permissions matrix. |
| Communication | Team at once. Production: security officer; the data protection authority within 72 hours if personal data was likely read (GDPR art. 33). |
| Follow-up | Pre-commit secret scanning; shorter password lifetime; move secrets to a secret manager; alarm on failed-login bursts. |
| Responsible | Lead: Element 3 (security), supported by Element 5. Evidence: Element 4. |
| Evidence | Authentication log lines, audit records of the account, the commit that leaked the secret, output of `security_tests.py` after rotation. |

## 7. Scenario S3 – Loss of a Database Server or Volume

**Example.** The Docker volume `postgres_data` is removed by mistake (`docker compose down -v`), or the disk fails.

| Phase | Actions |
|---|---|
| Detection | Container does not start or restarts in a loop; `pg_isready` or MongoDB `ping` fails; application connection errors. |
| Assessment | Is the volume gone or only the container? (`docker volume ls`, `docker compose ps`, container logs). Which DBMS. Last good backup and its age. |
| Containment | Stop the application so it does not write to a new empty database. Keep the broken volume if it still exists (do not run `down -v` again). |
| Recovery | 1. `docker compose up -d` to create a clean server. 2. Restore PostgreSQL first (create `tvde`, then `pg_restore`). 3. Run `security_setup.py` (roles and passwords are not in the dump). 4. Restore MongoDB with `mongorestore` into `tvde_operations`. 5. Re-run `07_logging_audit.js` for the profiler setting. |
| Validation | `python scripts/validate_data.py` (counts and cross-database references), `python scripts/security_tests.py`, representative operations from Part 2. |
| Communication | Platform unavailable: notify users of the outage; status updates every 30 minutes. |
| Follow-up | Backups on separate storage; replica / standby server; protect volumes against `down -v` in shared environments. |
| Responsible | Lead: Element 5. Application: Element 2. Security setup: Element 3. |
| Evidence | Container logs before the failure, `docker volume ls` output, backup id used, validation output, measured downtime. |

## 8. Scenario S4 – Corruption of MongoDB Operational Data

**Example.** A faulty release marks all notifications as `READ`, or a bulk update writes wrong coordinates into `driver_locations`.

| Phase | Actions |
|---|---|
| Detection | Users report missing unread notifications; MongoDB profiler shows a large `updateMany` (`system.profile`, `slowms = 100`); count of `status: "UNREAD"` drops to 0 in monitoring. |
| Assessment | Find the operation in the profiler and server log (namespace, command, `appName`, time). Which documents and fields changed. MongoDB Community has no native audit, so the actor may only be known from the connection `appName` and the instrumented `audit_records`. |
| Containment | Roll back or stop the faulty release. If needed, remove `update` on `notifications` from `tvdeAppRole` for a while (`db.updateRole`). |
| Recovery | Restore the archive for the affected collection only into a staging database (`restore_mongodb(..., collections=["notifications"])`). Write back the original values by `_id` for documents changed in the incident window. `driver_locations` is high-volume, low-value data: it can also be left to refresh with new location updates instead of restored. |
| Validation | Unread counts per recipient type match the backup plus expected new documents; validators and indexes intact; M-Q2 query from Part 2 returns sensible results. |
| Communication | Team; product owner for user-facing impact. |
| Follow-up | Test bulk updates on a restored copy before release; add a document-count check per status. |
| Responsible | Lead: Element 5. Application: Element 2. Evidence: Element 4. |
| Evidence | Profiler entries, server log lines, release id, staging restore output. |

## 9. Controlled Data-Loss Drill

The S1 scenario (plus the related MongoDB data) was run end to end with `scripts/recovery_drill.py`. The drill never touches `tvde` or `tvde_operations`.

```bash
python scripts/backup_restore.py backup      # if no backup exists yet
python scripts/recovery_drill.py             # add --keep to inspect the drill databases
```

What the script does:

1. **Prepare.** Restores the latest backup into disposable databases `tvde_drill` and `tvde_operations_drill`.
2. **Baseline.** Records the payments of the most recent month (count, total amount, MD5 hash of all rows) and the number of trip events of those trips.
3. **Writes after the backup.** Inserts 3 trip events. They are not in any backup, so they show what the RPO gap means.
4. **Incident.** As `tvde_admin`, runs `DELETE FROM payment WHERE created_at >= <month start>` and deletes the trip events of those trips.
5. **Detection.** Reads the `DELETE` rows created by the audit trigger (actor, row count, session) and the drop in document count.
6. **Containment.** Revokes `INSERT, UPDATE` on `payment` from the application role in the drill database.
7. **Recovery.** Restores the backup into staging databases, copies back only the missing payments and trip events, and restores the original privileges.
8. **Validation.** Payments of the month match the baseline exactly (count, total, hash); no payment without trip; trip events match the backup; every `trip_id` exists in PostgreSQL. The 3 post-backup events are reported as lost.
9. **Evidence and clean-up.** Writes the timeline, collects the drill log lines from both servers and drops the disposable databases.

Results are in [`evidence/incident_response/recovery_drill_results.md`](../../evidence/incident_response/recovery_drill_results.md) (timeline, checks, audit summary). Server log lines of the drill are in `drill_postgresql_log.txt` and `drill_mongodb_log.txt` in the same folder. They were collected together with Element 4, so the audit trail can show both the deletion (`DELETE` by `tvde_admin`) and the recovery (`INSERT` by `tvde_admin`, `application_name = tvde_drill_recovery`).

Run `6cb84a97db66`, using backup `20261213T022730Z`. Result: **PASSED** (5 of 5 checks).

| Measure | Value |
|---|---|
| Payments deleted / recovered | 14,395 / 14,395 (all payments created since 2026-10-01) |
| Trip events deleted / recovered | 86,373 / 86,370 |
| Payments of the period after recovery | Same count, total (372,848.43) and MD5 hash as before the incident |
| Detection → validated | 5.6 s |
| Incident → validated | 6.2 s |
| Post-backup trip events lost | 3 of 3 (expected: they were written after the backup) |

The audit trail recorded 14,395 `DELETE` rows by `tvde_admin` at 02:27:54 UTC and 14,395 `INSERT` rows by `tvde_admin` at 02:27:58 UTC (the recovery). The PostgreSQL server log also caught the `DELETE` as a slow statement (100 ms) with `app=tvde_drill_operator`, the client address and the parameter value. That links the audit record to the session.

**What the drill shows.** Recovery from a logical backup is quick and exact for data that was in the backup. Data written after the backup is lost, which is the RPO gap discussed in [Backup and Recovery](05_backup_and_recovery.md). The audit trigger gave the actor, the time window and the number of rows at once. In MongoDB, detection relied on counts, because Community Edition has no native audit of deletes.

**Limits of the drill.** It is scripted, so detection is immediate; in a real incident, detection and decision time would dominate. It runs on the same servers as the main databases, in separate databases.
