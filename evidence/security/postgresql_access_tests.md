# PostgreSQL access control tests

- Run id: `4ba1a5cad62d`
- Generated at (UTC): 2026-12-18T21:55:44.275+00:00
- Server version: 17.12 (Debian 17.12-1.pgdg13+1)
- Client application name: `tvde_security_tests`
- Result: 27/27 PASS

| Test | Account | Description | Expected | Outcome | Code | Server message | Time (UTC) | Result |
|---|---|---|---|---|---|---|---|---|
| PG-AUTH-01 | tvde_app | Login with the correct password | ALLOW | ALLOW |  | connected as tvde_app | 21:55:42.444 | PASS |
| PG-AUTH-02 | tvde_app | Login with a wrong password | DENY | DENY | 28P01 | connection failed: connection to server at "127.0.0.1", port 5432 failed: FATAL:  password authentication failed for user "tvde_app" | 21:55:42.463 | PASS |
| PG-AUTH-03 | tvde_owner | Login as the NOLOGIN object owner role | DENY | DENY | 28P01 | connection failed: connection to server at "127.0.0.1", port 5432 failed: FATAL:  password authentication failed for user "tvde_owner" | 21:55:42.482 | PASS |
| PG-APP-01 | tvde_app | Read trips | ALLOW | ALLOW |  | returned (50000,) | 21:55:42.526 | PASS |
| PG-APP-02 | tvde_app | Register a passenger | ALLOW | ALLOW |  | 1 row(s) affected (rolled back) | 21:55:42.538 | PASS |
| PG-APP-03 | tvde_app | Update the state of a payment | ALLOW | ALLOW |  | 1 row(s) affected (rolled back) | 21:55:42.559 | PASS |
| PG-APP-04 | tvde_app | Execute assign_trip() | ALLOW | ALLOW |  | returned (False,) | 21:55:42.566 | PASS |
| PG-APP-D1 | tvde_app | Delete a payment | DENY | DENY | 42501 | permission denied for table payment | 21:55:42.570 | PASS |
| PG-APP-D2 | tvde_app | Change the amount of a payment | DENY | DENY | 42501 | permission denied for table payment | 21:55:42.573 | PASS |
| PG-APP-D3 | tvde_app | Change a submitted rating | DENY | DENY | 42501 | permission denied for table rating | 21:55:42.578 | PASS |
| PG-APP-D4 | tvde_app | Truncate the trip table | DENY | DENY | 42501 | permission denied for table trip | 21:55:42.581 | PASS |
| PG-APP-D5 | tvde_app | Drop a table | DENY | DENY | 42501 | must be owner of table rating | 21:55:42.584 | PASS |
| PG-APP-D6 | tvde_app | Create a table | DENY | DENY | 42501 | permission denied for schema public | 21:55:42.587 | PASS |
| PG-APP-D7 | tvde_app | Create a role | DENY | DENY | 42501 | permission denied to create role | 21:55:42.590 | PASS |
| PG-APP-D8 | tvde_app | Read password verifiers | DENY | DENY | 42501 | permission denied for table pg_authid | 21:55:42.594 | PASS |
| PG-APP-D9 | tvde_app | Disable statement logging for its session | DENY | DENY | 42501 | permission denied to set parameter "log_statement" | 21:55:42.597 | PASS |
| PG-APP-D10 | tvde_app | Escalate by joining the owner role | DENY | DENY | 42501 | permission denied to grant role "tvde_owner" | 21:55:42.601 | PASS |
| PG-SUP-01 | tvde_support | Inspect payments of a trip | ALLOW | ALLOW |  | returned (42000,) | 21:55:42.691 | PASS |
| PG-SUP-D1 | tvde_support | Insert a passenger (read-only session) | DENY | DENY | 25006 | cannot execute INSERT in a read-only transaction | 21:55:42.694 | PASS |
| PG-SUP-D2 | tvde_support | Update a trip after forcing a READ WRITE transaction | DENY | DENY | 42501 | permission denied for table trip | 21:55:42.698 | PASS |
| PG-SUP-D3 | tvde_support | Execute assign_trip() | DENY | DENY | 42501 | permission denied for function assign_trip | 21:55:42.701 | PASS |
| PG-BKP-01 | tvde_backup | Read every table (pg_dump) | ALLOW | ALLOW |  | returned (105123,) | 21:55:42.750 | PASS |
| PG-BKP-D1 | tvde_backup | Delete ratings after forcing a READ WRITE transaction | DENY | DENY | 42501 | permission denied for table rating | 21:55:42.754 | PASS |
| PG-ADM-01 | tvde_admin | Administrative privilege change | ALLOW | ALLOW |  | role created, granted, revoked and dropped (committed) | 21:55:42.791 | PASS |
| PG-NET-01 | tvde_app | Local socket login inside the container without a password | DENY | DENY | exit 2 | psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: fe_sendauth: no password supplied | 21:55:42.992 | PASS |
| PG-NET-02 | tvde_app | TCP login to 127.0.0.1 inside the container without a password | DENY | DENY | exit 2 | psql: error: connection to server at "127.0.0.1", port 5432 failed: fe_sendauth: no password supplied | 21:55:43.186 | PASS |
| PG-NET-03 | tvde_admin | Administrator maintenance through docker exec (peer map) | ALLOW | ALLOW |  | tvde_admin | 21:55:43.388 | PASS |

## Operations executed

- **PG-AUTH-01**: `LOGIN user=tvde_app (TCP, scram-sha-256)`
- **PG-AUTH-02**: `LOGIN user=tvde_app (TCP, scram-sha-256)`
- **PG-AUTH-03**: `LOGIN user=tvde_owner (TCP, scram-sha-256)`
- **PG-APP-01**: `SELECT count(*) FROM trip`
- **PG-APP-02**: `INSERT INTO passenger (first_name, last_name, email, phone_number) VALUES ('Security', 'Test', 'sec-4ba1a5cad62d@example.test', '+3514ba1a5cad')`
- **PG-APP-03**: `UPDATE payment SET status = status, provider_reference = provider_reference WHERE payment_id = (SELECT min(payment_id) FROM payment)`
- **PG-APP-04**: `SELECT assign_trip(-1, -1, -1)`
- **PG-APP-D1**: `DELETE FROM payment WHERE payment_id = (SELECT min(payment_id) FROM payment)`
- **PG-APP-D2**: `UPDATE payment SET amount = amount + 1 WHERE payment_id = (SELECT min(payment_id) FROM payment)`
- **PG-APP-D3**: `UPDATE rating SET score = 5 WHERE rating_id = (SELECT min(rating_id) FROM rating)`
- **PG-APP-D4**: `TRUNCATE trip CASCADE`
- **PG-APP-D5**: `DROP TABLE rating`
- **PG-APP-D6**: `CREATE TABLE public.security_probe (id INT)`
- **PG-APP-D7**: `CREATE ROLE security_probe LOGIN`
- **PG-APP-D8**: `SELECT rolname, rolpassword FROM pg_authid`
- **PG-APP-D9**: `SET log_statement = 'none'`
- **PG-APP-D10**: `GRANT tvde_owner TO tvde_app`
- **PG-SUP-01**: `SELECT count(*) FROM payment p JOIN trip t USING (trip_id) WHERE t.status = 'COMPLETED'`
- **PG-SUP-D1**: `INSERT INTO passenger (first_name, last_name, email, phone_number) VALUES ('X', 'Y', 'sup-4ba1a5cad62d@example.test', '+3524ba1a5cad')`
- **PG-SUP-D2**: `UPDATE trip SET status = status WHERE trip_id = (SELECT min(trip_id) FROM trip)`
- **PG-SUP-D3**: `SELECT assign_trip(-1, -1, -1)`
- **PG-BKP-01**: `SELECT (SELECT count(*) FROM payment) + (SELECT count(*) FROM rating)`
- **PG-BKP-D1**: `DELETE FROM rating WHERE rating_id = (SELECT min(rating_id) FROM rating)`
- **PG-ADM-01**: `CREATE ROLE tvde_probe_4ba1a5cad62d NOLOGIN; GRANT SELECT ON rating TO tvde_probe_4ba1a5cad62d; REVOKE SELECT ON rating FROM tvde_probe_4ba1a5cad62d; DROP ROLE tvde_probe_4ba1a5cad62d`
- **PG-NET-01**: `docker exec tvde_postgres psql -w -U tvde_app -d tvde -Atc SELECT current_user`
- **PG-NET-02**: `docker exec tvde_postgres psql -w -h 127.0.0.1 -U tvde_app -d tvde -Atc SELECT current_user`
- **PG-NET-03**: `docker exec tvde_postgres psql -w -U tvde_admin -d tvde -Atc SELECT current_user`
