# Security and Access Management

**ADMBD 2026/2027 – Group 17**

**Ride-Hailing Platform (TVDE) – Iteration 2**

## 1. Scope and Artefacts

This section documents how authentication and access control were configured in PostgreSQL and MongoDB following the principle of least privilege. It covers the separation between administrative and application access, the permissions matrix of each DBMS and the tests that show permitted operations succeeding and prohibited operations being rejected. It also describes credential handling, network exposure and the limitations of the local environment.

| Artefact | Purpose |
|---|---|
| `database/postgresql/08_security_roles.sql` | PostgreSQL roles, ownership, `REVOKE` from `PUBLIC` and grants (no passwords) |
| `config/postgresql/pg_hba.conf`, `pg_ident.conf` | PostgreSQL client authentication rules, mounted by `docker-compose.yml` |
| `scripts/security_setup.py` | Applies the SQL file, sets the PostgreSQL passwords and creates the MongoDB role and users |
| `scripts/security_tests.py` | Logs in with every account and runs the allowed/denied tests; writes the evidence |
| `.env.example` | Configuration template with placeholders for all accounts (no secrets) |
| `evidence/security/` | Test results (`*_access_tests.md`, `access_tests.json`) and catalog dumps of roles and privileges |

Execution instructions are in `instructions.md`, step 14.

## 2. Authentication

**PostgreSQL 17.** All passwords are stored as SCRAM-SHA-256 verifiers (`password_encryption = scram-sha-256`), and every remote connection must authenticate with SCRAM-SHA-256.

The official `postgres:17` image generates a `pg_hba.conf` that **trusts every connection made inside the container**: the Unix socket and `127.0.0.1` accept any role without a password. Only connections arriving through the Docker network require a password. With the original file, any role could log in through `docker exec` without credentials. The project now mounts its own `config/postgresql/pg_hba.conf` (activated with `-c hba_file=...`). Its rules are:

| Rule | Connection | Accounts | Method |
|---|---|---|---|
| 1 | Unix socket | `tvde_admin` only | `peer`, mapped from the container OS users `root`/`postgres` (`pg_ident.conf`) |
| 2 | Unix socket | all other accounts | `scram-sha-256` |
| 3 | TCP, replication | all | `reject` (replication is not used) |
| 4 | TCP | all | `scram-sha-256` |

Rule 1 keeps the existing maintenance commands (`docker exec tvde_postgres psql -U tvde_admin ...`) working. This does not widen access, because anyone who can run `docker exec` already controls the host and the data volume. The effective rules are recorded in `evidence/security/postgresql_roles_and_privileges.txt` (view `pg_hba_file_rules`).

**MongoDB 8.0.** Because the root user is created through `MONGO_INITDB_ROOT_*`, the image starts `mongod --auth` (`security.authorization: enabled`). After that user exists, the localhost exception no longer applies. Users are created with the SCRAM-SHA-256 mechanism only. Application and support users are defined in the `tvde_operations` database, so they must authenticate with `authSource=tvde_operations`; the backup user is defined in `admin`.

## 3. Accounts and Roles

Administrative access and application access are separated. Each login account inherits its privileges from a group role (PostgreSQL) or a role (MongoDB), so privileges are managed per function and not per user.

| Account | Type | PostgreSQL | MongoDB | Used by |
|---|---|---|---|---|
| `tvde_admin` | Administrative | Superuser (created by the image) | `root` on `admin` | Installation, DDL, seeding, tuning, user management, restores |
| `tvde_app` | Application | Login, member of `tvde_app_rw` | Custom role `tvdeAppRole` | Application scripts (stand-in for the proposed Django backend) |
| `tvde_support` | Read-only | Login, member of `tvde_support_ro`, read-only sessions | Built-in `read` on `tvde_operations` | Support operator and reporting (UC20, UC21) |
| `tvde_backup` | Backup | Login, member of `pg_read_all_data`, read-only sessions | Built-in `backup` on `admin` | `pg_dump` / `mongodump` (Part 5) |
| `tvde_owner` | Object owner | `NOLOGIN`, owns all tables, sequences and functions | – | Nobody logs in as owner |
| `tvde_app_rw`, `tvde_support_ro` | Group roles | `NOLOGIN` | – | Hold the privileges |

Design decisions:

- **Object owner different from the superuser.** All objects in `public` are owned by `tvde_owner` (`NOLOGIN`). Owner-only operations (`DROP`, `ALTER`, `TRUNCATE` without privilege, `GRANT`) therefore cannot be used by any login account other than `tvde_admin`.
- **No privileges through `PUBLIC`.** By default every PostgreSQL role can connect to any database, use the `public` schema and execute any function. The script revokes these privileges and grants `CONNECT`/`USAGE` explicitly. `ALTER DEFAULT PRIVILEGES` applies the same policy to objects created in the future.
- **No account other than `tvde_admin` has `CREATEROLE`, `CREATEDB`, `REPLICATION` or `BYPASSRLS`.**
- **Session limits.** Connection limits (20 for the application, 5 for support, 2 for backup) and `statement_timeout` for the application and support accounts. `default_transaction_read_only = on` is set for the support and backup accounts as a second barrier.
- **No deletes by the application.** The domain never deletes business records: accounts and vehicles are suspended, trips are cancelled and payments are refunded. `DELETE` and `TRUNCATE` are therefore not granted. Payment amounts and ratings are immutable after creation, and trip events in MongoDB are append-only.
- **The restore role is not granted to the backup account.** A stolen backup credential can read data but cannot overwrite it. Restores are performed by `tvde_admin`.

The application actors of Iteration 1 (passenger, driver, administrator and support operator) are users of the application, not database accounts. In the target architecture, passengers, drivers and platform administrators act through the application backend (Django, proposed in Iteration 1 but not implemented); in this prototype its role is played by the scripts, which use `tvde_app`. Their authorization (for example, a passenger can only see their own trips) is enforced by the application. Support operators who query the data directly use `tvde_support`.

## 4. Permissions Matrix

### 4.1 PostgreSQL (database `tvde`, schema `public`)

S = SELECT, I = INSERT, U = UPDATE, D = DELETE, T = TRUNCATE, X = EXECUTE, – = denied.

| Object / operation | `tvde_admin` | `tvde_app` | `tvde_support` | `tvde_backup` |
|---|---|---|---|---|
| `passenger`, `driver`, `vehicle`, `driver_vehicle` | All | S I U | S | S |
| `trip` | All | S I U | S | S |
| `payment` | All | S I, U only on `status`, `provider_reference`, `paid_at` | S | S |
| `rating` | All | S I | S | S |
| `audit_records` (written only by the trigger on `payment`) | All | – | S | S (through `pg_read_all_data`) |
| DELETE / TRUNCATE on any table | Yes | – | – | – |
| `assign_trip(bigint, bigint, bigint)` | X | X | – | – |
| Trigger functions | Owner | Fired automatically, not callable | – | – |
| CREATE / ALTER / DROP objects | Yes | – | – | – |
| CREATE ROLE, GRANT, REVOKE | Yes | – | – | – |
| Change server settings (`ALTER SYSTEM`, `log_*`) | Yes | – | – | – |
| Read `pg_authid` (password verifiers) | Yes | – | – | – |
| Session mode | Read write | Read write | Read only | Read only |
| Max. connections | Unlimited | 20 | 5 | 2 |

### 4.2 MongoDB (database `tvde_operations`)

| Collection / operation | `tvde_admin` (`root`) | `tvde_app` (`tvdeAppRole`) | `tvde_support` (`read`) | `tvde_backup` (`backup`) |
|---|---|---|---|---|
| `driver_locations` | All | find, insert, update | find | find |
| `trip_events` | All | find, insert (append-only) | find | find |
| `notifications` | All | find, insert, update | find | find |
| Remove documents | Yes | – | – | – |
| `audit_records` (written by the instrumented administrator client) | All | – | find | find |
| Any other collection | Yes | – | find | find |
| createIndex, drop, collMod | Yes | – | – | – |
| createUser, grantRolesToUser | Yes | – | – | – |
| Server log, `system.users` | Yes | – | – | – |
| Restore (`mongorestore`) | Yes | – | – | – |

The exact privileges stored by the servers are in `evidence/security/postgresql_roles_and_privileges.txt` and `evidence/security/mongodb_users_and_roles.txt`.

## 5. Demonstration of Permitted and Denied Operations

`scripts/security_tests.py` opens a real authenticated connection with each account; it does not use `SET ROLE`. For every test it records the expected and observed outcome, the error code and the server message. Allowed writes are rolled back (PostgreSQL) or removed by the administrator (MongoDB), so the dataset is not changed. Every connection uses the application name `tvde_security_tests` and every test is timestamped in UTC. This lets the same actions be found in the logs and audit records of Part 4.

**Result of the stored run: 46/46 tests PASS** (27 PostgreSQL, 19 MongoDB). Full tables: [`postgresql_access_tests.md`](../../evidence/security/postgresql_access_tests.md) and [`mongodb_access_tests.md`](../../evidence/security/mongodb_access_tests.md).

Representative results:

| Test | DBMS | Account | Operation | Expected | Observed |
|---|---|---|---|---|---|
| PG-AUTH-01 | PostgreSQL | `tvde_app` | Login with the correct password | Allowed | Connected |
| PG-AUTH-02 | PostgreSQL | `tvde_app` | Login with a wrong password | Denied | `28P01` password authentication failed |
| PG-APP-02 | PostgreSQL | `tvde_app` | `INSERT INTO passenger ...` | Allowed | 1 row (rolled back) |
| PG-APP-03 | PostgreSQL | `tvde_app` | `UPDATE payment SET status ...` | Allowed | 1 row (rolled back) |
| PG-APP-D1 | PostgreSQL | `tvde_app` | `DELETE FROM payment ...` | Denied | `42501` permission denied for table payment |
| PG-APP-D2 | PostgreSQL | `tvde_app` | `UPDATE payment SET amount ...` | Denied | `42501` (column-level privilege) |
| PG-APP-D5 | PostgreSQL | `tvde_app` | `DROP TABLE rating` | Denied | `42501` must be owner of table rating |
| PG-APP-D9 | PostgreSQL | `tvde_app` | `SET log_statement = 'none'` | Denied | `42501` permission denied to set parameter |
| PG-SUP-D2 | PostgreSQL | `tvde_support` | `UPDATE trip` after `SET TRANSACTION READ WRITE` | Denied | `42501` permission denied for table trip |
| PG-NET-01 | PostgreSQL | `tvde_app` | `docker exec ... psql -U tvde_app` without a password | Denied | `fe_sendauth: no password supplied` |
| MG-AUTH-02 | MongoDB | `tvde_app` | Login with a wrong password | Denied | code 18 Authentication failed |
| MG-APP-02 | MongoDB | `tvde_app` | `trip_events.insertOne(...)` | Allowed | Inserted (removed by admin) |
| MG-APP-D1 | MongoDB | `tvde_app` | `trip_events.deleteMany(...)` | Denied | code 13 not authorized |
| MG-APP-D3 | MongoDB | `tvde_app` | `notifications.drop()` | Denied | code 13 not authorized |
| MG-APP-D5 | MongoDB | `tvde_app` | Insert into `audit_records` | Denied | code 13 not authorized |
| MG-SUP-D1 | MongoDB | `tvde_support` | `notifications.insertOne(...)` | Denied | code 13 not authorized |
| MG-BKP-D1 | MongoDB | `tvde_backup` | `notifications.insertOne(...)` | Denied | code 13 not authorized |

The tests also confirm that the backup accounts are sufficient for their purpose: `pg_dump -U tvde_backup` and `mongodump -u tvde_backup` completed successfully on the same environment (section 8).

PG-ADM-01 and MG-ADM-01 show that the administrative account can still create a role or user, grant and revoke a privilege and drop it. These are the privilege-change events required by Part 4.

## 6. Credential Handling

- **No secrets in the repository.** All passwords are read from the local `.env` file, which is excluded by `.gitignore`. `.env.example` is the configuration template and contains only `SUBSTITUIR_...` placeholders. `security_setup.py` refuses placeholders and passwords shorter than 12 characters.
- **Separate credential per account and per DBMS** (8 passwords). A leaked application password does not give access to the administrator, backup or the other DBMS.
- **Hashed storage.** Both DBMSs store only SCRAM-SHA-256 verifiers, and the client never sends the password in clear text during authentication.
- **Passwords never appear in scripts or logs.** `08_security_roles.sql` creates the login roles without a password. `security_setup.py` sets it with `ALTER ROLE ... PASSWORD` inside a transaction with `SET LOCAL log_statement = 'none'`, so the statement is not written to the server log even when statement logging is enabled for Part 4. MongoDB users are created through the driver, so no password is passed on a command line or kept in the shell history. The evidence files exclude password verifiers and credentials (`rolpassword`, `showCredentials`).
- **Rotation.** Change the value in `.env` and run `python scripts/security_setup.py` again. The script is idempotent and updates the existing users. In a credential-compromise incident (Part 6), the administrator can additionally block an account immediately with `ALTER ROLE tvde_app NOLOGIN` (PostgreSQL) or `revokeRolesFromUser` / `dropUser` (MongoDB).
- **Interactive tools** (`mongosh -p`, `psql -W`) prompt for the password instead of receiving it as an argument, as documented in `instructions.md`.

## 7. Network Exposure

- Both containers publish their ports **only on the host loopback** (`127.0.0.1:5432`, `127.0.0.1:27017`). They are not reachable from other machines on the network.
- Inside the Docker network, PostgreSQL listens on all interfaces (`listen_addresses = '*'`) and MongoDB uses `--bind_ip_all`, as configured by the official images. This is required for the port mapping, and every connection still has to authenticate.
- PostgreSQL rejects replication connections.
- **TLS is not enabled.** Traffic between the scripts and the databases is unencrypted, but it never leaves the host loopback and the Docker bridge (see section 8).

## 8. Limitations and Differences from the Target Architecture

- **No TLS.** It was not configured because no certificate infrastructure exists in the local prototype and traffic stays on the host. One consequence is that `ALTER ROLE ... PASSWORD` sends the new password to the server in clear text over that local connection. The target architecture (Iteration 1, section 4.6.5) requires encrypted database connections. Azure Database for PostgreSQL and Azure Cosmos DB for MongoDB enforce TLS by default.
- **Administrative accounts are all-powerful.** `tvde_admin` is a PostgreSQL superuser and a MongoDB `root`, as created by the images. It can bypass every control described here, including disabling logging. In production, administration would be split into several personal accounts with narrower roles (for example `userAdmin` and `dbAdmin` in MongoDB, or `CREATEROLE` without superuser in PostgreSQL), with the credentials kept in a secret manager such as Azure Key Vault.
- **Access to Docker means access to everything.** Any user who can run `docker exec` or read the Docker volumes can read the data files and log in as `tvde_admin` (peer rule). The host account is therefore part of the trusted computing base.
- **`tvde_admin` in MongoDB also has a SCRAM-SHA-1 credential**, because the image creates it with both mechanisms. The accounts created by the project use SCRAM-SHA-256 only.
- **One application account for all application actors.** Row-level separation between passengers or drivers is the responsibility of the application. PostgreSQL row level security was not used, because the application connects with a single account.
- **No source-address restrictions.** All host connections arrive from the Docker bridge gateway, so restricting `pg_hba.conf` or MongoDB `authenticationRestrictions` by IP address would not distinguish clients.
- **Re-run after schema changes.** If the schema is recreated, `security_setup.py` must be run again to transfer ownership and re-apply the grants. Default privileges cover new tables for the support role only. New application tables must be granted explicitly, which is intentional.
- **Test environment.** The stored evidence (run `b06a63751e2d`) was generated on 2026-12-13 at 00:18 UTC on a Windows 11 host with Docker Desktop, using the project images (`postgres:17`, PostgreSQL 17.12, and `mongo:8.0`, MongoDB 8.0.40), the schema scripts, the Part 2 indexes and the `recommended` dataset profile (50,000 trips, 10,000 passengers, 200,000 driver locations). The results apply to this single-host prototype, not to a managed cloud deployment. Each member can regenerate them locally with `python scripts/security_tests.py`.

## 9. Relation to Logging and Auditing (Part 4) and Recovery (Parts 5 and 6)

- The account names in section 3 are the identities that appear in the logs and audit records. The tests use the application name `tvde_security_tests` and UTC timestamps, so each action can be traced. With logging enabled, running `security_tests.py` produces a successful login, a failed login, denied operations and privilege changes in both DBMSs.
- `tvde_app` cannot change logging parameters (PG-APP-D9), read the MongoDB server log (MG-APP-D7) or write to collections outside its role (MG-APP-D5). Any audit table or collection created in Part 4 is therefore inaccessible to the application account by default, unless it is granted explicitly.
- `tvde_backup` is the account intended for the backups of Part 5. The credential-compromise scenario of Part 6 can reuse the rotation and blocking procedure of section 6.

## 10. Changes from Iteration 1

Iteration 1 (section 4.6.5) required least privilege, separate administrative and application accounts, no credentials in the source code or the repository, databases that are not publicly exposed, and encrypted connections where applicable. All of these were implemented except encryption in transit, which is documented as a limitation of the local prototype (section 8). Two changes were added that were not planned: a dedicated backup account, and a replacement for the default `pg_hba.conf` of the PostgreSQL image after its local `trust` rules were found during the implementation.
