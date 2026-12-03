# ADMBD 2026/2027
# Group 17
# TVDE - Database Statistics

import argparse
import csv
import json

from datetime import datetime, timezone

from psycopg import sql
from psycopg.rows import dict_row

from seed_config import (
    PROJECT_ROOT,
    PROFILES,
    get_postgres_connection,
    get_mongo_client,
    get_mongo_database
)


POSTGRES_TABLES = [
    "passenger",
    "driver",
    "vehicle",
    "driver_vehicle",
    "trip",
    "payment",
    "rating"
]

MONGO_COLLECTIONS = [
    "driver_locations",
    "trip_events",
    "notifications"
]

# ==========================================
# Storage conversion
# ==========================================

def to_mib(value):

    return round(
        value / (1024 * 1024),
        3
    )
    

# ==========================================
# PostgreSQL statistics
# ==========================================

def collect_postgresql_stats():

    tables = []

    with get_postgres_connection() as conn:

        with conn.cursor(
            row_factory=dict_row
        ) as cur:

            cur.execute("""
                SELECT
                    current_database() AS database,
                    version() AS version,
                    pg_database_size(
                        current_database()
                    ) AS size_bytes
            """)

            database_stats = cur.fetchone()

            for table in POSTGRES_TABLES:

                cur.execute(
                    sql.SQL("""
                        SELECT COUNT(*) AS records
                        FROM public.{}
                    """).format(
                        sql.Identifier(table)
                    )
                )

                records = cur.fetchone()["records"]

                cur.execute("""
                    SELECT
                        pg_table_size(
                            %s::regclass
                        ) AS storage_bytes,

                        pg_indexes_size(
                            %s::regclass
                        ) AS indexes_bytes,

                        pg_total_relation_size(
                            %s::regclass
                        ) AS total_bytes
                """, (
                    f"public.{table}",
                    f"public.{table}",
                    f"public.{table}"
                ))

                sizes = cur.fetchone()

                tables.append({
                    "dbms": "PostgreSQL",
                    "entity": table,
                    "records": records,
                    "logical_bytes": None,
                    "storage_bytes":
                        sizes["storage_bytes"],
                    "indexes_bytes":
                        sizes["indexes_bytes"],
                    "total_bytes":
                        sizes["total_bytes"]
                })

            cur.execute("""
                SELECT
                    status,
                    COUNT(*) AS total
                FROM trip
                GROUP BY status
                ORDER BY status
            """)

            trip_distribution = cur.fetchall()

            cur.execute("""
                SELECT
                    method,
                    status,
                    COUNT(*) AS total
                FROM payment
                GROUP BY method, status
                ORDER BY method, status
            """)

            payment_distribution = cur.fetchall()

            cur.execute("""
                SELECT
                    score,
                    COUNT(*) AS total
                FROM rating
                GROUP BY score
                ORDER BY score
            """)

            rating_distribution = cur.fetchall()

            cur.execute("""
                SELECT
                    relname AS table_name,
                    indexrelname AS index_name,
                    pg_relation_size(
                        indexrelid
                    ) AS size_bytes
                FROM pg_stat_user_indexes
                WHERE schemaname = 'public'
                ORDER BY relname, indexrelname
            """)

            indexes = cur.fetchall()

    return {
        "database": database_stats,
        "tables": tables,
        "indexes": indexes,
        "trip_distribution": trip_distribution,
        "payment_distribution":
            payment_distribution,
        "rating_distribution": rating_distribution
    }


# ==========================================
# MongoDB statistics
# ==========================================

def collect_mongodb_stats():

    collections = []

    with get_mongo_client() as client:

        client.admin.command("ping")

        db = get_mongo_database(client)

        stats = db.command(
            "dbStats",
            scale=1
        )

        database_stats = {
            "database": db.name,
            "version": client.server_info()["version"],
            "collections": stats["collections"],
            "documents": stats["objects"],
            "logical_bytes": stats["dataSize"],
            "storage_bytes": stats["storageSize"],
            "indexes_bytes": stats["indexSize"],
            "total_bytes": stats["totalSize"]
        }

        for name in MONGO_COLLECTIONS:

            collection = db[name]

            if name not in db.list_collection_names():

                raise RuntimeError(
                    f"Collection not found: {name}"
                )

            records = collection.count_documents({})

            storage_stats = list(
                collection.aggregate([
                    {
                        "$collStats": {
                            "storageStats": {
                                "scale": 1
                            }
                        }
                    }
                ])
            )

            if len(storage_stats) != 1:

                raise RuntimeError(
                    "Expected a standalone MongoDB instance."
                )

            sizes = storage_stats[0]["storageStats"]

            collections.append({
                "dbms": "MongoDB",
                "entity": name,
                "records": records,
                "logical_bytes": sizes["size"],
                "storage_bytes": sizes["storageSize"],
                "indexes_bytes": sizes["totalIndexSize"],
                "total_bytes": sizes["totalSize"],
                "number_of_indexes": sizes["nindexes"],
                "index_sizes": sizes["indexSizes"]
            })

        event_distribution = list(
            db.trip_events.aggregate([
                {
                    "$group": {
                        "_id": "$event_type",
                        "total": {"$sum": 1}
                    }
                },
                {
                    "$sort": {
                        "_id": 1
                    }
                }
            ])
        )

        availability_distribution = list(
            db.driver_locations.aggregate([
                {
                    "$group": {
                        "_id": "$availability",
                        "total": {"$sum": 1}
                    }
                },
                {
                    "$sort": {
                        "_id": 1
                    }
                }
            ])
        )

        notification_distribution = list(
            db.notifications.aggregate([
                {
                    "$group": {
                        "_id": "$status",
                        "total": {"$sum": 1}
                    }
                },
                {
                    "$sort": {
                        "_id": 1
                    }
                }
            ])
        )

    return {
        "database": database_stats,
        "collections": collections,
        "event_distribution": event_distribution,
        "availability_distribution":
            availability_distribution,
        "notification_distribution":
            notification_distribution
    }


# ==========================================
# Expected dataset volumes
# ==========================================

def expected_counts(profile):

    config = PROFILES[profile]

    quantity = config["trips"]

    desired_active = (
        quantity * 3 // 100
        + quantity * 2 // 100
        + quantity // 100
    )

    active_total = min(
        desired_active,
        config["drivers"],
        config["vehicles"]
    )

    in_progress = active_total * 3 // 6
    assigned = active_total * 2 // 6
    arriving = active_total - in_progress - assigned

    cancelled = quantity * 12 // 100
    requested = quantity * 2 // 100

    completed = (
        quantity
        - active_total
        - cancelled
        - requested
    )

    expected_events = (
        requested
        + assigned * 2
        + arriving * 3
        + in_progress * 4
        + completed * 6
        + cancelled * 2
    )

    return {
        "passenger": config["passengers"],
        "driver": config["drivers"],
        "vehicle": config["vehicles"],
        "driver_vehicle": min(
            config["drivers"],
            config["vehicles"]
        ),
        "trip": quantity,
        "payment": completed,
        "rating": round(completed * 1.5),
        "driver_locations": config["locations"],
        "trip_events": expected_events,
        "notifications": quantity + completed
    }


# ==========================================
# Display dataset statistics
# ==========================================

def display_statistics(
    postgresql,
    mongodb,
    expected
):

    print("\nPOSTGRESQL DATABASE")

    print(
        "Database:",
        postgresql["database"]["database"]
    )

    print(
        "Total database size:",
        to_mib(
            postgresql["database"]["size_bytes"]
        ),
        "MiB"
    )

    print("\nMONGODB DATABASE")

    print(
        "Database:",
        mongodb["database"]["database"]
    )

    print(
        "Logical data size:",
        to_mib(
            mongodb["database"]["logical_bytes"]
        ),
        "MiB"
    )

    print(
        "Allocated storage:",
        to_mib(
            mongodb["database"]["storage_bytes"]
        ),
        "MiB"
    )

    print(
        "Index size:",
        to_mib(
            mongodb["database"]["indexes_bytes"]
        ),
        "MiB"
    )

    print(
        "Total allocated size:",
        to_mib(
            mongodb["database"]["total_bytes"]
        ),
        "MiB"
    )

    rows = (
        postgresql["tables"]
        + mongodb["collections"]
    )

    print("\nDATASET STATISTICS")
    print("-" * 115)

    print(
        f"{'DBMS':<12}"
        f"{'Entity':<20}"
        f"{'Expected':>12}"
        f"{'Actual':>12}"
        f"{'Storage MiB':>14}"
        f"{'Index MiB':>12}"
        f"{'Total MiB':>12}"
    )

    print("-" * 115)

    for row in rows:

        print(
            f"{row['dbms']:<12}"
            f"{row['entity']:<20}"
            f"{expected[row['entity']]:>12}"
            f"{row['records']:>12}"
            f"{to_mib(row['storage_bytes']):>14.3f}"
            f"{to_mib(row['indexes_bytes']):>12.3f}"
            f"{to_mib(row['total_bytes']):>12.3f}"
        )

    print("-" * 115)

    print("\nPOSTGRESQL TRIP DISTRIBUTION")

    for item in postgresql["trip_distribution"]:

        print(
            item["status"],
            item["total"]
        )

    print("\nMONGODB EVENT DISTRIBUTION")

    for item in mongodb["event_distribution"]:

        print(
            item["_id"],
            item["total"]
        )

    return rows


# ==========================================
# Export database statistics
# ==========================================

def export_statistics(
    profile,
    postgresql,
    mongodb,
    rows,
    expected
):

    output_dir = (
        PROJECT_ROOT
        / "evidence"
        / "schema_and_seeding"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    json_path = (
        output_dir
        / "41_database_statistics.json"
    )

    csv_path = (
        output_dir
        / "42_database_statistics.csv"
    )

    markdown_path = (
        output_dir
        / "43_database_statistics.md"
    )

    measured_at = datetime.now(
        timezone.utc
    ).isoformat()

    # JSON export

    with json_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            {
                "measured_at": measured_at,
                "profile": profile,
                "expected_counts": expected,
                "postgresql": postgresql,
                "mongodb": mongodb
            },
            file,
            indent=4,
            default=str
        )

    # CSV export

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "DBMS",
            "Entity",
            "Expected Records",
            "Actual Records",
            "Logical Size (MiB)",
            "Allocated Storage (MiB)",
            "Index Size (MiB)",
            "Total Size (MiB)"
        ])

        for row in rows:

            logical_size = (
                to_mib(row["logical_bytes"])
                if row["logical_bytes"] is not None
                else "N/A"
            )

            writer.writerow([
                row["dbms"],
                row["entity"],
                expected[row["entity"]],
                row["records"],
                logical_size,
                to_mib(row["storage_bytes"]),
                to_mib(row["indexes_bytes"]),
                to_mib(row["total_bytes"])
            ])

    # Markdown export

    with markdown_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        file.write(
            "# Database Statistics\n\n"
        )

        file.write(
            f"Dataset profile: {profile}\n\n"
        )

        file.write(
            f"Measurement time: {measured_at}\n\n"
        )

        pg_size = to_mib(
            postgresql["database"]["size_bytes"]
        )

        mongo_logical = to_mib(
            mongodb["database"]["logical_bytes"]
        )

        mongo_storage = to_mib(
            mongodb["database"]["storage_bytes"]
        )

        mongo_indexes = to_mib(
            mongodb["database"]["indexes_bytes"]
        )

        mongo_total = to_mib(
            mongodb["database"]["total_bytes"]
        )

        file.write(
            f"- PostgreSQL database size: "
            f"{pg_size:.3f} MiB\n"
        )

        file.write(
            f"- MongoDB logical data size: "
            f"{mongo_logical:.3f} MiB\n"
        )

        file.write(
            f"- MongoDB allocated storage: "
            f"{mongo_storage:.3f} MiB\n"
        )

        file.write(
            f"- MongoDB index size: "
            f"{mongo_indexes:.3f} MiB\n"
        )

        file.write(
            f"- MongoDB total allocated size: "
            f"{mongo_total:.3f} MiB\n\n"
        )

        file.write(
            "| DBMS | Table/Collection | "
            "Expected Records | Actual Records | "
            "Logical MiB | Storage MiB | "
            "Index MiB | Total MiB |\n"
        )

        file.write(
            "|---|---|---:|---:|---:|---:|---:|---:|\n"
        )

        for row in rows:

            logical_size = (
                f"{to_mib(row['logical_bytes']):.3f}"
                if row["logical_bytes"] is not None
                else "N/A"
            )

            file.write(
                f"| {row['dbms']} "
                f"| {row['entity']} "
                f"| {expected[row['entity']]} "
                f"| {row['records']} "
                f"| {logical_size} "
                f"| {to_mib(row['storage_bytes']):.3f} "
                f"| {to_mib(row['indexes_bytes']):.3f} "
                f"| {to_mib(row['total_bytes']):.3f} |\n"
            )

        file.write(
            "\nExpected rating counts are estimates. "
            "All actual counts and sizes were obtained "
            "from the database servers.\n"
        )

    print("\nEvidence files generated:")

    print(json_path)
    print(csv_path)
    print(markdown_path)


# ==========================================
# Main statistics collection
# ==========================================

def main(profile):

    print("=" * 60)
    print("TVDE Database Statistics")
    print(f"Dataset profile: {profile}")
    print("=" * 60)

    expected = expected_counts(profile)

    postgresql = collect_postgresql_stats()

    mongodb = collect_mongodb_stats()

    rows = display_statistics(
        postgresql,
        mongodb,
        expected
    )

    export_statistics(
        profile,
        postgresql,
        mongodb,
        rows,
        expected
    )

    print("\nStatistics collected successfully.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--profile",
        choices=PROFILES.keys(),
        required=True
    )

    args = parser.parse_args()

    main(args.profile)