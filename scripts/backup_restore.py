# ADMBD 2026/2027
# Group 17
# TVDE - Backup, restore and validation (Part 5)
#
# Logical backups of both DBMSs, restore into separate test databases,
# and validation of the restored data. Results go to evidence/backup_recovery/.
#
#   python scripts/backup_restore.py backup
#   python scripts/backup_restore.py restore  [--backup-id ID]
#   python scripts/backup_restore.py validate [--backup-id ID]
#   python scripts/backup_restore.py all          (backup + restore + validate)
#   python scripts/backup_restore.py list
#   python scripts/backup_restore.py prune [--keep 7]
#
# Backups are written to backups/<backup_id>/ (ignored by Git).
# Passwords come from .env. They are passed to the containers through
# environment variables or a temporary file, never on the command line.

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

import psycopg

from psycopg import sql
from pymongo import MongoClient
from pymongo.errors import WriteError

sys.path.insert(0, str(Path(__file__).resolve().parent))

from seed_config import PROJECT_ROOT  # noqa: E402  (also loads .env)


# ==========================================
# Configuration
# ==========================================

PG_CONTAINER = "tvde_postgres"
MONGO_CONTAINER = "tvde_mongodb"

PG_DB = os.environ.get("POSTGRES_DB", "tvde")
MONGO_DB = os.environ.get("MONGO_DATABASE", "tvde_operations")

PG_RESTORE_DB = "tvde_restore_test"
MONGO_RESTORE_DB = "tvde_operations_restore_test"

PG_DUMP_FILE = "tvde_postgres.dump"
MONGO_ARCHIVE_FILE = "tvde_mongodb.archive.gz"
MANIFEST_FILE = "manifest.json"

BACKUP_ROOT = PROJECT_ROOT / "backups"
EVIDENCE_DIR = PROJECT_ROOT / "evidence" / "backup_recovery"

APP_NAME = "tvde_backup_restore"

# Iteration 1 policy (docs/iteration1/05-backup-policy.md, section 5.8)
TARGETS = {
    "PostgreSQL": {"rpo_minutes": 15, "rto_minutes": 60},
    "MongoDB": {"rpo_minutes": 60, "rto_minutes": 120},
}

# Prototype schedule: one logical backup per day
PROTOTYPE_BACKUP_INTERVAL_MINUTES = 24 * 60


# ==========================================
# Small helpers
# ==========================================

def utc_now():
    return datetime.now(timezone.utc)


def iso(moment):
    return moment.isoformat(timespec="milliseconds")


def env(variable):
    value = os.environ.get(variable)
    if not value:
        sys.exit(f"ERROR: {variable} is not defined in .env (see .env.example).")
    return value


def run(cmd, env_vars=None, stdin_text=None):
    """Run a command and return stdout. Secrets must not be in cmd."""

    process_env = os.environ.copy()
    if env_vars:
        process_env.update(env_vars)

    result = subprocess.run(
        cmd,
        input=stdin_text,
        text=True,
        capture_output=True,
        env=process_env,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed (exit {result.returncode}): {' '.join(cmd)}\n"
            f"{result.stderr.strip()[-2000:]}"
        )

    return result.stdout + result.stderr


def timed(function, *args, **kwargs):
    start = time.perf_counter()
    value = function(*args, **kwargs)
    return value, round(time.perf_counter() - start, 3)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mib(size_bytes):
    return round(size_bytes / (1024 * 1024), 3)


def yaml_quote(value):
    return "'" + value.replace("'", "''") + "'"


# ==========================================
# Connections (administrative account)
# ==========================================

def pg_connect(dbname):
    return psycopg.connect(
        host="127.0.0.1",
        port=5432,
        dbname=dbname,
        user=env("POSTGRES_USER"),
        password=env("POSTGRES_PASSWORD"),
        connect_timeout=10,
        application_name=APP_NAME,
        options="-c timezone=UTC",
    )


def mongo_admin_client():
    return MongoClient(
        host="127.0.0.1",
        port=27017,
        username=env("MONGO_INITDB_ROOT_USERNAME"),
        password=env("MONGO_INITDB_ROOT_PASSWORD"),
        authSource="admin",
        appname=APP_NAME,
        tz_aware=True,
        serverSelectionTimeoutMS=5000,
    )


# ==========================================
# Statistics used before and after restore
# ==========================================

def pg_tables(conn):
    rows = conn.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        ORDER BY table_name
        """
    ).fetchall()
    return [row[0] for row in rows]


def pg_counts(conn):
    counts = {}
    for table in pg_tables(conn):
        counts[table] = conn.execute(
            sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(table))
        ).fetchone()[0]
    return counts


def pg_schema_objects(conn):
    row = conn.execute(
        """
        SELECT
          (SELECT count(*) FROM pg_constraint
            WHERE connamespace = 'public'::regnamespace),
          (SELECT count(*) FROM pg_trigger t
             JOIN pg_class c ON c.oid = t.tgrelid
            WHERE c.relnamespace = 'public'::regnamespace
              AND NOT t.tgisinternal),
          (SELECT count(*) FROM pg_indexes WHERE schemaname = 'public'),
          (SELECT count(*) FROM pg_proc
            WHERE pronamespace = 'public'::regnamespace)
        """
    ).fetchone()
    return {
        "constraints": row[0],
        "triggers": row[1],
        "indexes": row[2],
        "functions": row[3],
    }


def mongo_collections(db):
    return sorted(
        name for name in db.list_collection_names()
        if not name.startswith("system.")
    )


def mongo_counts(db):
    return {
        name: db[name].count_documents({})
        for name in mongo_collections(db)
    }


def mongo_indexes(db):
    return {
        name: sorted(index["name"] for index in db[name].list_indexes())
        for name in mongo_collections(db)
    }


def mongo_validators(db):
    result = {}
    for info in db.list_collections():
        if info["name"].startswith("system."):
            continue
        result[info["name"]] = "validator" in info.get("options", {})
    return dict(sorted(result.items()))


# ==========================================
# Backup
# ==========================================

def write_container_file(container, path, content):
    """Write a private file inside a container through stdin."""
    run(
        ["docker", "exec", "-i", container, "sh", "-c",
         f"umask 077 && cat > {path}"],
        stdin_text=content,
    )


def remove_container_file(container, path):
    subprocess.run(
        ["docker", "exec", container, "rm", "-f", path],
        capture_output=True,
    )


def tool_versions():
    pg = run(["docker", "exec", PG_CONTAINER, "pg_dump", "--version"]).strip()
    mongo = run(
        ["docker", "exec", MONGO_CONTAINER, "mongodump", "--version"]
    ).splitlines()[0].strip()
    return {"pg_dump": pg, "mongodump": mongo}


def backup_mongodb(backup_dir):
    """mongodump of tvde_operations with the tvde_backup account."""

    config_path = "/tmp/tvde_backup_mongodump.yaml"
    archive_path = f"/tmp/{MONGO_ARCHIVE_FILE}"

    write_container_file(
        MONGO_CONTAINER,
        config_path,
        f"password: {yaml_quote(env('TVDE_MONGO_BACKUP_PASSWORD'))}\n",
    )

    started_at = utc_now()

    try:
        _, seconds = timed(
            run,
            [
                "docker", "exec", MONGO_CONTAINER, "mongodump",
                f"--config={config_path}",
                "--username=tvde_backup",
                "--authenticationDatabase=admin",
                f"--db={MONGO_DB}",
                "--excludeCollection=system.profile",
                f"--archive={archive_path}",
                "--gzip",
            ],
        )

        run(["docker", "cp",
             f"{MONGO_CONTAINER}:{archive_path}",
             str(backup_dir / MONGO_ARCHIVE_FILE)])

    finally:
        remove_container_file(MONGO_CONTAINER, config_path)
        remove_container_file(MONGO_CONTAINER, archive_path)

    local = backup_dir / MONGO_ARCHIVE_FILE

    return {
        "tool": "mongodump --archive --gzip",
        "account": "tvde_backup (role backup@admin)",
        "scope": f"database {MONGO_DB} (all collections, indexes and validators)",
        "file": MONGO_ARCHIVE_FILE,
        "started_at_utc": iso(started_at),
        "duration_seconds": seconds,
        "size_bytes": local.stat().st_size,
        "size_mib": mib(local.stat().st_size),
        "sha256": sha256(local),
    }


def backup_postgresql(backup_dir):
    """pg_dump (custom format) of the tvde database with tvde_backup."""

    dump_path = f"/tmp/{PG_DUMP_FILE}"

    started_at = utc_now()

    try:
        _, seconds = timed(
            run,
            [
                "docker", "exec",
                "-e", "PGPASSWORD",
                "-e", "PGAPPNAME",
                PG_CONTAINER,
                "pg_dump",
                "-U", "tvde_backup",
                "-d", PG_DB,
                "--format=custom",
                "--compress=6",
                "--no-password",
                "-f", dump_path,
            ],
            env_vars={
                "PGPASSWORD": env("TVDE_PG_BACKUP_PASSWORD"),
                "PGAPPNAME": "tvde_backup_pg_dump",
            },
        )

        toc = run(["docker", "exec", PG_CONTAINER, "pg_restore", "--list", dump_path])
        toc_entries = sum(
            1 for line in toc.splitlines()
            if line.strip() and not line.startswith(";")
        )

        run(["docker", "cp",
             f"{PG_CONTAINER}:{dump_path}",
             str(backup_dir / PG_DUMP_FILE)])

    finally:
        remove_container_file(PG_CONTAINER, dump_path)

    local = backup_dir / PG_DUMP_FILE

    return {
        "tool": "pg_dump --format=custom",
        "account": "tvde_backup (pg_read_all_data, read-only sessions)",
        "scope": f"database {PG_DB} (schema, data, constraints, triggers, "
                 "indexes, functions, privileges)",
        "file": PG_DUMP_FILE,
        "started_at_utc": iso(started_at),
        "duration_seconds": seconds,
        "size_bytes": local.stat().st_size,
        "size_mib": mib(local.stat().st_size),
        "sha256": sha256(local),
        "toc_entries": toc_entries,
    }


def do_backup():

    backup_id = utc_now().strftime("%Y%m%dT%H%M%SZ")
    backup_dir = BACKUP_ROOT / backup_id
    backup_dir.mkdir(parents=True, exist_ok=False)

    print(f"Backup {backup_id} -> {backup_dir}")

    # Record what the source looks like just before the backup.
    # The prototype has no concurrent writers during the test.
    with pg_connect(PG_DB) as conn:
        source_pg_counts = pg_counts(conn)
        source_pg_objects = pg_schema_objects(conn)

    client = mongo_admin_client()
    try:
        db = client[MONGO_DB]
        source_mongo_counts = mongo_counts(db)
        source_mongo_indexes = mongo_indexes(db)
        source_mongo_validators = mongo_validators(db)
    finally:
        client.close()

    # MongoDB first, then PostgreSQL. MongoDB documents point to
    # PostgreSQL rows (trip_id, driver_id, passenger_id). PostgreSQL rows
    # are never deleted by the application, so every id referenced in the
    # MongoDB backup already exists when the later PostgreSQL backup runs.
    print("  MongoDB: mongodump ...")
    mongo_result = backup_mongodb(backup_dir)
    print(f"    {mongo_result['size_mib']} MiB in {mongo_result['duration_seconds']} s")

    print("  PostgreSQL: pg_dump ...")
    pg_result = backup_postgresql(backup_dir)
    print(f"    {pg_result['size_mib']} MiB in {pg_result['duration_seconds']} s")

    manifest = {
        "backup_id": backup_id,
        "created_at_utc": iso(utc_now()),
        "storage_location": f"backups/{backup_id}/ (host disk, outside the "
                            "Docker volumes; ignored by Git)",
        "tool_versions": tool_versions(),
        "order": ["MongoDB", "PostgreSQL"],
        "postgresql": {
            **pg_result,
            "source_database": PG_DB,
            "source_counts": source_pg_counts,
            "source_schema_objects": source_pg_objects,
        },
        "mongodb": {
            **mongo_result,
            "source_database": MONGO_DB,
            "source_counts": source_mongo_counts,
            "source_indexes": source_mongo_indexes,
            "source_validators": source_mongo_validators,
        },
    }

    save_manifest(backup_dir, manifest)
    print(f"Backup completed: {backup_id}")
    return backup_id


# ==========================================
# Manifest handling
# ==========================================

def list_backups():
    if not BACKUP_ROOT.exists():
        return []
    return sorted(
        path.name for path in BACKUP_ROOT.iterdir()
        if (path / MANIFEST_FILE).exists()
    )


def resolve_backup(backup_id):
    backups = list_backups()
    if not backups:
        sys.exit("ERROR: no backups found. Run: python scripts/backup_restore.py backup")
    if backup_id is None:
        backup_id = backups[-1]
    if backup_id not in backups:
        sys.exit(f"ERROR: backup {backup_id} not found in {BACKUP_ROOT}")
    return BACKUP_ROOT / backup_id


def load_manifest(backup_dir):
    return json.loads((backup_dir / MANIFEST_FILE).read_text(encoding="utf-8"))


def save_manifest(backup_dir, manifest):
    (backup_dir / MANIFEST_FILE).write_text(
        json.dumps(manifest, indent=2, default=str), encoding="utf-8"
    )


def verify_checksums(backup_dir, manifest):
    for key in ("postgresql", "mongodb"):
        path = backup_dir / manifest[key]["file"]
        if sha256(path) != manifest[key]["sha256"]:
            sys.exit(f"ERROR: checksum mismatch for {path}. The backup file changed.")


# ==========================================
# Restore (reused by recovery_drill.py)
# ==========================================

def pg_admin_psql(command, dbname="postgres"):
    return run([
        "docker", "exec", PG_CONTAINER,
        "psql", "-v", "ON_ERROR_STOP=1", "-U", env("POSTGRES_USER"),
        "-d", dbname, "-Atc", command,
    ])


def restore_postgresql(backup_dir, target_db):
    """Restore the dump into a new, empty database (dropped first)."""

    if target_db == PG_DB:
        sys.exit("ERROR: refusing to restore over the main database.")

    container_dump = f"/tmp/restore_{target_db}.dump"

    start = time.perf_counter()

    pg_admin_psql(f'DROP DATABASE IF EXISTS "{target_db}" WITH (FORCE)')
    pg_admin_psql(f'CREATE DATABASE "{target_db}"')
    pg_admin_psql(f'REVOKE ALL ON DATABASE "{target_db}" FROM PUBLIC')

    run(["docker", "cp", str(backup_dir / PG_DUMP_FILE),
         f"{PG_CONTAINER}:{container_dump}"])

    try:
        _, restore_seconds = timed(
            run,
            [
                "docker", "exec", PG_CONTAINER,
                "pg_restore",
                "-U", env("POSTGRES_USER"),
                "-d", target_db,
                "--exit-on-error",
                "--single-transaction",
                container_dump,
            ],
        )
        # Fresh statistics, so restored queries use normal plans
        pg_admin_psql("ANALYZE", dbname=target_db)
    finally:
        remove_container_file(PG_CONTAINER, container_dump)

    return {
        "target_database": target_db,
        "command": "pg_restore --exit-on-error --single-transaction",
        "account": "tvde_admin",
        "pg_restore_seconds": restore_seconds,
        "total_seconds": round(time.perf_counter() - start, 3),
    }


def restore_mongodb(backup_dir, target_db, collections=None):
    """Restore the archive into another database name (dropped first).

    collections: optional list, to restore only some collections.
    """

    if target_db == MONGO_DB:
        sys.exit("ERROR: refusing to restore over the main database.")

    container_archive = f"/tmp/restore_{target_db}.archive.gz"
    config_path = "/tmp/tvde_admin_mongorestore.yaml"

    if collections:
        includes = [f"--nsInclude={MONGO_DB}.{name}" for name in collections]
    else:
        includes = [f"--nsInclude={MONGO_DB}.*"]

    start = time.perf_counter()

    # Drop the target first so the restore is repeatable
    client = mongo_admin_client()
    try:
        client.drop_database(target_db)
    finally:
        client.close()

    run(["docker", "cp", str(backup_dir / MONGO_ARCHIVE_FILE),
         f"{MONGO_CONTAINER}:{container_archive}"])

    write_container_file(
        MONGO_CONTAINER,
        config_path,
        f"password: {yaml_quote(env('MONGO_INITDB_ROOT_PASSWORD'))}\n",
    )

    try:
        output, restore_seconds = timed(
            run,
            [
                "docker", "exec", MONGO_CONTAINER, "mongorestore",
                f"--config={config_path}",
                f"--username={env('MONGO_INITDB_ROOT_USERNAME')}",
                "--authenticationDatabase=admin",
                f"--archive={container_archive}",
                "--gzip",
                *includes,
                f"--nsFrom={MONGO_DB}.*",
                f"--nsTo={target_db}.*",
                "--drop",
            ],
        )
    finally:
        remove_container_file(MONGO_CONTAINER, config_path)
        remove_container_file(MONGO_CONTAINER, container_archive)

    summary = [
        line.split("\t")[-1].strip() for line in output.splitlines()
        if "document(s) restored" in line
    ]

    return {
        "target_database": target_db,
        "command": "mongorestore --archive --gzip --nsFrom/--nsTo --drop",
        "account": "tvde_admin",
        "collections": collections or "all",
        "mongorestore_seconds": restore_seconds,
        "total_seconds": round(time.perf_counter() - start, 3),
        "mongorestore_summary": summary[-1] if summary else "",
    }


def do_restore(backup_id):

    backup_dir = resolve_backup(backup_id)
    manifest = load_manifest(backup_dir)
    verify_checksums(backup_dir, manifest)

    print(f"Restore of backup {manifest['backup_id']}")

    print(f"  PostgreSQL -> {PG_RESTORE_DB} ...")
    pg_result = restore_postgresql(backup_dir, PG_RESTORE_DB)
    print(f"    {pg_result['total_seconds']} s")

    print(f"  MongoDB -> {MONGO_RESTORE_DB} ...")
    mongo_result = restore_mongodb(backup_dir, MONGO_RESTORE_DB)
    print(f"    {mongo_result['total_seconds']} s ({mongo_result['mongorestore_summary']})")

    manifest["restore"] = {
        "restored_at_utc": iso(utc_now()),
        "order": ["PostgreSQL", "MongoDB"],
        "postgresql": pg_result,
        "mongodb": mongo_result,
    }
    save_manifest(backup_dir, manifest)
    return manifest["backup_id"]


# ==========================================
# Validation
# ==========================================

PG_ORPHAN_CHECKS = {
    "trip without passenger":
        "SELECT count(*) FROM trip t LEFT JOIN passenger p USING (passenger_id) "
        "WHERE p.passenger_id IS NULL",
    "trip without driver":
        "SELECT count(*) FROM trip t LEFT JOIN driver d USING (driver_id) "
        "WHERE t.driver_id IS NOT NULL AND d.driver_id IS NULL",
    "trip without vehicle":
        "SELECT count(*) FROM trip t LEFT JOIN vehicle v USING (vehicle_id) "
        "WHERE t.vehicle_id IS NOT NULL AND v.vehicle_id IS NULL",
    "payment without trip":
        "SELECT count(*) FROM payment p LEFT JOIN trip t USING (trip_id) "
        "WHERE t.trip_id IS NULL",
    "rating without trip":
        "SELECT count(*) FROM rating r LEFT JOIN trip t USING (trip_id) "
        "WHERE t.trip_id IS NULL",
}

PG_QUERIES = {
    "Q1 completed trips and revenue per month":
        "SELECT to_char(date_trunc('month', completed_at), 'YYYY-MM'), "
        "count(*), sum(final_price) FROM trip WHERE status = 'COMPLETED' "
        "GROUP BY 1 ORDER BY 1",
    "Q2 top 5 drivers by passenger rating (min. 5 ratings)":
        "SELECT t.driver_id, round(avg(r.score), 3), count(*) "
        "FROM rating r JOIN trip t USING (trip_id) "
        "WHERE r.rater_type = 'PASSENGER' GROUP BY t.driver_id "
        "HAVING count(*) >= 5 ORDER BY 2 DESC, 1 LIMIT 5",
    "Q3 payments per status":
        "SELECT status, count(*), sum(amount) FROM payment "
        "GROUP BY status ORDER BY status",
}


def as_text(rows):
    return [[str(value) for value in row] for row in rows]


class Checks:

    def __init__(self):
        self.items = []

    def add(self, dbms, name, expected, observed, passed=None):
        if passed is None:
            passed = expected == observed
        self.items.append({
            "dbms": dbms,
            "check": name,
            "expected": expected,
            "observed": observed,
            "result": "PASS" if passed else "FAIL",
        })
        print(f"  [{'PASS' if passed else 'FAIL'}] {dbms}: {name}")

    @property
    def passed(self):
        return all(item["result"] == "PASS" for item in self.items)


def validate_postgresql(manifest, checks):

    source_counts = manifest["postgresql"]["source_counts"]

    with pg_connect(PG_RESTORE_DB) as restored, pg_connect(PG_DB) as source:

        restored_counts = pg_counts(restored)
        for table, expected in source_counts.items():
            checks.add("PostgreSQL", f"row count {table}",
                       expected, restored_counts.get(table))

        checks.add("PostgreSQL", "schema objects (constraints, triggers, indexes, functions)",
                   manifest["postgresql"]["source_schema_objects"],
                   pg_schema_objects(restored))

        for name, query in PG_ORPHAN_CHECKS.items():
            checks.add("PostgreSQL", f"integrity: {name}",
                       0, restored.execute(query).fetchone()[0])

        # Same queries on the source and on the restored copy
        for name, query in PG_QUERIES.items():
            expected = as_text(source.execute(query).fetchall())
            observed = as_text(restored.execute(query).fetchall())
            checks.add("PostgreSQL", f"query result {name}",
                       expected, observed,
                       passed=(expected == observed and len(observed) > 0))

        # Constraints are still enforced in the restored database.
        # payment has no BEFORE trigger, so the CHECK is the first rule hit.
        rejected = False
        try:
            with restored.transaction():
                restored.execute(
                    "INSERT INTO payment (trip_id, amount, method, status) "
                    "SELECT trip_id, -1, 'CARD', 'PENDING' FROM trip LIMIT 1"
                )
        except psycopg.errors.CheckViolation:
            rejected = True
        checks.add("PostgreSQL", "CHECK constraint enforced (amount = -1 rejected)",
                   True, rejected)

        restored_trip_ids = {
            row[0] for row in restored.execute("SELECT trip_id FROM trip")
        }
        restored_driver_ids = {
            row[0] for row in restored.execute("SELECT driver_id FROM driver")
        }
        restored_passenger_ids = {
            row[0] for row in restored.execute("SELECT passenger_id FROM passenger")
        }

    return restored_trip_ids, restored_driver_ids, restored_passenger_ids


def validate_mongodb(manifest, checks, trip_ids, driver_ids, passenger_ids):

    client = mongo_admin_client()

    try:
        source = client[MONGO_DB]
        restored = client[MONGO_RESTORE_DB]

        restored_counts = mongo_counts(restored)
        for name, expected in manifest["mongodb"]["source_counts"].items():
            checks.add("MongoDB", f"document count {name}",
                       expected, restored_counts.get(name))

        checks.add("MongoDB", "indexes per collection",
                   manifest["mongodb"]["source_indexes"], mongo_indexes(restored))

        checks.add("MongoDB", "JSON Schema validators present",
                   manifest["mongodb"]["source_validators"], mongo_validators(restored))

        queries = {
            "M-Q1 trip events per type": (
                "trip_events",
                [{"$group": {"_id": "$event_type", "n": {"$sum": 1}}},
                 {"$sort": {"_id": 1}}],
            ),
            "M-Q2 unread notifications per recipient type": (
                "notifications",
                [{"$match": {"status": "UNREAD"}},
                 {"$group": {"_id": "$recipient_type", "n": {"$sum": 1}}},
                 {"$sort": {"_id": 1}}],
            ),
            "M-Q3 last known location of 5 drivers": (
                "driver_locations",
                [{"$sort": {"driver_id": 1, "timestamp": -1}},
                 {"$group": {"_id": "$driver_id",
                             "last": {"$first": "$timestamp"},
                             "availability": {"$first": "$availability"}}},
                 {"$sort": {"_id": 1}},
                 {"$limit": 5}],
            ),
        }

        for name, (collection, pipeline) in queries.items():
            expected = [str(doc) for doc in source[collection].aggregate(pipeline)]
            observed = [str(doc) for doc in restored[collection].aggregate(pipeline)]
            checks.add("MongoDB", f"query result {name}", expected, observed,
                       passed=(expected == observed and len(observed) > 0))

        # The validator is still enforced in the restored database
        rejected = False
        try:
            restored.notifications.insert_one({
                "recipient_type": "PASSENGER",
                "recipient_id": 1,
                "type": "TEST",
                "message": "restore validation",
                "status": "INVALID_STATUS",
                "created_at": utc_now(),
            })
        except WriteError as error:
            rejected = error.code == 121
        checks.add("MongoDB", "validator enforced (invalid status rejected)",
                   True, rejected)

        # Cross-database references between the two restored copies
        missing_trips = [
            value for value in restored.trip_events.distinct("trip_id")
            if value not in trip_ids
        ]
        missing_drivers = [
            value for value in restored.driver_locations.distinct("driver_id")
            if value not in driver_ids
        ]
        missing_recipients = 0
        for recipient_type, valid in (("PASSENGER", passenger_ids),
                                      ("DRIVER", driver_ids)):
            values = restored.notifications.distinct(
                "recipient_id", {"recipient_type": recipient_type}
            )
            missing_recipients += sum(1 for value in values if value not in valid)

        checks.add("Cross-DB", "trip_events.trip_id exists in restored trip",
                   0, len(missing_trips))
        checks.add("Cross-DB", "driver_locations.driver_id exists in restored driver",
                   0, len(missing_drivers))
        checks.add("Cross-DB", "notifications.recipient_id exists in restored "
                   "passenger/driver", 0, missing_recipients)

    finally:
        client.close()


def objectives(manifest, validation_seconds):
    """Compare measured times with the Iteration 1 RTO/RPO."""

    restore = manifest["restore"]
    rows = []

    for dbms, key, restore_key in (
        ("PostgreSQL", "postgresql", "postgresql"),
        ("MongoDB", "mongodb", "mongodb"),
    ):
        observed_rto = restore[restore_key]["total_seconds"] + validation_seconds
        target = TARGETS[dbms]
        rows.append({
            "dbms": dbms,
            "target_rto_minutes": target["rto_minutes"],
            "observed_restore_plus_validation_seconds": round(observed_rto, 3),
            "rto_met": observed_rto <= target["rto_minutes"] * 60,
            "target_rpo_minutes": target["rpo_minutes"],
            "prototype_worst_case_rpo_minutes": PROTOTYPE_BACKUP_INTERVAL_MINUTES,
            "rpo_met": PROTOTYPE_BACKUP_INTERVAL_MINUTES <= target["rpo_minutes"],
            "backup_seconds": manifest[key]["duration_seconds"],
            "backup_size_mib": manifest[key]["size_mib"],
        })

    return rows


def do_validate(backup_id):

    backup_dir = resolve_backup(backup_id)
    manifest = load_manifest(backup_dir)

    if "restore" not in manifest:
        sys.exit("ERROR: this backup was not restored yet. Run the restore step first.")

    print(f"Validation of backup {manifest['backup_id']}")

    checks = Checks()
    start = time.perf_counter()

    trip_ids, driver_ids, passenger_ids = validate_postgresql(manifest, checks)
    validate_mongodb(manifest, checks, trip_ids, driver_ids, passenger_ids)

    validation_seconds = round(time.perf_counter() - start, 3)

    manifest["validation"] = {
        "validated_at_utc": iso(utc_now()),
        "duration_seconds": validation_seconds,
        "result": "PASSED" if checks.passed else "FAILED",
        "checks": checks.items,
        "objectives": objectives(manifest, validation_seconds),
    }
    save_manifest(backup_dir, manifest)

    write_evidence(manifest)

    print(f"Overall result: {manifest['validation']['result']}")
    if not checks.passed:
        raise SystemExit(1)


# ==========================================
# Evidence
# ==========================================

def write_evidence(manifest):

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    (EVIDENCE_DIR / "backup_restore_results.json").write_text(
        json.dumps(manifest, indent=2, default=str), encoding="utf-8"
    )

    pg = manifest["postgresql"]
    mongo = manifest["mongodb"]
    restore = manifest["restore"]
    validation = manifest["validation"]

    lines = [
        "# Backup and restore results",
        "",
        f"- Backup id: `{manifest['backup_id']}`",
        f"- Backup created (UTC): {manifest['created_at_utc']}",
        f"- Restored (UTC): {restore['restored_at_utc']}",
        f"- Validated (UTC): {validation['validated_at_utc']}",
        f"- Tools: {manifest['tool_versions']['pg_dump']}; "
        f"{manifest['tool_versions']['mongodump']}",
        f"- Overall validation result: **{validation['result']}**",
        "",
        "## Backup and restore measurements",
        "",
        "| DBMS | Backup file | Size (MiB) | Backup (s) | Restore tool (s) "
        "| Restore total (s) | Restored into |",
        "|---|---|---:|---:|---:|---:|---|",
        f"| PostgreSQL | `{pg['file']}` | {pg['size_mib']} | {pg['duration_seconds']} "
        f"| {restore['postgresql']['pg_restore_seconds']} "
        f"| {restore['postgresql']['total_seconds']} "
        f"| `{restore['postgresql']['target_database']}` |",
        f"| MongoDB | `{mongo['file']}` | {mongo['size_mib']} | {mongo['duration_seconds']} "
        f"| {restore['mongodb']['mongorestore_seconds']} "
        f"| {restore['mongodb']['total_seconds']} "
        f"| `{restore['mongodb']['target_database']}` |",
        "",
        f"Validation took {validation['duration_seconds']} s.",
        "",
        "## Recovery objectives",
        "",
        "| DBMS | Target RTO | Observed restore + validation | RTO met "
        "| Target RPO | Prototype worst-case RPO | RPO met |",
        "|---|---:|---:|---|---:|---:|---|",
    ]

    for row in validation["objectives"]:
        lines.append(
            f"| {row['dbms']} | {row['target_rto_minutes']} min "
            f"| {row['observed_restore_plus_validation_seconds']} s "
            f"| {'yes' if row['rto_met'] else 'no'} "
            f"| {row['target_rpo_minutes']} min "
            f"| {row['prototype_worst_case_rpo_minutes']} min (daily dump) "
            f"| {'yes' if row['rpo_met'] else 'no'} |"
        )

    lines += [
        "",
        "## Record counts (source at backup time vs restored)",
        "",
        "| DBMS | Table/collection | Source | Restored |",
        "|---|---|---:|---:|",
    ]

    for item in validation["checks"]:
        if item["check"].startswith(("row count", "document count")):
            name = item["check"].split(" ", 2)[-1]
            lines.append(
                f"| {item['dbms']} | {name} | {item['expected']} | {item['observed']} |"
            )

    lines += [
        "",
        "## Validation checks",
        "",
        "| DBMS | Check | Result |",
        "|---|---|---|",
    ]

    for item in validation["checks"]:
        lines.append(f"| {item['dbms']} | {item['check']} | {item['result']} |")

    (EVIDENCE_DIR / "backup_restore_results.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    history = EVIDENCE_DIR / "backup_history.csv"
    new_file = not history.exists()
    with history.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow([
                "backup_id", "pg_size_mib", "pg_backup_s", "pg_restore_total_s",
                "mongo_size_mib", "mongo_backup_s", "mongo_restore_total_s",
                "validation_s", "result",
            ])
        writer.writerow([
            manifest["backup_id"],
            pg["size_mib"], pg["duration_seconds"], restore["postgresql"]["total_seconds"],
            mongo["size_mib"], mongo["duration_seconds"], restore["mongodb"]["total_seconds"],
            validation["duration_seconds"], validation["result"],
        ])

    print(f"Evidence written to {EVIDENCE_DIR}")


# ==========================================
# Retention (local prototype)
# ==========================================

def do_prune(keep):
    backups = list_backups()
    old = backups[:-keep] if keep > 0 else backups
    for backup_id in old:
        shutil.rmtree(BACKUP_ROOT / backup_id)
        print(f"  removed {backup_id}")
    print(f"Kept {min(len(backups), keep)} backup(s).")


def do_list():
    backups = list_backups()
    if not backups:
        print("No backups found.")
    for backup_id in backups:
        manifest = load_manifest(BACKUP_ROOT / backup_id)
        status = manifest.get("validation", {}).get("result", "not validated")
        print(
            f"{backup_id}  pg={manifest['postgresql']['size_mib']} MiB  "
            f"mongo={manifest['mongodb']['size_mib']} MiB  {status}"
        )


# ==========================================
# Main
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="TVDE backup, restore and validation (PostgreSQL + MongoDB)."
    )
    parser.add_argument(
        "action",
        choices=["backup", "restore", "validate", "all", "list", "prune"],
    )
    parser.add_argument("--backup-id", help="Default: the most recent backup.")
    parser.add_argument("--keep", type=int, default=7,
                        help="prune: number of recent backups to keep (default 7).")
    args = parser.parse_args()

    if args.action == "backup":
        do_backup()
    elif args.action == "restore":
        do_restore(args.backup_id)
    elif args.action == "validate":
        do_validate(args.backup_id)
    elif args.action == "all":
        backup_id = do_backup()
        do_restore(backup_id)
        do_validate(backup_id)
    elif args.action == "list":
        do_list()
    elif args.action == "prune":
        do_prune(args.keep)


if __name__ == "__main__":
    main()
