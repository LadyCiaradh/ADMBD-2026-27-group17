# Logging and Auditing

**ADMBD 2026/2027 – Group 17**

**Ride-Hailing Platform (TVDE) – Iteration 2**

## 1. Scope and Objectives

This section documents the diagnostic logging and audit trail implemented for PostgreSQL and MongoDB. It distinguishes:

- **Diagnostic logs:** server events used to investigate errors, authentication and slow operations.
- **Audit records:** attributable records describing who performed an action, on which resource, when and with what outcome.

The implementation covers the accounts and permissions described in [Security and Access Management](03_security_and_access_management.md). The identities used in the tests are `tvde_admin`, `tvde_app`, `tvde_support` and `tvde_backup`.

| Artefact | Purpose |
|---|---|
| `docker-compose.yml` | PostgreSQL diagnostic logging settings |
| `database/postgresql/09_logging_audit.sql` | PostgreSQL audit table and payment trigger |
| `database/mongodb/07_logging_audit.js` | MongoDB audit collection and database profiler |
| `scripts/logging_audit.py` | Repeatable modification and audit-protection tests |
| `evidence/security/access_tests.json` | Security test events, including success, failure and denied operations |
| `evidence/logging_auditing/part4_log_excerpt.txt` | Sanitized, versioned excerpts of server logs and audit evidence |
| `evidence/logging_auditing/logging_audit_events.json` | Machine-readable results of the four Part 4 tests |

## 2. PostgreSQL Configuration

PostgreSQL uses native server logging configured in `docker-compose.yml`:

- `log_connections = on`
- `log_disconnections = on`
- `log_statement = ddl`
- `log_min_duration_statement = 100`
- `log_line_prefix = %m [%p] user=%u db=%d app=%a host=%r`

The logging settings record UTC timestamps, process identifiers, database usernames, database names, application names and client addresses where available.

DDL statements are recorded. Authentication successes and failures are recorded by PostgreSQL through `log_connections` and the authentication error. SELECT and DML statements with an execution time above 100 ms are recorded as slow or long-running statements.

PostgreSQL also records data modifications using `audit_records`. A trigger on `payment` writes:

- occurrence timestamp;
- database name;
- session actor;
- operation;
- table name;
- payment identifier;
- old/new status details.
- PostgreSQL backend process ID as the session identifier.

The trigger function has `SECURITY DEFINER` and is owned by `tvde_owner`. Therefore, `tvde_app` can modify `payment` and generate an audit record without receiving direct privileges on `audit_records`.

## 3. MongoDB Configuration

MongoDB Community Edition does not provide the native enterprise database auditing feature. The project therefore uses a justified alternative:

- MongoDB server logs for authentication and diagnostic events;
- MongoDB profiler level 1 with `slowms = 100` for slow operations;
- an `audit_records` collection written by an instrumented administrator client;
- role restrictions that prevent `tvde_app` from deleting or updating audit records.

The `audit_records` collection uses strict JSON Schema validation and a time/actor/operation index.
The instrumented update uses a generated request ID both as the MongoDB command `comment` and in the audit record, allowing correlation with profiler output where retained.

The application account is not allowed to write to this collection through its custom role. The audit test is performed by `scripts/logging_audit.py` using `tvde_admin`, while the audited action itself is performed by `tvde_app`.

This alternative does not capture every MongoDB access path. It cannot audit operations performed directly by an independent external client unless that client is instrumented or captured by the server profiler. It also cannot reconstruct which application column or field was changed for every native server operation. These limitations are documented below.

## 4. Event-Coverage Matrix

| Event | PostgreSQL mechanism | MongoDB mechanism | Location | Limitation |
|---|---|---|---|---|
| Successful login | `log_connections` and application name | MongoDB authentication/server log | Server logs | PostgreSQL failed login is in the log; password is never logged |
| Failed login | PostgreSQL authentication failure | MongoDB authentication failure | Server logs | Username and source may be available, but credentials are not |
| Denied operation | Server log or SQL error code | Server log plus access-test script | Server logs and security evidence | Client result is definitive; native MongoDB audit export is unavailable |
| Create/alter/drop role or user | `log_statement = ddl` / security test evidence | Instrumented security test | Server logs and security evidence | MongoDB role changes are not complete native audit events |
| Data modification | PostgreSQL trigger on `payment` | Instrumented client record for tested notification update | `audit_records` | PostgreSQL trigger coverage is currently limited to `payment`; MongoDB coverage is limited to instrumented paths |
| Diagnostic error | Native PostgreSQL/MongoDB server log | Native server log | Docker container logs | Log rotation remains local to the container |
| Slow query | PostgreSQL `log_min_duration_statement = 100` | MongoDB profiler, `slowms = 100` | PostgreSQL server log / MongoDB `system.profile` | PostgreSQL threshold is 100 ms; MongoDB profiler captures operations over the threshold |

The password setup is also protected from statement logging. PostgreSQL user setup uses `SET LOCAL log_statement = 'none'` around `ALTER ROLE ... PASSWORD`. MongoDB credentials are not passed on command lines in the setup script.

## 5. Audit Record Fields

Where available, records include:

- timestamp in UTC;
- database;
- actor or service identity;
- operation;
- affected resource;
- outcome;
- session/application identifier for application tests.

The PostgreSQL records use `occurred_at` as timestamp, `session_user` as actor and `details` for old/new values. MongoDB records use `timestamp`, `actor`, `operation`, `database`, `resource`, `outcome` and optional `details`.

PostgreSQL `audit_records.session_id` stores `pg_backend_pid()` for the database session. The PostgreSQL log prefix also contains the process ID and application name. MongoDB's instrumented audit records contain a request ID, which is also attached to the update as a command comment.

## 6. Execution

Start or recreate both containers after updating `docker-compose.yml`. This applies the PostgreSQL settings and Docker log rotation settings without deleting database volumes:

```powershell
docker compose up -d --force-recreate postgres mongodb
docker compose ps
```

Apply the PostgreSQL audit objects after creating the security roles:

```powershell
docker cp database/postgresql/09_logging_audit.sql tvde_postgres:/tmp/09_logging_audit.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/09_logging_audit.sql
```

Configure MongoDB auditing and the profiler:

```powershell
docker cp database/mongodb/07_logging_audit.js tvde_mongodb:/tmp/07_logging_audit.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/07_logging_audit.js -p
```

Run the security tests and the logging/auditing tests:

```powershell
python scripts/security_tests.py --no-evidence
python scripts/logging_audit.py
```

The local raw server logs and versioned evidence are in:

- `evidence/logging_auditing/logging_audit_events.json`
- `evidence/logging_auditing/part4_log_excerpt.txt`
- `evidence/security/access_tests.json`

The raw `postgresql_server.log` and `mongodb_server.log` files are generated locally by the script but are ignored by Git (`*.log`). The committed `.txt` excerpt contains sanitized representative lines for authentication, denied operations, PostgreSQL privilege changes, both data-modification audit records and slow-query logging. It contains no passwords or tokens.

## 7. Repeatable Log Searches

PostgreSQL:

```powershell
docker logs tvde_postgres 2>&1 | findstr "tvde_security_tests"
docker logs tvde_postgres 2>&1 | findstr "tvde_logging_audit"
docker logs tvde_postgres 2>&1 | findstr "duration:"
```

PostgreSQL audit records:

```powershell
docker exec tvde_postgres psql -U tvde_support -d tvde -c `
  "SELECT occurred_at, actor, operation, table_name, record_id, details FROM audit_records ORDER BY occurred_at DESC LIMIT 20;"
```

MongoDB server authentication and slow operations:

```powershell
docker logs tvde_mongodb 2>&1 | findstr "tvde_security_tests"
docker logs tvde_mongodb 2>&1 | findstr "tvde_logging_audit"
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p `
  --eval 'db.getSiblingDB("tvde_operations").system.profile.find().sort({ts:-1}).limit(20).pretty()'
```

MongoDB audit records:

```powershell
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p `
  --eval 'db.getSiblingDB("tvde_operations").audit_records.find().sort({timestamp:-1}).limit(20).pretty()'
```

In PowerShell, `findstr` is a basic filter. For a more complete incident search, combine `docker logs` with `Select-String` and an actor or timestamp.

## 8. Demonstrated Incident Timeline

The repeatable exercise performs the following sequence:

1. `tvde_app` successfully connects to PostgreSQL and MongoDB.
2. `tvde_app` commits a reversible status update to PostgreSQL `payment`.
3. The PostgreSQL trigger writes an attributable audit record.
4. `tvde_app` performs a reversible status update on one MongoDB notification.
5. The instrumented client writes an attributable MongoDB audit record using `tvde_admin`.
6. `tvde_app` attempts to delete PostgreSQL and MongoDB audit records; both operations are denied.
7. The server logs are collected and linked to the security test application names.

The security test script additionally demonstrates successful login, failed login and denied operations. Its privilege-change test creates and removes temporary PostgreSQL and MongoDB roles/users.

The following timeline was reconstructed from the server logs, the audit records and the test results of 2026-12-18. All times are UTC.

| Time | DBMS | Actor | Action | Resource | Outcome | Source |
|---|---|---|---|---|---|---|
| 21:55:42.436 | PostgreSQL | `tvde_app` | Login | `tvde` | Success | Server log |
| 21:55:42.460 | PostgreSQL | `tvde_app` | Login with a wrong password | `tvde` | Failed | Server log |
| 21:55:42.566 | PostgreSQL | `tvde_app` | `DELETE` | `payment` | Denied | Server log |
| 21:55:42.778–42.785 | PostgreSQL | `tvde_admin` | `CREATE ROLE`, `GRANT`, `REVOKE`, `DROP ROLE` | Temporary role `tvde_probe_4ba1a5cad62d`, table `rating` | Success | Server log |
| 21:55:43.489 | MongoDB | `tvde_app` | Login | `tvde_operations` | Success | Server log |
| 21:55:43.539 | MongoDB | `tvde_app` | Login with a wrong password | `tvde_operations` | Failed (code 18) | Server log |
| 21:55:43.647 | MongoDB | `tvde_app` | `delete` | `trip_events` | Denied (code 13) | Server log |
| 21:55:43.998 | MongoDB | `tvde_admin` | Create user, grant and revoke role, drop user | Temporary user | Success | `access_tests.json`, `MG-ADM-01` |
| 21:55:56.713 | PostgreSQL | `tvde_app` | `UPDATE` of `status`, `PAID` to `PENDING` | `payment/1` | Success | `audit_records`, session 79 |
| 21:55:56.892 | PostgreSQL | `tvde_app` | `DELETE` | `audit_records` | Denied | Server log |
| 21:55:56.970 | MongoDB | `tvde_app` | `UPDATE` of `status`, `READ` to `UNREAD` | `notifications/6b1d81f8d69b28f9e5a522d0` | Success | `audit_records` document, request `d1743583-f8ef-4edc-80a3-15a67afaec58` |
| 21:55:57.002 | MongoDB | `tvde_app` | `delete` | `audit_records` | Denied (code 13) | Server log; `audit_records` document, request `411529ef-eb59-4357-89fc-8a2ec35041c7` |

**Reading the timeline.** The application account tried to delete business data and audit records in both DBMSs, and every attempt was denied. Its two audited changes, one payment and one notification, were restored by the test afterwards. The server log times come from `part4_log_excerpt.txt`. The time of the MongoDB update is the `timestamp` of its `audit_records` document, written by the instrumented client immediately after the operation. The stored audit records of both DBMSs (the PostgreSQL row and the two MongoDB documents) are exported in the `audit_record` fields of `logging_audit_events.json`.

| Required action | PostgreSQL evidence | MongoDB evidence |
|---|---|---|
| Successful login | `part4_log_excerpt.txt`, `connection authorized` for `tvde_app` | `part4_log_excerpt.txt`, `Successfully authenticated` for `tvde_app` |
| Failed login | `part4_log_excerpt.txt`, `FATAL: password authentication failed`; also `PG-AUTH-02` | `part4_log_excerpt.txt`, authentication failure; also `MG-AUTH-02` |
| Denied operation | `part4_log_excerpt.txt`, permission error; result in `logging_audit_events.json` | `part4_log_excerpt.txt`, `Checking authorization failed`; result in `logging_audit_events.json` |
| Privilege change | `part4_log_excerpt.txt`, `CREATE ROLE` / `GRANT` / `REVOKE` from `tvde_admin`; `PG-ADM-01` | `MG-ADM-01` in `mongodb_access_tests.md` and `access_tests.json`; MongoDB Community does not provide native successful role-change audit records |
| Data modification | `part4_log_excerpt.txt` and `logging_audit_events.json`, actor, timestamp, payment ID and session PID | `part4_log_excerpt.txt` and `logging_audit_events.json`, actor, timestamp, notification ID and request ID |

## 9. Protection and Retention

PostgreSQL `audit_records` is owned by `tvde_owner`. `tvde_app` has no SELECT, INSERT, UPDATE or DELETE privilege on it. Trigger inserts are possible through the trigger function's security context. `tvde_support` can only read it. `tvde_backup` has no direct grant on the table, but can read it because it is a member of `pg_read_all_data`, which is needed to include the audit trail in the backups; it cannot modify it. `tvde_admin` retains all privileges and can still disable or modify the audit mechanism.

MongoDB `audit_records` is not included in `tvdeAppRole`. `tvde_app` cannot read, insert, update or delete it. `tvde_support` can read it, because the built-in `read` role covers every collection of `tvde_operations`, and `tvde_backup` can read it through the built-in `backup` role. Neither account can modify it. `tvde_admin`/`root` can tamper with or delete the collection.

Docker Compose configures the `json-file` logging driver for both containers with `max-size = 10m` and `max-file = 3`. This limits each service's Docker log files to approximately 30 MiB, rotating the oldest file when the limit is reached. The database audit data themselves remain in their database volumes.

The local retention and access policy is:

- retain the most recent three rotated Docker log files per service (size-based retention; not an exact day-based guarantee);
- retain security and audit evidence until project submission;
- copy required incident evidence into `evidence/logging_auditing/part4_log_excerpt.txt` before raw logs rotate;
- commit only filtered and sanitized `.txt` excerpts, not entire raw `.log` files;
- remove large generated logs after documenting and reproducing the incident;
- restrict the host directory and evidence repository to project members.

No passwords or authentication tokens are stored in `logging_audit_events.json`, server log evidence or MongoDB audit details.

## 10. Logging Settings During Performance Measurements

Performance measurements should use documented settings. The query-tuning section used:

- PostgreSQL `log_min_duration_statement = -1`;
- PostgreSQL `log_statement = none`;
- PostgreSQL `logging_collector = off`;
- MongoDB profiler level 0 with `slowms = 100`.

Those values differ from the Part 4 logging configuration. Measurements are therefore not repeated with logging enabled; enabling logging would add I/O overhead and would not be the same workload or environment. The final configuration uses the auditing settings of this part: PostgreSQL `log_statement = ddl` and `log_min_duration_statement = 100`, set in `docker-compose.yml`, and MongoDB profiler level 1, set by `database/mongodb/07_logging_audit.js`. The query-tuning results of Part 2 are therefore valid for the tuned settings above and must be repeated with logging disabled before being compared with new measurements.

## 11. Logging Overhead and Limitations

PostgreSQL DDL logging and 100 ms slow-query logging have low overhead for this prototype, but full statement logging may add I/O latency. Docker log rotation limits retained log storage to approximately 30 MiB per service.

MongoDB profiling level 1 only records slow operations, and `slowms = 100` balances diagnostic coverage and overhead. Server logs are local and are lost from the container if unmanaged volumes are removed. Docker stdout logs should be rotated or copied to retained evidence.

The prototype has no TLS, immutable logs or centralized alerting. In the target architecture, database and application traffic should use encrypted channels and a central platform should collect and protect logs.

MongoDB native auditing is unavailable in the Community Edition. The implemented alternative captures:

- security test results;
- login attempts in server logs;
- slow operations in profiler output;
- one attributable, reversible application data modification;
- denied modifications to audit records.

It does not capture every direct MongoDB access path or every database field modification. This limitation is not presented as complete database auditing.
