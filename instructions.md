# ADMBD 2026/2027 — Group 17

## TVDE — Local database setup (Iteration 2)

This guide allows each group member to reproduce the PostgreSQL and MongoDB environment on their own computer. Git contains the scripts, not the contents of the local Docker volumes. No shared VM or database dump is required.

## 1. Install prerequisites

- [Git](https://git-scm.com/downloads)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/macOS), or Docker Engine with Compose v2 on Linux.
- [Python](https://www.python.org/downloads/) (3.12 or 3.13 recommended, subject to compatibility with the pinned dependencies).
- [Visual Studio Code](https://code.visualstudio.com/) (optional).
- DBeaver and MongoDB Compass (optional).

On Windows, enable the WSL 2 backend in Docker Desktop and start Docker Desktop. Open PowerShell or the VS Code terminal:

```powershell
git --version
docker --version
docker compose version
docker info
python --version
```

On Linux/macOS, use `python3` if `python` is unavailable. Ensure the Docker daemon is running and your account is authorized to use it.

## 2. Clone the repository

```bash
git clone --branch main https://github.com/LadyCiaradh/ADMBD-2026-27-group17.git
cd ADMBD-2026-27-group17
git branch --show-current
git rev-parse --short HEAD
```

Use `main`, which contains the implemented database setup. The older `iteration2/schema-and-seeding` branch contains placeholders.

If you already cloned the repository, check for uncommitted changes before switching branches:

```bash
git status
git switch main
git pull --ff-only origin main
```

Do not discard local changes. Record the commit SHA when comparing experiments. Run all subsequent terminal commands from the repository root.

## 3. Configure local credentials

Only copy the template if `.env` does not already exist.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux/macOS:

```bash
cp .env.example .env
```

Open `.env` in your editor and replace every `SUBSTITUIR_...` placeholder with a strong, unique local password. The first two are the administrative passwords; the six `TVDE_*_PASSWORD` values are used by the least-privilege accounts of step 14:

```dotenv
POSTGRES_DB=tvde
POSTGRES_USER=tvde_admin
POSTGRES_PASSWORD=REPLACE_WITH_LOCAL_PASSWORD

MONGO_INITDB_ROOT_USERNAME=tvde_admin
MONGO_INITDB_ROOT_PASSWORD=REPLACE_WITH_ANOTHER_LOCAL_PASSWORD
MONGO_DATABASE=tvde_operations

TVDE_PG_APP_PASSWORD=...
TVDE_PG_SUPPORT_PASSWORD=...
TVDE_PG_BACKUP_PASSWORD=...
TVDE_MONGO_APP_PASSWORD=...
TVDE_MONGO_SUPPORT_PASSWORD=...
TVDE_MONGO_BACKUP_PASSWORD=...
```

To generate a random password: `python -c "import secrets; print(secrets.token_urlsafe(18))"`.

Keep the database and username values unchanged. Use long random alphanumeric passwords to avoid interpolation or escaping issues. Never commit or share `.env`.

```bash
git check-ignore .env
git ls-files -- .env
```

The first command should print `.env`; the second should print nothing.

## 4. Start the databases

```bash
docker compose config --quiet
docker compose pull
docker compose up -d
docker compose ps
```

| Service | Container | Image | Host address | Database |
|---|---|---|---|---|
| postgres | tvde_postgres | postgres:17 | 127.0.0.1:5432 | tvde |
| mongodb | tvde_mongodb | mongo:8.0 | 127.0.0.1:27017 | tvde_operations |

Each team member has independent local databases and named persistent volumes. The ports are bound to loopback.

Check PostgreSQL readiness and MongoDB authentication:

```bash
docker exec tvde_postgres pg_isready -U tvde_admin -d tvde
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --eval "db.adminCommand({ping:1})" -p
```

Enter your MongoDB password when prompted. PostgreSQL should accept connections and MongoDB should report `ok: 1`. If either fails, inspect the logs before continuing.

## 5. Install the PostgreSQL schema

**First installation only.** Docker Compose does not automatically execute the schema scripts. Run each command in order and stop if any fails. These commands work in PowerShell and Bash.

```bash
docker cp database/postgresql/01_schema.sql tvde_postgres:/tmp/01_schema.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/01_schema.sql

docker cp database/postgresql/02_constraints.sql tvde_postgres:/tmp/02_constraints.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/02_constraints.sql
```

Both scripts should finish with `COMMIT`. Verify:

```bash
docker exec tvde_postgres psql -U tvde_admin -d tvde -c '\dt'
docker exec tvde_postgres psql -U tvde_admin -d tvde -c '\df public.*'
```

Expected tables: `passenger`, `driver`, `vehicle`, `driver_vehicle`, `trip`, `payment`, `rating`.

## 6. Install the MongoDB schema

**First installation only.** Enter your MongoDB password when requested.

```bash
docker cp database/mongodb/01_collections.js tvde_mongodb:/tmp/01_collections.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/01_collections.js -p

docker cp database/mongodb/02_validation.js tvde_mongodb:/tmp/02_validation.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/02_validation.js -p
```

The first script creates the collections; the second adds geographic and notification validation rules. Do not rerun these scripts on an initialized database.

```bash
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p
```

Inside mongosh:

```javascript
use tvde_operations
show collections
db.getCollectionInfos({name: "driver_locations"})
exit
```

Expected collections: `driver_locations`, `trip_events`, `notifications`.

## 7. Create the Python environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is blocked, use a session-only policy and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Alternatively, use `.\.venv\Scripts\python.exe` instead of `python` in subsequent commands.

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Verify dependencies and connections:

```bash
python -c "import faker, psycopg, pymongo, dotenv; print('Dependencies OK')"
python -c "from scripts.seed_config import get_postgres_connection; c=get_postgres_connection(); print('PostgreSQL OK'); c.close()"
python -c "from scripts.seed_config import get_mongo_client; c=get_mongo_client(); print(c.admin.command('ping')); c.close()"
```

Use the pinned requirements. If installation fails, record the error and coordinate with the group before modifying `requirements.txt`.

## 8. Generate synthetic data

Choose **one** profile on an empty, initialized database:

| Profile | Passengers | Drivers | Vehicles | Trips | Driver locations |
|---|---:|---:|---:|---:|---:|
| minimum | 2,000 | 300 | 300 | 10,000 | 40,000 |
| recommended | 10,000 | 1,000 | 1,000 | 50,000 | 200,000 |
| extended | 50,000 | 5,000 | 5,000 | 250,000 | 1,000,000 |

Payments, ratings, events and notifications are derived from trips. Use `minimum` for a quick first functional installation. Use `recommended` to reproduce the stored evidence of Sections 9–13 of the report (query tuning, security, logging, backup and drill). All members comparing performance should use the same profile and commit.

```bash
python scripts/seed_all.py --profile minimum
```

Alternatively, for the larger dataset used in the stored evidence:

```bash
python scripts/seed_all.py --profile recommended
```

Do not execute both commands on the same populated database. The script runs PostgreSQL first and MongoDB second. It refuses to overwrite existing data. The seed and reference date are defined in `scripts/seed_config.py`. Generated IDs may vary with database history.

If PostgreSQL completed successfully but MongoDB failed before inserting any documents, resolve the error and run only:

```bash
python scripts/seed_mongodb.py --profile minimum   # or --profile recommended
```

Use the original profile. If MongoDB contains partially inserted documents, stop and inspect or restore the local dataset before retrying.

## 9. Apply the query tuning indexes

**First installation only, after seeding.** These secondary indexes are part of the final schema (Part 2 — Query Testing and Server Tuning). The schema scripts in steps 5 and 6 only create primary keys and UNIQUE constraints; without this step, trip, notification and location lookups scan the full table or collection. Enter your MongoDB password when requested.

```bash
docker cp database/postgresql/06_indexes.sql tvde_postgres:/tmp/06_indexes.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/06_indexes.sql

docker cp database/mongodb/05_indexes.js tvde_mongodb:/tmp/05_indexes.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/05_indexes.js -p
```

The PostgreSQL script should finish with `COMMIT` and list five indexes (`idx_trip_passenger_requested`, `idx_trip_driver_requested`, `idx_trip_completed_at`, `idx_trip_requested_queue`, `idx_driver_vehicle_lookup`). The MongoDB script lists four indexes besides `_id_` (`idx_trip_timeline`, `idx_recipient_inbox`, `idx_driver_latest`, `idx_available_time_location`). Both scripts can safely be run again; existing indexes are kept.

## 10. Verify and validate the dataset

```bash
python scripts/validate_data.py
```

Expected: `Overall result: PASSED`, exit code 0. Run without concurrent writers.

Check PostgreSQL:

```bash
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "SELECT COUNT(*) FROM trip;"
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "SELECT status, COUNT(*) FROM trip GROUP BY status ORDER BY status;"
```

Check MongoDB:

```bash
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p
```

Inside mongosh:

```javascript
use tvde_operations
db.driver_locations.countDocuments({})
db.trip_events.countDocuments({})
db.notifications.countDocuments({})
exit
```

For `minimum`, expect 10,000 trips and 40,000 driver locations. For `recommended`, expect 50,000 trips and 200,000 driver locations.

## 11. Optional integrity tests

Execute on your local test database, not during performance measurements or concurrent workloads.

```bash
docker cp database/postgresql/03_validation.sql tvde_postgres:/tmp/03_validation.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/03_validation.sql

docker cp database/postgresql/04_negative_tests.sql tvde_postgres:/tmp/04_negative_tests.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/04_negative_tests.sql

docker cp database/mongodb/03_negative_tests.js tvde_mongodb:/tmp/03_negative_tests.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/03_negative_tests.js -p

python scripts/validate_data.py --negative-test
```

Check each PASS/FAIL line. PostgreSQL negative tests roll back changes, but identity sequences may advance. The cross-database test intentionally inserts a temporary orphan reference, detects it and removes it. An intermediate FAIL is expected; the final overall result should be PASSED.

## 12. Collect baseline statistics

Use the same profile used for seeding:

```bash
python scripts/database_stats.py --profile minimum
```

This reports actual counts, table/collection storage and index sizes and exports statistics to `evidence/schema_and_seeding/`. It does not generate data. Use `--profile recommended` if that was your selected profile. Preserve existing baseline evidence before running again; the exported files use fixed names.

## 13. Query testing and tuning (Part 2, optional)

Run the representative operations with their correctness checks. Every write is rolled back or reverted, so the dataset is not changed:

```bash
docker cp database/postgresql/05_operations.sql tvde_postgres:/tmp/05_operations.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/05_operations.sql

docker cp database/mongodb/04_operations.js tvde_mongodb:/tmp/04_operations.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/04_operations.js -p
```

Every `correctness` line should show `PASS`.

To reproduce the performance measurements, use the `recommended` profile and no concurrent workload. The `baseline` phase requires the Part 2 indexes to be **absent**, so drop them first and re-create them afterwards:

```bash
docker cp database/postgresql/07_drop_indexes.sql tvde_postgres:/tmp/07_drop_indexes.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/07_drop_indexes.sql
docker cp database/mongodb/06_drop_indexes.js tvde_mongodb:/tmp/06_drop_indexes.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/06_drop_indexes.js -p

python scripts/benchmark.py --phase baseline

# re-create the indexes exactly as in step 9, then:
python scripts/benchmark.py --phase sizes
python scripts/benchmark.py --phase indexed
python scripts/benchmark.py --phase settings
python scripts/benchmark.py --report
```

Each phase takes about 2–4 minutes. Run `sizes` immediately after creating the indexes, before any other phase: benchmark writes leave reusable free space inside index files, which would overstate their size. Results are written to `evidence/query_tuning/` and overwrite the previous run; preserve existing evidence first. The `settings` phase changes server parameters temporarily and restores them before exiting. Always finish with the indexes created (step 9). Details: [Query Testing and Server Tuning](docs/iteration2/02_query_testing_and_tuning.md).

## 14. Security and access management

Creates the least-privilege accounts (`tvde_app`, `tvde_support`, `tvde_backup`) in both DBMSs and runs the allowed/denied access tests. Run it after steps 5, 6 and 8 (and again after any reset). Details and the permissions matrix: [Security and Access Management](docs/iteration2/03_security_and_access_management.md).

**Existing installations only.** `docker-compose.yml` now mounts `config/postgresql/pg_hba.conf`, which requires a password for every PostgreSQL account inside the container (except `tvde_admin` through `docker exec`). Recreate the PostgreSQL container once; the data volume is kept:

```bash
git pull --ff-only origin main
docker compose up -d
docker exec tvde_postgres psql -U tvde_admin -d tvde -Atc "SHOW hba_file"
```

The last command should print `/etc/postgresql/pg_hba.conf`.

Then add the six `TVDE_*_PASSWORD` variables of `.env.example` to your `.env` (step 3) and run:

```bash
python scripts/security_setup.py
python scripts/security_tests.py
```

`security_setup.py` applies `database/postgresql/08_security_roles.sql`, sets the passwords from `.env` and creates the MongoDB role and users. It is idempotent: rerun it to re-apply the privileges or to rotate passwords after changing `.env`. `security_tests.py` logs in with each account, prints one PASS/FAIL line per test (all should be PASS) and writes the evidence to `evidence/security/`. Allowed writes are rolled back or removed afterwards. Use `--no-evidence` to run without overwriting the stored evidence.

Seeding, validation and benchmark scripts keep using the administrative accounts. Applications and GUI clients that only read or write data should use `tvde_app` (PostgreSQL database `tvde`; MongoDB authentication database `tvde_operations`).

## 15. Logging and auditing

Recreate both containers after changing `docker-compose.yml`, while keeping the data volumes. This applies PostgreSQL logging and Docker log rotation:

```bash
docker compose up -d --force-recreate postgres mongodb
docker compose ps
```

Apply the PostgreSQL audit objects after the security roles exist:

```bash
docker cp database/postgresql/09_logging_audit.sql tvde_postgres:/tmp/09_logging_audit.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/09_logging_audit.sql
```

Configure the MongoDB audit collection and profiler:

```bash
docker cp database/mongodb/07_logging_audit.js tvde_mongodb:/tmp/07_logging_audit.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/07_logging_audit.js -p
```

Generate repeatable evidence:

```bash
python scripts/security_tests.py --no-evidence
python scripts/logging_audit.py
```

The result is written to `evidence/logging_auditing/`, with server logs and an audit-event table. PostgreSQL data modification auditing is implemented by a trigger. MongoDB uses an instrumented audit client and a protected `audit_records` collection because MongoDB Community Edition does not provide native enterprise auditing.

Details, search commands, retention and limitations: [Logging and Auditing](docs/iteration2/04_logging_and_auditing.md).

## 16. Backup and recovery

Run after step 14 (the `tvde_backup` accounts must exist) and with no other workload. The script backs up MongoDB and PostgreSQL with `tvde_backup`, restores both into separate test databases (`tvde_restore_test`, `tvde_operations_restore_test`) with `tvde_admin`, and checks the restored data. The main databases are never changed.

```bash
python scripts/backup_restore.py all
```

Expected: `Overall result: PASSED`, exit code 0. The steps can also be run one by one:

```bash
python scripts/backup_restore.py backup
python scripts/backup_restore.py restore    # latest backup, or --backup-id <id>
python scripts/backup_restore.py validate
python scripts/backup_restore.py list
python scripts/backup_restore.py prune --keep 7
```

Backup files go to `backups/<backup_id>/` (ignored by Git; they contain data). Results are written to `evidence/backup_recovery/` (`backup_restore_results.md`, `.json` and `backup_history.csv`). Details, RTO/RPO comparison and limitations: [Backup and Recovery](docs/iteration2/05_backup_and_recovery.md).

To remove the test databases afterwards:

```bash
docker exec tvde_postgres psql -U tvde_admin -d postgres -c 'DROP DATABASE IF EXISTS "tvde_restore_test" WITH (FORCE)'
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p --eval 'db.getSiblingDB("tvde_operations_restore_test").dropDatabase()'
```

## 17. Incident response drill (controlled data loss)

Needs a backup from step 16 and the audit objects from step 15. The drill restores the backup into disposable databases (`tvde_drill`, `tvde_operations_drill`), deletes the last month of payments and the related trip events, detects the deletion through the audit trail, recovers the lost data from the backup and validates it. The disposable databases are dropped at the end.

```bash
python scripts/recovery_drill.py            # add --keep to inspect the drill databases
```

Expected: `Drill result: PASSED`. The 3 trip events written after the backup are reported as lost on purpose: they show the RPO gap. Evidence: `evidence/incident_response/`. The incident response plan (four scenarios, roles, evidence collection) is in [Incident Response Plan](docs/iteration2/06_incident_response_plan.md).

## 18. Connect using graphical clients (optional)

| Setting | DBeaver (PostgreSQL) | MongoDB Compass |
|---|---|---|
| Host | 127.0.0.1 | 127.0.0.1 |
| Port | 5432 | 27017 |
| Database | tvde | tvde_operations |
| Username | tvde_admin | tvde_admin |
| Password | Local PostgreSQL password | Local MongoDB password |
| Authentication database | Not applicable | admin |

Administrator credentials are for local setup and maintenance. For day-to-day data access use the least-privilege accounts of step 14: `tvde_app` or `tvde_support` (MongoDB authentication database: `tvde_operations`).

## 19. Stop and restart without losing data

```bash
docker compose stop
docker compose start
```

Alternatively, `docker compose down` removes containers and networks but preserves named volumes by default. To recreate containers and reuse the data:

```bash
docker compose down
docker compose up -d
```

Do not repeat schema installation or seeding when resuming an existing environment.

## 20. Reset the local environment (only when necessary)

> **WARNING:** The following command permanently removes the local Compose database volumes and all their contents, including changes made for other experiments. Back up any data you need and confirm the correct project before proceeding. Never run this on a shared or production environment.

```bash
docker compose down -v
docker compose up -d
```

After both services are ready, repeat steps 5, 6, 8, 9, 10 and 14, reusing your Python environment and local credentials. This also allows switching profiles after backing up the old dataset.

## 21. Troubleshooting

| Problem | Action |
|---|---|
| Docker daemon unavailable | Start Docker Desktop or the Docker service. |
| Port 5432 or 27017 already in use | Identify and stop the conflicting service if safe. If changing ports, also update `scripts/seed_config.py` and client settings. |
| Container name already in use | Inspect `docker ps -a`; do not remove another project's container without checking ownership and data. |
| Authentication failed | Check `.env` and the password used to initialize the existing volume. Changing `.env` does not reset existing users. |
| `fe_sendauth: no password supplied` in `docker exec psql` | Expected for every account except `tvde_admin` (step 14). Use `-h 127.0.0.1 -W` to type the password, or connect as `tvde_admin`. |
| `permission denied` with `tvde_app` | Expected for operations outside the permissions matrix. Use `tvde_admin` for DDL and maintenance. |
| Relation or collection already exists | Inspect existing objects instead of rerunning schema scripts blindly. |
| Table or collection is not empty | Validate existing data or perform an intentional backed-up reset. |
| Missing Python module | Activate `.venv` and install `requirements.txt`. |
| Script missing or empty | Check that you are on `main` and that the pull succeeded. |

```bash
docker compose ps
docker compose logs --tail=100 postgres
docker compose logs --tail=100 mongodb
git status
git branch --show-current
```

Do not share logs containing credentials.

## 22. Team workflow

Create a separate branch for your own administration tasks from the agreed baseline commit. Keep credentials, virtual environments and backups out of Git. Do not overwrite another member's evidence or change shared schema scripts without coordination.

```bash
git switch -c feature/my-task
git status
```

### Final checklist

- [ ] Both database containers are running.
- [ ] Seven PostgreSQL tables exist.
- [ ] Three MongoDB collections exist.
- [ ] Python dependencies and connections work.
- [ ] The chosen dataset profile is populated.
- [ ] Query tuning indexes are applied (5 in PostgreSQL, 4 in MongoDB).
- [ ] Data validation passes.
- [ ] Baseline statistics are recorded.
- [ ] Security accounts are created and `security_tests.py` reports all tests as PASS.
- [ ] Logging and auditing are configured and `logging_audit.py` generates the evidence.
- [ ] `backup_restore.py all` reports `Overall result: PASSED`.
- [ ] `recovery_drill.py` reports `Drill result: PASSED`.

## Project documentation

- [Repository](https://github.com/LadyCiaradh/ADMBD-2026-27-group17)
- [Iteration 1 documentation](docs/iteration1/README.md)
- [Schema Implementation and Data Seeding](docs/iteration2/01_schema_and_seeding.md)
- [Query Testing and Server Tuning](docs/iteration2/02_query_testing_and_tuning.md)
- [Security and Access Management](docs/iteration2/03_security_and_access_management.md)
- [Logging and Auditing](docs/iteration2/04_logging_and_auditing.md)
- [Backup and Recovery](docs/iteration2/05_backup_and_recovery.md)
- [Incident Response Plan](docs/iteration2/06_incident_response_plan.md)

The instructions were reviewed against the repository scripts; an independent clean installation should be used to confirm the complete setup on each platform.
