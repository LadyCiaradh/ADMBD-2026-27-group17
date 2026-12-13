# ADMBD 2026/2027
# Group 17
# TVDE - Controlled data-loss and recovery drill (Part 6)
#
# Builds a disposable copy of both databases from a backup, simulates an
# accidental deletion, detects it, recovers the lost data from the backup
# and validates the result. The main databases (tvde, tvde_operations)
# are never touched.
#
#   python scripts/recovery_drill.py [--backup-id ID] [--keep]
#
# Run "python scripts/backup_restore.py backup" first.
# Evidence goes to evidence/incident_response/.

import argparse
import json
import subprocess
import sys
import time
import uuid

from pathlib import Path

from bson.int64 import Int64
from psycopg import sql

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backup_restore import (  # noqa: E402
    MONGO_CONTAINER,
    PG_CONTAINER,
    PROJECT_ROOT,
    iso,
    load_manifest,
    mongo_admin_client,
    pg_admin_psql,
    pg_connect,
    resolve_backup,
    restore_mongodb,
    restore_postgresql,
    utc_now,
    verify_checksums,
)


DRILL_PG = "tvde_drill"
STAGING_PG = "tvde_drill_staging"
DRILL_MONGO = "tvde_operations_drill"
STAGING_MONGO = "tvde_operations_drill_staging"

EVIDENCE_DIR = PROJECT_ROOT / "evidence" / "incident_response"

RUN_ID = uuid.uuid4().hex[:12]
POST_BACKUP_EVENTS = 3

PAYMENT_COLUMNS = [
    "payment_id", "trip_id", "amount", "method", "status",
    "provider_reference", "created_at", "paid_at",
]

TIMELINE = []
START = time.perf_counter()


def step(phase, description, **data):
    moment = utc_now()
    entry = {
        "time_utc": iso(moment),
        "elapsed_s": round(time.perf_counter() - START, 3),
        "phase": phase,
        "description": description,
        **data,
    }
    TIMELINE.append(entry)
    print(f"[{entry['elapsed_s']:>8.3f}s] {phase}: {description}")
    return moment


# ==========================================
# Helpers
# ==========================================

def payment_fingerprint(conn, since):
    """Count, total and hash of the payments created since a date."""
    row = conn.execute(
        """
        SELECT count(*),
               coalesce(sum(amount), 0),
               md5(coalesce(string_agg(
                   concat_ws(':', payment_id, trip_id, amount, method, status,
                             provider_reference, created_at, paid_at),
                   ',' ORDER BY payment_id), ''))
        FROM payment
        WHERE created_at >= %s
        """,
        (since,),
    ).fetchone()
    return {"rows": row[0], "total_amount": str(row[1]), "md5": row[2]}


def audit_table_exists(conn):
    return conn.execute(
        "SELECT to_regclass('public.audit_records') IS NOT NULL"
    ).fetchone()[0]


# ==========================================
# Drill
# ==========================================

def run_drill(backup_id, keep):

    backup_dir = resolve_backup(backup_id)
    manifest = load_manifest(backup_dir)
    verify_checksums(backup_dir, manifest)

    step("0. Preparation",
         f"Build disposable environment from backup {manifest['backup_id']}",
         backup_id=manifest["backup_id"])

    pg_prepare = restore_postgresql(backup_dir, DRILL_PG)
    mongo_prepare = restore_mongodb(backup_dir, DRILL_MONGO)

    step("0. Preparation", f"Disposable copies ready: {DRILL_PG}, {DRILL_MONGO}",
         pg_seconds=pg_prepare["total_seconds"],
         mongo_seconds=mongo_prepare["total_seconds"])

    client = mongo_admin_client()
    drill_mongo = client[DRILL_MONGO]

    with pg_connect(DRILL_PG) as conn:
        conn.autocommit = True

        has_audit = audit_table_exists(conn)

        # Affected period: the most recent month of payments
        since = conn.execute(
            "SELECT date_trunc('month', max(created_at)) FROM payment"
        ).fetchone()[0]

        baseline_payments = payment_fingerprint(conn, since)
        total_payments = conn.execute("SELECT count(*) FROM payment").fetchone()[0]
        affected_trips = [
            row[0] for row in conn.execute(
                "SELECT trip_id FROM payment WHERE created_at >= %s ORDER BY trip_id",
                (since,),
            )
        ]

    baseline_events = drill_mongo.trip_events.count_documents(
        {"trip_id": {"$in": affected_trips}}
    )
    total_events = drill_mongo.trip_events.count_documents({})

    step("1. Baseline",
         f"Payments since {since.date()}: {baseline_payments['rows']}; "
         f"trip events of those trips: {baseline_events}",
         period_start=iso(since),
         payments=baseline_payments,
         total_payments=total_payments,
         trip_events=baseline_events,
         total_trip_events=total_events)

    # Writes made after the backup. They are not in any backup, so they
    # show what an RPO gap means in practice.
    post_backup = [
        {
            "trip_id": Int64(trip_id),
            "event_type": "DRILL_POST_BACKUP_NOTE",
            "timestamp": utc_now(),
            "metadata": {"drill_run": RUN_ID},
        }
        for trip_id in affected_trips[:POST_BACKUP_EVENTS]
    ]
    drill_mongo.trip_events.insert_many(post_backup)

    step("1. Baseline",
         f"{len(post_backup)} trip events written after the backup (not protected by it)")

    # ------------------------------------------
    # Incident
    # ------------------------------------------

    incident_at = step(
        "2. Incident",
        "Operator runs a clean-up meant for a test database against the "
        "drill database: DELETE FROM payment WHERE created_at >= period start; "
        "trip_events of the same trips deleted in MongoDB",
    )

    with pg_connect(DRILL_PG) as conn:
        conn.execute("SET application_name = 'tvde_drill_operator'")
        deleted_payments = conn.execute(
            "DELETE FROM payment WHERE created_at >= %s", (since,)
        ).rowcount
        conn.commit()

    deleted_events = drill_mongo.trip_events.delete_many(
        {"trip_id": {"$in": affected_trips}}
    ).deleted_count

    step("2. Incident",
         f"Deleted {deleted_payments} payments and {deleted_events} trip events",
         deleted_payments=deleted_payments,
         deleted_trip_events=deleted_events)

    # ------------------------------------------
    # Detection
    # ------------------------------------------

    with pg_connect(DRILL_PG) as conn:
        if has_audit:
            audit_rows = conn.execute(
                """
                SELECT actor, operation, count(*),
                       min(occurred_at), max(occurred_at), min(session_id)
                FROM audit_records
                WHERE table_name = 'payment' AND operation = 'DELETE'
                  AND occurred_at >= %s
                GROUP BY actor, operation
                """,
                (incident_at,),
            ).fetchall()
            detection_pg = [
                {
                    "actor": r[0], "operation": r[1], "rows": r[2],
                    "first": iso(r[3]), "last": iso(r[4]), "session_id": r[5],
                }
                for r in audit_rows
            ]
        else:
            detection_pg = "audit_records not installed (run 09_logging_audit.sql)"

        current_payments = conn.execute("SELECT count(*) FROM payment").fetchone()[0]

    current_events = drill_mongo.trip_events.count_documents({})

    detected_at = step(
        "3. Detection",
        f"PostgreSQL audit trail shows bulk DELETE on payment; payment count "
        f"{total_payments} -> {current_payments}; MongoDB trip_events count "
        f"{total_events + len(post_backup)} -> {current_events}",
        postgresql_audit=detection_pg,
        payment_count_after=current_payments,
        trip_events_count_after=current_events,
    )

    # ------------------------------------------
    # Assessment and containment
    # ------------------------------------------

    step("4. Assessment",
         f"Scope: payments created since {since.date()} and the trip events of "
         f"those trips. Source for recovery: backup {manifest['backup_id']}. "
         f"Changes made after the backup cannot come from it.")

    with pg_connect(DRILL_PG) as conn:
        conn.execute("REVOKE INSERT, UPDATE ON payment FROM tvde_app_rw")
        conn.commit()

    step("5. Containment",
         "Application writes to payment suspended in the drill database "
         "(REVOKE INSERT, UPDATE FROM tvde_app_rw). MongoDB: the trip_events "
         "writer would be stopped at the application level")

    # ------------------------------------------
    # Recovery: restore to a staging copy, then copy back only what was lost
    # ------------------------------------------

    recovery_started = step("6. Recovery", "Restore the backup into staging copies")

    pg_staging = restore_postgresql(backup_dir, STAGING_PG)
    mongo_staging = restore_mongodb(backup_dir, STAGING_MONGO, collections=["trip_events"])

    insert_payment = sql.SQL("INSERT INTO payment ({}) VALUES ({})").format(
        sql.SQL(", ").join(sql.Identifier(c) for c in PAYMENT_COLUMNS),
        sql.SQL(", ").join(sql.Placeholder() for _ in PAYMENT_COLUMNS),
    )

    with pg_connect(STAGING_PG) as staging, pg_connect(DRILL_PG) as drill:
        rows = staging.execute(
            sql.SQL("SELECT {} FROM payment WHERE created_at >= %s "
                    "ORDER BY payment_id").format(
                sql.SQL(", ").join(sql.Identifier(c) for c in PAYMENT_COLUMNS)
            ),
            (since,),
        ).fetchall()

        present = {
            row[0] for row in drill.execute(
                "SELECT payment_id FROM payment WHERE created_at >= %s", (since,)
            )
        }
        missing = [row for row in rows if row[0] not in present]

        drill.execute("SET application_name = 'tvde_drill_recovery'")
        with drill.cursor() as cur:
            cur.executemany(insert_payment, missing)
        drill.commit()

    staging_events = list(
        client[STAGING_MONGO].trip_events.find({"trip_id": {"$in": affected_trips}})
    )
    present_ids = set(
        drill_mongo.trip_events.distinct(
            "_id", {"_id": {"$in": [doc["_id"] for doc in staging_events]}}
        )
    )
    to_insert = [doc for doc in staging_events if doc["_id"] not in present_ids]
    if to_insert:
        drill_mongo.trip_events.insert_many(to_insert, ordered=False)

    with pg_connect(DRILL_PG) as conn:
        # Same privileges as 08_security_roles.sql (UPDATE only on 3 columns)
        conn.execute("GRANT INSERT ON payment TO tvde_app_rw")
        conn.execute(
            "GRANT UPDATE (status, provider_reference, paid_at) ON payment TO tvde_app_rw"
        )
        conn.commit()

    recovered_at = step(
        "6. Recovery",
        f"Re-inserted {len(missing)} payments and {len(to_insert)} trip events "
        f"from the backup; original privileges restored",
        staging_pg_seconds=pg_staging["total_seconds"],
        staging_mongo_seconds=mongo_staging["total_seconds"],
        recovered_payments=len(missing),
        recovered_trip_events=len(to_insert),
    )

    # ------------------------------------------
    # Validation
    # ------------------------------------------

    with pg_connect(DRILL_PG) as conn:
        after_payments = payment_fingerprint(conn, since)
        orphans = conn.execute(
            "SELECT count(*) FROM payment p LEFT JOIN trip t USING (trip_id) "
            "WHERE t.trip_id IS NULL"
        ).fetchone()[0]
        drill_trip_ids = {row[0] for row in conn.execute("SELECT trip_id FROM trip")}
        total_after = conn.execute("SELECT count(*) FROM payment").fetchone()[0]

    events_after = drill_mongo.trip_events.count_documents(
        {"trip_id": {"$in": affected_trips}, "event_type": {"$ne": "DRILL_POST_BACKUP_NOTE"}}
    )
    post_backup_left = drill_mongo.trip_events.count_documents(
        {"metadata.drill_run": RUN_ID}
    )
    missing_trip_refs = sum(
        1 for value in drill_mongo.trip_events.distinct("trip_id")
        if value not in drill_trip_ids
    )

    checks = [
        ("Payments of the period equal the baseline (count, total, md5)",
         baseline_payments, after_payments),
        ("Total payment count equals the baseline", total_payments, total_after),
        ("Payments without trip", 0, orphans),
        ("Trip events of the affected trips equal the backup state",
         baseline_events, events_after),
        ("trip_events.trip_id exists in drill trip table", 0, missing_trip_refs),
    ]
    results = [
        {"check": name, "expected": exp, "observed": obs,
         "result": "PASS" if exp == obs else "FAIL"}
        for name, exp, obs in checks
    ]
    for item in results:
        print(f"  [{item['result']}] {item['check']}")

    validated_at = step(
        "7. Validation",
        f"{sum(r['result'] == 'PASS' for r in results)}/{len(results)} checks passed. "
        f"Lost (written after the backup): {POST_BACKUP_EVENTS - post_backup_left} "
        f"of {POST_BACKUP_EVENTS} post-backup trip events",
        lost_post_backup_events=POST_BACKUP_EVENTS - post_backup_left,
    )

    # Recovery records left by the audit trigger (for element 4 / evidence)
    with pg_connect(DRILL_PG) as conn:
        audit_summary = []
        if has_audit:
            audit_summary = [
                {"actor": r[0], "operation": r[1], "rows": r[2],
                 "first": iso(r[3]), "last": iso(r[4])}
                for r in conn.execute(
                    """
                    SELECT actor, operation, count(*), min(occurred_at), max(occurred_at)
                    FROM audit_records
                    WHERE table_name = 'payment' AND occurred_at >= %s
                    GROUP BY actor, operation ORDER BY min(occurred_at)
                    """,
                    (incident_at,),
                )
            ]

    client.close()

    collect_logs(incident_at)

    if not keep:
        cleanup()
        step("8. Clean-up", "Disposable databases dropped")
    else:
        step("8. Clean-up", "Disposable databases kept (--keep)")

    passed = all(item["result"] == "PASS" for item in results)

    summary = {
        "run_id": RUN_ID,
        "backup_id": manifest["backup_id"],
        "backup_created_at_utc": manifest["created_at_utc"],
        "scenario": "Accidental bulk deletion of recent payments (PostgreSQL) and "
                    "related trip events (MongoDB) in a disposable environment",
        "environment": {
            "postgresql": [DRILL_PG, STAGING_PG],
            "mongodb": [DRILL_MONGO, STAGING_MONGO],
        },
        "incident_at_utc": iso(incident_at),
        "detected_at_utc": iso(detected_at),
        "recovery_started_at_utc": iso(recovery_started),
        "recovered_at_utc": iso(recovered_at),
        "validated_at_utc": iso(validated_at),
        "elapsed_detection_to_validated_s": round(
            (validated_at - detected_at).total_seconds(), 3),
        "elapsed_incident_to_validated_s": round(
            (validated_at - incident_at).total_seconds(), 3),
        "result": "PASSED" if passed else "FAILED",
        "checks": results,
        "audit_trail_summary": audit_summary,
        "timeline": TIMELINE,
    }

    write_evidence(summary)
    print(f"Drill result: {summary['result']}")

    if not passed:
        raise SystemExit(1)


# ==========================================
# Logs and clean-up
# ==========================================

def collect_logs(since):
    """Server log lines of the drill window (shared with element 4)."""

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    for container, filename, marker in (
        (PG_CONTAINER, "drill_postgresql_log.txt", "tvde_drill"),
        (MONGO_CONTAINER, "drill_mongodb_log.txt", DRILL_MONGO),
    ):
        result = subprocess.run(
            ["docker", "logs", "--timestamps", "--since", iso(since), container],
            capture_output=True, text=True,
        )
        lines = [
            line for line in (result.stdout + result.stderr).splitlines()
            if marker in line
        ]
        (EVIDENCE_DIR / filename).write_text(
            "\n".join(lines[-300:]) + "\n", encoding="utf-8"
        )


def cleanup():
    for name in (DRILL_PG, STAGING_PG):
        pg_admin_psql(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
    client = mongo_admin_client()
    try:
        for name in (DRILL_MONGO, STAGING_MONGO):
            client.drop_database(name)
    finally:
        client.close()


def write_evidence(summary):

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    (EVIDENCE_DIR / "recovery_drill_results.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8"
    )

    lines = [
        "# Controlled data-loss and recovery drill",
        "",
        f"- Run id: `{summary['run_id']}`",
        f"- Backup used: `{summary['backup_id']}` (created {summary['backup_created_at_utc']})",
        f"- Scenario: {summary['scenario']}",
        f"- Disposable databases: {', '.join(summary['environment']['postgresql'])} "
        f"(PostgreSQL); {', '.join(summary['environment']['mongodb'])} (MongoDB)",
        f"- Incident → validated: **{summary['elapsed_incident_to_validated_s']} s**",
        f"- Detection → validated: **{summary['elapsed_detection_to_validated_s']} s**",
        f"- Result: **{summary['result']}**",
        "",
        "## Timeline (UTC)",
        "",
        "| Time | Elapsed (s) | Phase | What happened |",
        "|---|---:|---|---|",
    ]
    for entry in summary["timeline"]:
        lines.append(
            f"| {entry['time_utc']} | {entry['elapsed_s']} | {entry['phase']} "
            f"| {entry['description']} |"
        )

    lines += ["", "## Validation", "", "| Check | Expected | Observed | Result |",
              "|---|---|---|---|"]
    for item in summary["checks"]:
        lines.append(
            f"| {item['check']} | `{item['expected']}` | `{item['observed']}` "
            f"| {item['result']} |"
        )

    lines += ["", "## Audit trail during the drill (PostgreSQL `audit_records`)", "",
              "| Actor | Operation | Rows | First | Last |", "|---|---|---:|---|---|"]
    for row in summary["audit_trail_summary"]:
        lines.append(
            f"| {row['actor']} | {row['operation']} | {row['rows']} "
            f"| {row['first']} | {row['last']} |"
        )

    (EVIDENCE_DIR / "recovery_drill_results.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print(f"Evidence written to {EVIDENCE_DIR}")


def main():
    parser = argparse.ArgumentParser(
        description="Controlled data-loss and recovery drill (disposable databases)."
    )
    parser.add_argument("--backup-id", help="Default: the most recent backup.")
    parser.add_argument("--keep", action="store_true",
                        help="Keep the disposable databases for inspection.")
    args = parser.parse_args()
    run_drill(args.backup_id, args.keep)


if __name__ == "__main__":
    main()
