# Logs in with each account and checks operations that must be allowed or denied.
# Allowed writes are rolled back or removed. Evidence goes to evidence/security/.
#
# python scripts/security_tests.py [--no-evidence] [--skip-docker] [--only pg|mongo]

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import uuid

from datetime import datetime, timezone
from pathlib import Path

import psycopg

from pymongo import MongoClient
from pymongo.errors import OperationFailure, PyMongoError

sys.path.insert(0, str(Path(__file__).resolve().parent))

from seed_config import (  # noqa: E402  (also loads .env)
    PROJECT_ROOT,
    get_mongo_client,
    get_postgres_connection,
)


EVIDENCE_DIR = PROJECT_ROOT / "evidence" / "security"
APP_NAME = "tvde_security_tests"

PG_HOST = "127.0.0.1"
PG_PORT = 5432
PG_DB = os.environ.get("POSTGRES_DB", "tvde")

MONGO_HOST = "127.0.0.1"
MONGO_PORT = 27017
MONGO_DB = os.environ.get("MONGO_DATABASE", "tvde_operations")

PG_CONTAINER = "tvde_postgres"

RUN_ID = uuid.uuid4().hex[:12]
RESULTS = []


def now_utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def env(variable):
    value = os.environ.get(variable)
    if not value:
        sys.exit(f"ERROR: {variable} is not defined in .env. Run security_setup.py first.")
    return value


# ==========================================
# Result recording
# ==========================================

def record(test_id, dbms, account, description, operation, expected,
           outcome, code, message):

    passed = expected == outcome

    result = {
        "test_id": test_id,
        "dbms": dbms,
        "account": account,
        "description": description,
        "operation": operation,
        "expected": expected,
        "outcome": outcome,
        "code": code,
        "message": (message or "").strip().splitlines()[0][:200]
        if message else "",
        "result": "PASS" if passed else "FAIL",
        "timestamp_utc": now_utc(),
    }

    RESULTS.append(result)

    print(
        f"[{result['result']}] {test_id:<12} {account:<13} "
        f"expected={expected:<5} outcome={outcome:<5} "
        f"{code or '':<8} {result['message']}"
    )


# ==========================================
# PostgreSQL helpers
# ==========================================

def pg_connect(user, password):
    return psycopg.connect(
        host=PG_HOST,
        port=PG_PORT,
        dbname=PG_DB,
        user=user,
        password=password,
        connect_timeout=10,
        application_name=APP_NAME,
        options="-c timezone=UTC",
    )


def pg_case(conn, test_id, account, description, statement, expected,
            setup=None):
    # Always rolled back

    outcome, code, message = "ALLOW", None, None

    try:
        with conn.transaction(force_rollback=True):
            if setup:
                conn.execute(setup)
            cursor = conn.execute(statement)
            if cursor.description:
                row = cursor.fetchone()
                message = f"returned {row}"
            else:
                message = f"{cursor.rowcount} row(s) affected (rolled back)"
    except psycopg.Error as error:
        outcome = "DENY"
        code = error.sqlstate
        message = str(error)

    record(test_id, "PostgreSQL", account, description, statement,
           expected, outcome, code, message)


def pg_login_case(test_id, account, description, user, password, expected):

    outcome, code, message = "ALLOW", None, None

    try:
        with pg_connect(user, password) as conn:
            row = conn.execute("SELECT current_user").fetchone()
            message = f"connected as {row[0]}"
    except psycopg.Error as error:
        outcome = "DENY"
        code = error.sqlstate or "28P01"
        message = str(error)

    record(test_id, "PostgreSQL", account, description,
           f"LOGIN user={user} (TCP, scram-sha-256)",
           expected, outcome, code, message)


def run_postgresql_tests():

    app_pw = env("TVDE_PG_APP_PASSWORD")
    sup_pw = env("TVDE_PG_SUPPORT_PASSWORD")
    bkp_pw = env("TVDE_PG_BACKUP_PASSWORD")

    print("\n=== PostgreSQL ===")

    # ---------- Authentication ----------
    pg_login_case("PG-AUTH-01", "tvde_app",
                  "Login with the correct password",
                  "tvde_app", app_pw, "ALLOW")
    pg_login_case("PG-AUTH-02", "tvde_app",
                  "Login with a wrong password",
                  "tvde_app", "wrong-" + RUN_ID, "DENY")
    pg_login_case("PG-AUTH-03", "tvde_owner",
                  "Login as the NOLOGIN object owner role",
                  "tvde_owner", "irrelevant-" + RUN_ID, "DENY")

    # ---------- Application account ----------
    with pg_connect("tvde_app", app_pw) as conn:
        a = "tvde_app"
        pg_case(conn, "PG-APP-01", a, "Read trips",
                "SELECT count(*) FROM trip", "ALLOW")
        pg_case(conn, "PG-APP-02", a, "Register a passenger",
                "INSERT INTO passenger (first_name, last_name, email, phone_number) "
                f"VALUES ('Security', 'Test', 'sec-{RUN_ID}@example.test', '+351{RUN_ID[:9]}')",
                "ALLOW")
        pg_case(conn, "PG-APP-03", a, "Update the state of a payment",
                "UPDATE payment SET status = status, provider_reference = provider_reference "
                "WHERE payment_id = (SELECT min(payment_id) FROM payment)",
                "ALLOW")
        pg_case(conn, "PG-APP-04", a, "Execute assign_trip()",
                "SELECT assign_trip(-1, -1, -1)", "ALLOW")

        pg_case(conn, "PG-APP-D1", a, "Delete a payment",
                "DELETE FROM payment WHERE payment_id = (SELECT min(payment_id) FROM payment)",
                "DENY")
        pg_case(conn, "PG-APP-D2", a, "Change the amount of a payment",
                "UPDATE payment SET amount = amount + 1 "
                "WHERE payment_id = (SELECT min(payment_id) FROM payment)",
                "DENY")
        pg_case(conn, "PG-APP-D3", a, "Change a submitted rating",
                "UPDATE rating SET score = 5 WHERE rating_id = (SELECT min(rating_id) FROM rating)",
                "DENY")
        pg_case(conn, "PG-APP-D4", a, "Truncate the trip table",
                "TRUNCATE trip CASCADE", "DENY")
        pg_case(conn, "PG-APP-D5", a, "Drop a table",
                "DROP TABLE rating", "DENY")
        pg_case(conn, "PG-APP-D6", a, "Create a table",
                "CREATE TABLE public.security_probe (id INT)", "DENY")
        pg_case(conn, "PG-APP-D7", a, "Create a role",
                "CREATE ROLE security_probe LOGIN", "DENY")
        pg_case(conn, "PG-APP-D8", a, "Read password verifiers",
                "SELECT rolname, rolpassword FROM pg_authid", "DENY")
        pg_case(conn, "PG-APP-D9", a, "Disable statement logging for its session",
                "SET log_statement = 'none'", "DENY")
        pg_case(conn, "PG-APP-D10", a, "Escalate by joining the owner role",
                "GRANT tvde_owner TO tvde_app", "DENY")

    # ---------- Support account ----------
    with pg_connect("tvde_support", sup_pw) as conn:
        a = "tvde_support"
        pg_case(conn, "PG-SUP-01", a, "Inspect payments of a trip",
                "SELECT count(*) FROM payment p JOIN trip t USING (trip_id) "
                "WHERE t.status = 'COMPLETED'", "ALLOW")
        pg_case(conn, "PG-SUP-D1", a, "Insert a passenger (read-only session)",
                "INSERT INTO passenger (first_name, last_name, email, phone_number) "
                f"VALUES ('X', 'Y', 'sup-{RUN_ID}@example.test', '+352{RUN_ID[:9]}')",
                "DENY")
        pg_case(conn, "PG-SUP-D2", a,
                "Update a trip after forcing a READ WRITE transaction",
                "UPDATE trip SET status = status WHERE trip_id = (SELECT min(trip_id) FROM trip)",
                "DENY",
                setup="SET TRANSACTION READ WRITE")
        pg_case(conn, "PG-SUP-D3", a, "Execute assign_trip()",
                "SELECT assign_trip(-1, -1, -1)", "DENY")

    # ---------- Backup account ----------
    with pg_connect("tvde_backup", bkp_pw) as conn:
        a = "tvde_backup"
        pg_case(conn, "PG-BKP-01", a, "Read every table (pg_dump)",
                "SELECT (SELECT count(*) FROM payment) + (SELECT count(*) FROM rating)",
                "ALLOW")
        pg_case(conn, "PG-BKP-D1", a,
                "Delete ratings after forcing a READ WRITE transaction",
                "DELETE FROM rating WHERE rating_id = (SELECT min(rating_id) FROM rating)",
                "DENY",
                setup="SET TRANSACTION READ WRITE")

    # ---------- Administrative account ----------
    probe = f"tvde_probe_{RUN_ID}"
    statement = (
        f"CREATE ROLE {probe} NOLOGIN; "
        f"GRANT SELECT ON rating TO {probe}; "
        f"REVOKE SELECT ON rating FROM {probe}; "
        f"DROP ROLE {probe}"
    )
    outcome, code, message = "ALLOW", None, None
    try:
        with get_postgres_connection() as conn:
            conn.execute(f"SET application_name = '{APP_NAME}'")
            for part in statement.split("; "):
                conn.execute(part)
            message = "role created, granted, revoked and dropped (committed)"
    except psycopg.Error as error:
        outcome, code, message = "DENY", error.sqlstate, str(error)
    record("PG-ADM-01", "PostgreSQL", os.environ.get("POSTGRES_USER", "tvde_admin"),
           "Administrative privilege change", statement,
           "ALLOW", outcome, code, message)


# ==========================================
# Docker / local socket tests (pg_hba.conf)
# ==========================================

def docker_case(test_id, account, description, command, expected):

    outcome, code, message = "ALLOW", None, None

    completed = subprocess.run(
        command, capture_output=True, text=True, timeout=30
    )

    if completed.returncode != 0:
        outcome = "DENY"
        code = f"exit {completed.returncode}"
        message = completed.stderr.strip() or completed.stdout.strip()
    else:
        message = completed.stdout.strip()

    record(test_id, "PostgreSQL", account, description,
           " ".join(command), expected, outcome, code, message)


def run_docker_tests():

    if shutil.which("docker") is None:
        print("\n(docker not found: local socket tests skipped)")
        return

    print("\n=== PostgreSQL local socket inside the container ===")

    docker_case(
        "PG-NET-01", "tvde_app",
        "Local socket login inside the container without a password",
        ["docker", "exec", PG_CONTAINER, "psql", "-w", "-U", "tvde_app",
         "-d", PG_DB, "-Atc", "SELECT current_user"],
        "DENY",
    )
    docker_case(
        "PG-NET-02", "tvde_app",
        "TCP login to 127.0.0.1 inside the container without a password",
        ["docker", "exec", PG_CONTAINER, "psql", "-w", "-h", "127.0.0.1",
         "-U", "tvde_app", "-d", PG_DB, "-Atc", "SELECT current_user"],
        "DENY",
    )
    docker_case(
        "PG-NET-03", "tvde_admin",
        "Administrator maintenance through docker exec (peer map)",
        ["docker", "exec", PG_CONTAINER, "psql", "-w", "-U", "tvde_admin",
         "-d", PG_DB, "-Atc", "SELECT current_user"],
        "ALLOW",
    )


# ==========================================
# MongoDB helpers
# ==========================================

def mongo_client(user, password, auth_source):
    return MongoClient(
        host=MONGO_HOST,
        port=MONGO_PORT,
        username=user,
        password=password,
        authSource=auth_source,
        authMechanism="SCRAM-SHA-256",
        appname=APP_NAME,
        tz_aware=True,
        serverSelectionTimeoutMS=5000,
    )


def mongo_case(test_id, account, description, operation, action, expected):

    outcome, code, message = "ALLOW", None, None

    try:
        result = action()
        message = f"returned {result}"
    except OperationFailure as error:
        outcome = "DENY"
        code = error.code
        message = error.details.get("errmsg", str(error)) if error.details else str(error)
        # Shorten the message, drop the session id
        if code == 13 and ", " in message:
            message = message.split(", ")[0] + " ... }"
    except PyMongoError as error:
        outcome = "DENY"
        message = str(error)

    record(test_id, "MongoDB", account, description, operation,
           expected, outcome, code, message)


def run_mongodb_tests():

    app_pw = env("TVDE_MONGO_APP_PASSWORD")
    sup_pw = env("TVDE_MONGO_SUPPORT_PASSWORD")
    bkp_pw = env("TVDE_MONGO_BACKUP_PASSWORD")

    print("\n=== MongoDB ===")

    marker = {"metadata.security_test_run": RUN_ID}

    # ---------- Authentication ----------
    def login(user, password, source):
        client = mongo_client(user, password, source)
        try:
            info = client[source].command("connectionStatus")
            users = info["authInfo"]["authenticatedUsers"]
            return [f"{u['user']}@{u['db']}" for u in users]
        finally:
            client.close()

    mongo_case("MG-AUTH-01", "tvde_app", "Login with the correct password",
               f"LOGIN tvde_app authSource={MONGO_DB} (SCRAM-SHA-256)",
               lambda: login("tvde_app", app_pw, MONGO_DB), "ALLOW")
    mongo_case("MG-AUTH-02", "tvde_app", "Login with a wrong password",
               f"LOGIN tvde_app authSource={MONGO_DB}",
               lambda: login("tvde_app", "wrong-" + RUN_ID, MONGO_DB), "DENY")
    mongo_case("MG-AUTH-03", "tvde_app",
               "Login against the admin database (user not defined there)",
               "LOGIN tvde_app authSource=admin",
               lambda: login("tvde_app", app_pw, "admin"), "DENY")

    # ---------- Application account ----------
    client = mongo_client("tvde_app", app_pw, MONGO_DB)
    db = client[MONGO_DB]
    a = "tvde_app"

    try:
        sample_trip = db.trip_events.find_one({}, {"trip_id": 1})
        trip_id = sample_trip["trip_id"] if sample_trip else 1

        mongo_case("MG-APP-01", a, "Read driver locations",
                   "db.driver_locations.find().limit(1)",
                   lambda: len(list(db.driver_locations.find({}, {"_id": 1}).limit(1))),
                   "ALLOW")
        mongo_case("MG-APP-02", a, "Append a trip event",
                   "db.trip_events.insertOne({...})",
                   lambda: str(db.trip_events.insert_one({
                       "trip_id": trip_id,
                       "event_type": "SECURITY_TEST",
                       "timestamp": datetime.now(timezone.utc),
                       "metadata": {"security_test_run": RUN_ID},
                   }).inserted_id),
                   "ALLOW")
        mongo_case("MG-APP-03", a, "Mark a notification as read",
                   "db.notifications.updateOne({...}, {$set: {status: <same>}})",
                   lambda: (lambda doc: db.notifications.update_one(
                       {"_id": doc["_id"]}, {"$set": {"status": doc["status"]}}
                   ).matched_count if doc else 0)(
                       db.notifications.find_one({}, {"status": 1})
                   ),
                   "ALLOW")

        mongo_case("MG-APP-D1", a, "Delete trip events",
                   "db.trip_events.deleteMany({...})",
                   lambda: db.trip_events.delete_many(marker).deleted_count,
                   "DENY")
        mongo_case("MG-APP-D2", a, "Modify a trip event (append-only)",
                   "db.trip_events.updateOne({...})",
                   lambda: db.trip_events.update_one(
                       marker, {"$set": {"event_type": "TAMPERED"}}
                   ).modified_count,
                   "DENY")
        mongo_case("MG-APP-D3", a, "Drop a collection",
                   "db.notifications.drop()",
                   lambda: db.command("drop", "notifications"),
                   "DENY")
        mongo_case("MG-APP-D4", a, "Create an index",
                   "db.driver_locations.createIndex({availability: 1})",
                   lambda: db.driver_locations.create_index("availability"),
                   "DENY")
        mongo_case("MG-APP-D5", a, "Write to a collection outside its role",
                   "db.audit_records.insertOne({...})",
                   lambda: str(db.audit_records.insert_one({"probe": RUN_ID}).inserted_id),
                   "DENY")
        mongo_case("MG-APP-D6", a, "Create a user",
                   "db.createUser({...})",
                   lambda: db.command("createUser", f"probe_{RUN_ID}",
                                      pwd="x" * 16, roles=[]),
                   "DENY")
        mongo_case("MG-APP-D7", a, "Read the server log",
                   "db.adminCommand({getLog: 'global'})",
                   lambda: len(client.admin.command("getLog", "global")["log"]),
                   "DENY")
        mongo_case("MG-APP-D8", a, "Read user credentials",
                   "db.getSiblingDB('admin').system.users.find()",
                   lambda: len(list(client.admin["system.users"].find().limit(1))),
                   "DENY")
    finally:
        client.close()

    # ---------- Support account ----------
    client = mongo_client("tvde_support", sup_pw, MONGO_DB)
    db = client[MONGO_DB]
    try:
        mongo_case("MG-SUP-01", "tvde_support", "Inspect trip events",
                   "db.trip_events.countDocuments({})",
                   lambda: db.trip_events.count_documents({}), "ALLOW")
        mongo_case("MG-SUP-D1", "tvde_support", "Create a notification",
                   "db.notifications.insertOne({...})",
                   lambda: str(db.notifications.insert_one({"probe": RUN_ID}).inserted_id),
                   "DENY")
    finally:
        client.close()

    # ---------- Backup account ----------
    client = mongo_client("tvde_backup", bkp_pw, "admin")
    db = client[MONGO_DB]
    try:
        mongo_case("MG-BKP-01", "tvde_backup", "Read every collection (mongodump)",
                   "db.notifications.estimatedDocumentCount()",
                   lambda: db.notifications.estimated_document_count(), "ALLOW")
        mongo_case("MG-BKP-D1", "tvde_backup", "Write data",
                   "db.notifications.insertOne({...})",
                   lambda: str(db.notifications.insert_one({"probe": RUN_ID}).inserted_id),
                   "DENY")
    finally:
        client.close()

    # ---------- Administrative account + cleanup ----------
    admin_client = get_mongo_client()
    admin_db = admin_client[MONGO_DB]
    admin_user = os.environ.get("MONGO_INITDB_ROOT_USERNAME", "tvde_admin")
    probe = f"tvde_probe_{RUN_ID}"

    def admin_privilege_change():
        admin_db.command("createUser", probe, pwd=uuid.uuid4().hex,
                         roles=[], mechanisms=["SCRAM-SHA-256"])
        admin_db.command("grantRolesToUser", probe,
                         roles=[{"role": "read", "db": MONGO_DB}])
        admin_db.command("revokeRolesFromUser", probe,
                         roles=[{"role": "read", "db": MONGO_DB}])
        admin_db.command("dropUser", probe)
        return "user created, granted, revoked and dropped"

    try:
        mongo_case("MG-ADM-01", admin_user, "Administrative privilege change",
                   "createUser / grantRolesToUser / revokeRolesFromUser / dropUser",
                   admin_privilege_change, "ALLOW")

        removed = admin_db.trip_events.delete_many(marker).deleted_count
        print(f"(cleanup by administrator: {removed} test trip event(s) removed)")
    finally:
        admin_client.close()


# ==========================================
# Catalog evidence (no secrets)
# ==========================================

def pg_catalog_evidence():

    sections = {
        "Roles (attributes, no password data)": """
            SELECT r.rolname, r.rolsuper, r.rolinherit, r.rolcreaterole,
                   r.rolcreatedb, r.rolcanlogin, r.rolreplication,
                   r.rolbypassrls, r.rolconnlimit,
                   ARRAY(SELECT b.rolname FROM pg_auth_members m
                         JOIN pg_roles b ON b.oid = m.roleid
                         WHERE m.member = r.oid ORDER BY 1) AS member_of,
                   r.rolconfig
            FROM pg_roles r
            WHERE r.rolname LIKE 'tvde%'
            ORDER BY r.rolname""",
        "Password storage method (no verifier)": """
            SELECT rolname,
                   CASE WHEN rolpassword IS NULL THEN 'none'
                        ELSE split_part(rolpassword, '$', 1) END AS method
            FROM pg_authid WHERE rolname LIKE 'tvde%' ORDER BY 1""",
        "Database privileges": """
            SELECT datname, datacl FROM pg_database WHERE datname = current_database()""",
        "Schema privileges": """
            SELECT nspname, nspowner::regrole, nspacl
            FROM pg_namespace WHERE nspname = 'public'""",
        "Table owners and privileges": """
            SELECT c.relname, c.relowner::regrole AS owner, c.relacl
            FROM pg_class c
            WHERE c.relnamespace = 'public'::regnamespace AND c.relkind = 'r'
            ORDER BY 1""",
        "Column privileges": """
            SELECT grantee, table_name, column_name, privilege_type
            FROM information_schema.column_privileges
            WHERE table_schema = 'public' AND grantee LIKE 'tvde\\_%'
              AND table_name = 'payment' AND privilege_type = 'UPDATE'
            ORDER BY 1, 2, 3""",
        "Function privileges": """
            SELECT p.oid::regprocedure, p.proowner::regrole, p.prosecdef, p.proacl
            FROM pg_proc p WHERE p.pronamespace = 'public'::regnamespace
            ORDER BY 1""",
        "Effective pg_hba.conf rules": """
            SELECT line_number, type, database, user_name, address,
                   auth_method, options, error
            FROM pg_hba_file_rules ORDER BY line_number""",
        "Relevant server settings": """
            SELECT name, setting FROM pg_settings
            WHERE name IN ('hba_file', 'ident_file', 'password_encryption',
                           'listen_addresses', 'ssl', 'port')
            ORDER BY 1""",
    }

    lines = []
    with get_postgres_connection() as conn:
        lines.append(f"# {conn.execute('SELECT version()').fetchone()[0]}")
        lines.append(f"# Generated at {now_utc()}\n")
        for title, query in sections.items():
            cursor = conn.execute(query)
            columns = [c.name for c in cursor.description]
            lines.append(f"## {title}")
            lines.append(" | ".join(columns))
            for row in cursor.fetchall():
                lines.append(" | ".join("" if v is None else str(v) for v in row))
            lines.append("")
    return "\n".join(lines)


def mongo_catalog_evidence():

    client = get_mongo_client()
    try:
        db = client[MONGO_DB]
        lines = [f"# MongoDB {client.server_info()['version']}",
                 f"# Generated at {now_utc()}\n"]

        cmd_line = client.admin.command("getCmdLineOpts")
        lines.append("## Server options (security / network)")
        lines.append(json.dumps({
            "argv": cmd_line.get("argv"),
            "net": cmd_line.get("parsed", {}).get("net"),
            "security": cmd_line.get("parsed", {}).get("security"),
        }, indent=2, default=str))
        lines.append("")

        for source in (MONGO_DB, "admin"):
            info = client[source].command("usersInfo", 1)
            lines.append(f"## Users defined in '{source}' (credentials not shown)")
            for user in info["users"]:
                lines.append(json.dumps({
                    "user": user["user"],
                    "db": user["db"],
                    "mechanisms": user.get("mechanisms"),
                    "roles": user["roles"],
                }, default=str))
            lines.append("")

        roles = db.command("rolesInfo", "tvdeAppRole", showPrivileges=True)
        lines.append("## Custom role tvdeAppRole")
        for role in roles["roles"]:
            lines.append(json.dumps({
                "role": role["role"],
                "db": role["db"],
                "privileges": role["privileges"],
                "inheritedRoles": role["inheritedRoles"],
            }, indent=2, default=str))
        return "\n".join(lines)
    finally:
        client.close()


# ==========================================
# Evidence files
# ==========================================

def write_evidence():

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    with get_postgres_connection() as conn:
        pg_version = conn.execute("SHOW server_version").fetchone()[0]
    client = get_mongo_client()
    try:
        mongo_version = client.server_info()["version"]
    finally:
        client.close()

    summary = {
        "run_id": RUN_ID,
        "generated_at_utc": now_utc(),
        "time_zone": "UTC",
        "host_platform": platform.platform(),
        "postgresql_version": pg_version,
        "mongodb_version": mongo_version,
        "total": len(RESULTS),
        "passed": sum(r["result"] == "PASS" for r in RESULTS),
        "failed": sum(r["result"] == "FAIL" for r in RESULTS),
        "results": RESULTS,
    }

    (EVIDENCE_DIR / "access_tests.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8")

    for dbms, filename in (("PostgreSQL", "postgresql_access_tests.md"),
                           ("MongoDB", "mongodb_access_tests.md")):
        rows = [r for r in RESULTS if r["dbms"] == dbms]
        text = [
            f"# {dbms} access control tests",
            "",
            f"- Run id: `{RUN_ID}`",
            f"- Generated at (UTC): {summary['generated_at_utc']}",
            f"- Server version: {pg_version if dbms == 'PostgreSQL' else mongo_version}",
            f"- Client application name: `{APP_NAME}`",
            f"- Result: {sum(r['result'] == 'PASS' for r in rows)}/{len(rows)} PASS",
            "",
            "| Test | Account | Description | Expected | Outcome | Code | Server message | Time (UTC) | Result |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for r in rows:
            message = r["message"].replace("|", "\\|")
            text.append(
                f"| {r['test_id']} | {r['account']} | {r['description']} | "
                f"{r['expected']} | {r['outcome']} | {r['code'] or ''} | "
                f"{message} | {r['timestamp_utc'][11:23]} | {r['result']} |"
            )
        text += ["", "## Operations executed", ""]
        for r in rows:
            text.append(f"- **{r['test_id']}**: `{r['operation']}`")
        (EVIDENCE_DIR / filename).write_text("\n".join(text) + "\n", encoding="utf-8")

    (EVIDENCE_DIR / "postgresql_roles_and_privileges.txt").write_text(
        pg_catalog_evidence() + "\n", encoding="utf-8")
    (EVIDENCE_DIR / "mongodb_users_and_roles.txt").write_text(
        mongo_catalog_evidence() + "\n", encoding="utf-8")

    print(f"\nEvidence written to {EVIDENCE_DIR.relative_to(PROJECT_ROOT)}/")


# ==========================================
# Main
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="Run the TVDE allowed/denied access control tests."
    )
    parser.add_argument("--no-evidence", action="store_true")
    parser.add_argument("--skip-docker", action="store_true")
    parser.add_argument("--only", choices=["pg", "mongo"])
    args = parser.parse_args()

    print(f"Security tests - run {RUN_ID} - {now_utc()}")

    if args.only in (None, "pg"):
        run_postgresql_tests()
        if not args.skip_docker:
            run_docker_tests()

    if args.only in (None, "mongo"):
        run_mongodb_tests()

    failed = [r for r in RESULTS if r["result"] == "FAIL"]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} tests passed.")

    if not args.no_evidence and args.only is None:
        write_evidence()

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
