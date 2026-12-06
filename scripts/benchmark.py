# ADMBD 2026/2027
# Group 17
# TVDE - Query Testing and Server Tuning Benchmark
#
# Usage (from the repository root, after seeding):
#
#   python scripts/benchmark.py --phase baseline   # without Part 2 indexes
#   python scripts/benchmark.py --phase indexed    # after 06_indexes.sql / 05_indexes.js
#   python scripts/benchmark.py --phase settings   # server settings, indexes present
#   python scripts/benchmark.py --report           # comparison tables (Markdown)
#
# The script does not modify the dataset: write workloads are rolled
# back (PostgreSQL) or deleted afterwards (MongoDB), and every server
# setting changed during an experiment is restored before exiting.

import argparse
import ctypes
import json
import platform
import random
import statistics
import subprocess
import sys
import time

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from bson import ObjectId
from pymongo import WriteConcern

from seed_config import (
    PROJECT_ROOT,
    CITIES,
    SEED,
    get_postgres_connection,
    get_mongo_client,
    get_mongo_database
)


EVIDENCE_DIR = PROJECT_ROOT / "evidence" / "query_tuning"

PARAMETER_SETS = 10

WRITE_BATCH = 5000

SINGLE_WRITES = 500


# Indexes created by database/postgresql/06_indexes.sql
POSTGRES_INDEXES = [
    "idx_trip_passenger_requested",
    "idx_trip_driver_requested",
    "idx_trip_completed_at",
    "idx_trip_requested_queue",
    "idx_driver_vehicle_lookup"
]

# Indexes created by database/mongodb/05_indexes.js
MONGO_INDEXES = {
    "trip_events": ["idx_trip_timeline"],
    "notifications": ["idx_recipient_inbox"],
    "driver_locations": [
        "idx_driver_latest",
        "idx_available_time_location"
    ]
}


# ==========================================
# PostgreSQL operations under test
# (identical to database/postgresql/05_operations.sql)
# ==========================================

POSTGRES_QUERIES = {

    "P1": {
        "title": "Passenger trip history (latest 20 trips)",
        "sql": """
            SELECT trip_id, status, requested_at,
                   driver_id, estimated_price, final_price
            FROM trip
            WHERE passenger_id = %s
            ORDER BY requested_at DESC
            LIMIT 20
        """
    },

    "P2": {
        "title": "Weekly driver revenue ranking (join + aggregation)",
        "sql": """
            SELECT t.driver_id,
                   COUNT(*) AS completed_trips,
                   SUM(p.amount) AS revenue,
                   ROUND(AVG(p.amount), 2) AS average_fare
            FROM trip t
            JOIN payment p ON p.trip_id = t.trip_id
            WHERE t.status = 'COMPLETED'
              AND t.completed_at >= %s
              AND t.completed_at < %s
              AND p.status = 'PAID'
            GROUP BY t.driver_id
            ORDER BY revenue DESC, t.driver_id
            LIMIT 10
        """
    },

    "P3": {
        "title": "Pending trip requests in an area (dispatch queue)",
        "sql": """
            SELECT trip_id, passenger_id, requested_at,
                   pickup_latitude, pickup_longitude,
                   estimated_price
            FROM trip
            WHERE status = 'REQUESTED'
              AND pickup_latitude BETWEEN %s AND %s
              AND pickup_longitude BETWEEN %s AND %s
            ORDER BY requested_at
            LIMIT 20
        """
    },

    "P4": {
        "title": "Top-rated drivers (3-table join + HAVING)",
        "sql": """
            SELECT d.driver_id, d.first_name, d.last_name,
                   ROUND(AVG(r.score), 2) AS average_score,
                   COUNT(*) AS ratings
            FROM rating r
            JOIN trip t ON t.trip_id = r.trip_id
            JOIN driver d ON d.driver_id = t.driver_id
            WHERE r.rater_type = 'PASSENGER'
            GROUP BY d.driver_id, d.first_name, d.last_name
            HAVING COUNT(*) >= %s
            ORDER BY average_score DESC, ratings DESC, d.driver_id
            LIMIT 10
        """
    }
}


# ==========================================
# Generic helpers
# ==========================================

def summarize(samples):

    ordered = sorted(samples)

    if len(ordered) >= 2:
        q1, _, q3 = statistics.quantiles(
            ordered, n=4, method="inclusive"
        )
        stdev = statistics.stdev(ordered)
    else:
        q1 = q3 = ordered[0]
        stdev = 0.0

    median = statistics.median(ordered)

    return {
        "runs": len(ordered),
        "median_ms": round(median, 3),
        "q1_ms": round(q1, 3),
        "q3_ms": round(q3, 3),
        "iqr_ms": round(q3 - q1, 3),
        "min_ms": round(ordered[0], 3),
        "max_ms": round(ordered[-1], 3),
        "stdev_ms": round(stdev, 3),
        "cv_percent": round(
            100 * stdev / statistics.mean(ordered), 1
        ) if statistics.mean(ordered) else 0.0,
        "samples_ms": [round(value, 3) for value in samples]
    }


def measure(workload, runs, warmup):
    """Run the workload warmup + runs times; return per-run ms."""

    for _ in range(warmup):
        workload()

    samples = []

    for _ in range(runs):

        start = time.perf_counter()
        workload()
        samples.append(
            (time.perf_counter() - start) * 1000
        )

    return samples


def json_default(value):

    if isinstance(value, (datetime,)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, ObjectId):
        return str(value)

    return str(value)


def write_json(path, data):

    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(data, indent=2, default=json_default),
        encoding="utf-8"
    )


def sample(population, quantity, salt):

    rng = random.Random(SEED + salt)

    population = list(population)

    if len(population) <= quantity:
        return population

    return rng.sample(population, quantity)


# ==========================================
# Environment description
# ==========================================

def host_description():

    description = {
        "os": platform.platform(),
        "python": platform.python_version(),
        "logical_cpus": None,
        "cpu_model": platform.processor(),
        "memory_gib": None
    }

    import os
    description["logical_cpus"] = os.cpu_count()

    if sys.platform == "win32":

        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            )
            description["cpu_model"] = winreg.QueryValueEx(
                key, "ProcessorNameString"
            )[0].strip()
        except OSError:
            pass

        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong)
            ]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)

        if ctypes.windll.kernel32.GlobalMemoryStatusEx(
            ctypes.byref(status)
        ):
            description["memory_gib"] = round(
                status.ullTotalPhys / 2**30, 1
            )

    else:

        try:
            with open("/proc/meminfo") as meminfo:
                total_kib = int(meminfo.readline().split()[1])
            description["memory_gib"] = round(total_kib / 2**20, 1)
        except OSError:
            pass

    try:
        output = subprocess.run(
            ["docker", "info", "--format", "{{json .}}"],
            capture_output=True, text=True, timeout=20
        )
        info = json.loads(output.stdout)
        description["docker"] = {
            "server_version": info.get("ServerVersion"),
            "operating_system": info.get("OperatingSystem"),
            "kernel": info.get("KernelVersion"),
            "cpus": info.get("NCPU"),
            "memory_gib": round(info.get("MemTotal", 0) / 2**30, 1)
        }
    except (OSError, ValueError, subprocess.SubprocessError):
        description["docker"] = None

    return description


def postgres_description(conn):

    settings = [
        "server_version", "shared_buffers", "work_mem",
        "effective_cache_size", "random_page_cost",
        "max_parallel_workers_per_gather", "jit",
        "jit_above_cost"
    ]

    with conn.cursor() as cur:

        values = {}

        for name in settings:
            cur.execute(f"SHOW {name}")
            values[name] = cur.fetchone()[0]

        cur.execute("SELECT pg_database_size(current_database())")
        values["database_size_mib"] = round(
            cur.fetchone()[0] / 2**20, 2
        )

        counts = {}

        for table in [
            "passenger", "driver", "vehicle", "driver_vehicle",
            "trip", "payment", "rating"
        ]:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            counts[table] = cur.fetchone()[0]

    values["record_counts"] = counts

    return values


def mongo_description(client, db):

    status = client.admin.command("serverStatus")

    parameters = client.admin.command({
        "getParameter": 1,
        "internalQueryFrameworkControl": 1,
        "journalCommitInterval": 1,
        "internalQueryMaxBlockingSortMemoryUsageBytes": 1
    })

    database_stats = db.command("dbStats")

    return {
        "server_version": client.server_info()["version"],
        "wiredtiger_cache_mib": round(
            status["wiredTiger"]["cache"]
            ["maximum bytes configured"] / 2**20
        ),
        "internalQueryFrameworkControl":
            parameters["internalQueryFrameworkControl"],
        "journalCommitInterval":
            parameters["journalCommitInterval"],
        "internalQueryMaxBlockingSortMemoryUsageBytes":
            parameters["internalQueryMaxBlockingSortMemoryUsageBytes"],
        "data_size_mib": round(database_stats["dataSize"] / 2**20, 2),
        "storage_size_mib": round(
            database_stats["storageSize"] / 2**20, 2
        ),
        "record_counts": {
            name: db[name].count_documents({})
            for name in [
                "driver_locations", "trip_events", "notifications"
            ]
        }
    }


# ==========================================
# Index state checks
# ==========================================

def postgres_present_indexes(conn):

    with conn.cursor() as cur:

        cur.execute(
            """
            SELECT indexname FROM pg_indexes
            WHERE schemaname = 'public'
              AND indexname = ANY(%s)
            """,
            (POSTGRES_INDEXES,)
        )

        return sorted(row[0] for row in cur.fetchall())


def mongo_present_indexes(db):

    present = []

    for collection, names in MONGO_INDEXES.items():

        existing = db[collection].index_information()

        present += [
            f"{collection}.{name}"
            for name in names if name in existing
        ]

    return sorted(present)


def check_index_state(conn, db, expect_present):

    pg_present = postgres_present_indexes(conn)
    mongo_present = mongo_present_indexes(db)

    expected_mongo = sum(len(v) for v in MONGO_INDEXES.values())

    if expect_present:
        ok = (
            len(pg_present) == len(POSTGRES_INDEXES)
            and len(mongo_present) == expected_mongo
        )
        hint = (
            "Run database/postgresql/06_indexes.sql and "
            "database/mongodb/05_indexes.js first."
        )
    else:
        ok = not pg_present and not mongo_present
        hint = (
            "Run database/postgresql/07_drop_indexes.sql and "
            "database/mongodb/06_drop_indexes.js first."
        )

    if not ok:
        print("Unexpected index state.")
        print("PostgreSQL Part 2 indexes present:", pg_present)
        print("MongoDB Part 2 indexes present:", mongo_present)
        print(hint)
        sys.exit(1)


# ==========================================
# Workload parameters (deterministic, seed 42)
# ==========================================

def postgres_parameters(conn):

    with conn.cursor() as cur:

        cur.execute(
            "SELECT DISTINCT passenger_id FROM trip "
            "ORDER BY passenger_id"
        )
        passengers = [row[0] for row in cur.fetchall()]

        cur.execute(
            "SELECT MIN(completed_at), MAX(completed_at) "
            "FROM trip WHERE status = 'COMPLETED'"
        )
        first, last = cur.fetchone()

    # Weekly windows aligned to midnight UTC, fully inside the data.
    start = (first + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    last_start = last - timedelta(days=7)
    days = (last_start - start).days

    window_starts = sorted(
        sample(range(days + 1), PARAMETER_SETS, salt=2)
    )

    weekly = [
        (
            start + timedelta(days=offset),
            start + timedelta(days=offset + 7)
        )
        for offset in window_starts
    ]

    monthly = [
        (
            start + timedelta(days=offset),
            start + timedelta(days=offset + 30)
        )
        for offset in window_starts
        if start + timedelta(days=offset + 30) <= last
    ][:5]

    city_names = sorted(CITIES)
    areas = []

    for index in range(PARAMETER_SETS):

        latitude, longitude = CITIES[
            city_names[index % len(city_names)]
        ]

        latitude = Decimal(str(latitude))
        longitude = Decimal(str(longitude))
        delta = Decimal("0.02")

        areas.append((
            latitude - delta, latitude + delta,
            longitude - delta, longitude + delta
        ))

    return {
        "P1": [
            (passenger,)
            for passenger in sorted(
                sample(passengers, PARAMETER_SETS, salt=1)
            )
        ],
        "P2": weekly,
        "P2_month": monthly,
        "P3": areas,
        "P4": [(20,)]
    }


# ==========================================
# MongoDB operations under test
# (identical to database/mongodb/04_operations.js)
# ==========================================

def mongo_operations(db):

    def m1(trip_id):
        return db.trip_events.find(
            {"trip_id": trip_id},
            {"_id": 0}
        ).sort("timestamp", 1)

    def m2(recipient_type, recipient_id):
        return db.notifications.find(
            {
                "recipient_type": recipient_type,
                "recipient_id": recipient_id,
                "status": "UNREAD"
            },
            {"_id": 0, "message": 1, "type": 1,
             "related_trip_id": 1, "created_at": 1}
        ).sort("created_at", -1).limit(20)

    def m3(longitude, latitude, at_time):
        return db.driver_locations.find(
            {
                "location": {
                    "$geoWithin": {
                        "$centerSphere": [
                            [longitude, latitude], 1 / 6378.1
                        ]
                    }
                },
                "availability": "AVAILABLE",
                "timestamp": {
                    "$gte": at_time - timedelta(minutes=30),
                    "$lte": at_time
                }
            },
            {"_id": 0, "driver_id": 1, "location": 1, "timestamp": 1}
        )

    def m5(driver_id):
        return db.driver_locations.find(
            {"driver_id": driver_id},
            {"_id": 0}
        ).sort("timestamp", -1).limit(1)

    return {"M1": m1, "M2": m2, "M3": m3, "M5": m5}


def m4_pipeline(start, end):

    return [
        {"$match": {
            "event_type": {"$in": ["DRIVER_ASSIGNED", "TRIP_STARTED"]},
            "timestamp": {"$gte": start, "$lt": end}
        }},
        {"$group": {
            "_id": "$trip_id",
            "events": {"$push": {"k": "$event_type", "v": "$timestamp"}}
        }},
        {"$project": {"e": {"$arrayToObject": "$events"}}},
        {"$match": {
            "e.DRIVER_ASSIGNED": {"$exists": True},
            "e.TRIP_STARTED": {"$exists": True}
        }},
        {"$group": {
            "_id": {"$hour": "$e.DRIVER_ASSIGNED"},
            "trips": {"$sum": 1},
            "average_pickup_minutes": {"$avg": {"$dateDiff": {
                "startDate": "$e.DRIVER_ASSIGNED",
                "endDate": "$e.TRIP_STARTED",
                "unit": "minute"
            }}}
        }},
        {"$sort": {"_id": 1}}
    ]


MONGO_TITLES = {
    "M1": "Trip event timeline (equality + sort)",
    "M2": "Unread notification inbox (equality + sort + limit)",
    "M3": "Available drivers within 1 km in the last 30 min (geo + range)",
    "M4": "Average pickup time by hour of day (aggregation pipeline)",
    "M5": "Last known location of a driver (equality + sort + limit 1)"
}


def mongo_parameters(db):

    trip_ids = sorted(db.trip_events.distinct("trip_id"))

    recipients = sorted(
        (row["_id"]["t"], row["_id"]["id"])
        for row in db.notifications.aggregate([
            {"$match": {"status": "UNREAD"}},
            {"$group": {"_id": {
                "t": "$recipient_type", "id": "$recipient_id"
            }}}
        ])
    )

    drivers = [r for r in recipients if r[0] == "DRIVER"]
    passengers = [r for r in recipients if r[0] == "PASSENGER"]

    available = [
        (
            doc["location"]["coordinates"][0],
            doc["location"]["coordinates"][1],
            doc["timestamp"]
        )
        for doc in db.driver_locations.find(
            {"availability": "AVAILABLE"},
            {"_id": 0, "location": 1, "timestamp": 1, "driver_id": 1}
        ).sort([("timestamp", 1), ("driver_id", 1)])
    ]

    driver_ids = sorted(db.driver_locations.distinct("driver_id"))

    months = [
        (
            datetime(2026, month, 1, tzinfo=timezone.utc),
            datetime(2026, month + 1, 1, tzinfo=timezone.utc)
        )
        for month in (8, 9, 10)
    ]

    return {
        "M1": [
            (trip,)
            for trip in sorted(sample(trip_ids, PARAMETER_SETS, 11))
        ],
        "M2": sorted(
            sample(drivers, PARAMETER_SETS // 2, 12)
            + sample(passengers, PARAMETER_SETS // 2, 13)
        ),
        "M3": sorted(
            sample(available, PARAMETER_SETS, 14),
            key=lambda value: value[2]
        ),
        "M4": months,
        "M5": [
            (driver,)
            for driver in sorted(sample(driver_ids, PARAMETER_SETS, 15))
        ]
    }


# ==========================================
# PostgreSQL measurement
# ==========================================

def plan_nodes(node, depth=0):

    label = node["Node Type"]

    if "Index Name" in node:
        label += f" using {node['Index Name']}"
    elif "Relation Name" in node:
        label += f" on {node['Relation Name']}"

    nodes = [label]

    for child in node.get("Plans", []):
        nodes += plan_nodes(child, depth + 1)

    return nodes


def plan_details(node):
    """Collect spill/memory details anywhere in a JSON plan."""

    details = {}

    keys = [
        "Sort Method", "Sort Space Used", "Sort Space Type",
        "Hash Batches", "Original Hash Batches",
        "Peak Memory Usage", "Disk Usage", "Workers Launched",
        "Workers Planned"
    ]

    def visit(current):

        for key in keys:
            if key in current:
                details.setdefault(key, []).append(current[key])

        for child in current.get("Plans", []):
            visit(child)

    visit(node)

    return details


def explain_postgres(conn, sql, params, text=False):

    fmt = "TEXT" if text else "JSON"

    with conn.cursor() as cur:

        cur.execute(
            f"EXPLAIN (ANALYZE, BUFFERS, SETTINGS, FORMAT {fmt}) " + sql,
            params
        )

        rows = cur.fetchall()

    if text:
        return "\n".join(row[0] for row in rows)

    return rows[0][0][0]


def measure_postgres_query(conn, key, sql, params_list, runs, warmup):

    def workload():
        with conn.cursor() as cur:
            for params in params_list:
                cur.execute(sql, params)
                cur.fetchall()

    client = measure(workload, runs, warmup)

    # Server-side execution time (EXPLAIN ANALYZE) per run.
    server = []
    planning = []
    rows_returned = []
    buffers = []

    for run in range(warmup + runs):

        execution_total = 0.0
        planning_total = 0.0

        for params in params_list:

            plan = explain_postgres(conn, sql, params)

            execution_total += plan["Execution Time"]
            planning_total += plan["Planning Time"]

            if run == warmup:
                rows_returned.append(plan["Plan"]["Actual Rows"])
                buffers.append(
                    plan["Plan"].get("Shared Hit Blocks", 0)
                    + plan["Plan"].get("Shared Read Blocks", 0)
                )

        if run >= warmup:
            server.append(execution_total / len(params_list))
            planning.append(planning_total / len(params_list))

    representative = explain_postgres(conn, sql, params_list[0])

    per_execution = [value / len(params_list) for value in client]

    return {
        "query": key,
        "parameter_sets": len(params_list),
        "client_ms_per_execution": summarize(per_execution),
        "server_execution_ms": summarize(server),
        "server_planning_ms": summarize(planning),
        "rows_returned": rows_returned,
        "shared_buffers_accessed": buffers,
        "plan": " > ".join(plan_nodes(representative["Plan"])),
        "plan_details": plan_details(representative["Plan"]),
        "jit": representative.get("JIT"),
        "text_plan": explain_postgres(
            conn, sql, params_list[0], text=True
        )
    }


def postgres_write_workload(conn, runs, warmup):
    """W1 at scale: insert WRITE_BATCH trip requests, then roll back."""

    sql = f"""
        INSERT INTO trip (
            passenger_id,
            pickup_latitude, pickup_longitude,
            destination_latitude, destination_longitude,
            requested_at, status, estimated_price
        )
        SELECT
            1 + (g % 10000),
            41.1579 + (g % 200) * 0.0001,
            -8.6291 - (g % 200) * 0.0001,
            41.1500, -8.6100,
            TIMESTAMPTZ '2026-11-01 00:00:00+00'
                + g * INTERVAL '1 second',
            'REQUESTED',
            9.50
        FROM generate_series(1, {WRITE_BATCH}) AS g
    """

    # A rolled-back INSERT still leaves dead heap tuples and index
    # entries. VACUUM (not timed) after every batch removes them, so
    # each run starts from the same physical state.
    samples = []

    for run in range(warmup + runs):

        start = time.perf_counter()

        with conn.transaction(force_rollback=True):
            with conn.cursor() as cur:
                cur.execute(sql)

        elapsed = (time.perf_counter() - start) * 1000

        with conn.cursor() as cur:
            cur.execute("VACUUM trip")

        if run >= warmup:
            samples.append(elapsed)

    return {
        "operation": f"W1 bulk: INSERT {WRITE_BATCH} trip requests "
                     "(rolled back)",
        "batch_size": WRITE_BATCH,
        "ms_per_batch": summarize(samples),
        "us_per_row_median": round(
            statistics.median(samples) * 1000 / WRITE_BATCH, 2
        )
    }


def postgres_index_sizes(conn):

    with conn.cursor() as cur:

        cur.execute("""
            SELECT t.relname, i.relname,
                   pg_relation_size(i.oid)
            FROM pg_index x
            JOIN pg_class i ON i.oid = x.indexrelid
            JOIN pg_class t ON t.oid = x.indrelid
            JOIN pg_namespace n ON n.oid = t.relnamespace
            WHERE n.nspname = 'public'
            ORDER BY t.relname, i.relname
        """)

        indexes = [
            {
                "table": table,
                "index": index,
                "size_kib": round(size / 1024, 1),
                "part2": index in POSTGRES_INDEXES
            }
            for table, index, size in cur.fetchall()
        ]

        cur.execute("""
            SELECT relname, pg_table_size(oid), pg_indexes_size(oid)
            FROM pg_class
            WHERE relnamespace = 'public'::regnamespace
              AND relkind = 'r'
            ORDER BY relname
        """)

        tables = [
            {
                "table": name,
                "table_kib": round(table / 1024, 1),
                "indexes_kib": round(index / 1024, 1)
            }
            for name, table, index in cur.fetchall()
        ]

    return {"indexes": indexes, "tables": tables}


# ==========================================
# MongoDB measurement
# ==========================================

def mongo_stage_chain(plan):

    stages = []

    def visit(node):

        if isinstance(node, dict):

            if "stage" in node:
                label = node["stage"]
                if "indexName" in node:
                    label += f"({node['indexName']})"
                stages.append(label)

            for key in ("inputStage", "queryPlan", "inputStages",
                        "innerStage", "outerStage"):
                if key in node:
                    visit(node[key])

        elif isinstance(node, list):
            for item in node:
                visit(item)

    visit(plan)

    return " > ".join(stages)


def find_key(node, key):

    if isinstance(node, dict):

        if key in node:
            return node[key]

        for value in node.values():
            found = find_key(value, key)
            if found is not None:
                return found

    elif isinstance(node, list):

        for item in node:
            found = find_key(item, key)
            if found is not None:
                return found

    return None


def explain_mongo(db, key, params):

    operations = mongo_operations(db)

    if key == "M4":
        explain = db.command(
            "explain",
            {
                "aggregate": "trip_events",
                "pipeline": m4_pipeline(*params),
                "cursor": {}
            },
            verbosity="executionStats"
        )
    else:
        explain = operations[key](*params).explain()

    winning = find_key(explain, "winningPlan")
    stats = find_key(explain, "executionStats") or {}

    return {
        "plan": mongo_stage_chain(winning),
        "docs_examined": stats.get("totalDocsExamined"),
        "keys_examined": stats.get("totalKeysExamined"),
        "returned": stats.get("nReturned"),
        "server_ms": stats.get("executionTimeMillis"),
        "used_disk": find_key(explain, "usedDisk"),
        "raw": explain
    }


def run_mongo_query(db, key, params):

    if key == "M4":
        return list(db.trip_events.aggregate(m4_pipeline(*params)))

    return list(mongo_operations(db)[key](*params))


def measure_mongo_query(db, key, params_list, runs, warmup):

    def workload():
        for params in params_list:
            run_mongo_query(db, key, params)

    client = measure(workload, runs, warmup)

    explains = [explain_mongo(db, key, params) for params in params_list]

    per_execution = [value / len(params_list) for value in client]

    return {
        "query": key,
        "parameter_sets": len(params_list),
        "client_ms_per_execution": summarize(per_execution),
        "server_ms_median": statistics.median(
            e["server_ms"] or 0 for e in explains
        ),
        "plan": explains[0]["plan"],
        "docs_examined": [e["docs_examined"] for e in explains],
        "keys_examined": [e["keys_examined"] for e in explains],
        "returned": [len(run_mongo_query(db, key, p))
                     for p in params_list],
        "explain": explains[0]["raw"]
    }


def mongo_location_documents(quantity, offset):

    base = datetime(2026, 11, 2, tzinfo=timezone.utc)

    return [
        {
            "driver_id": 1 + (i % 1000),
            "location": {
                "type": "Point",
                "coordinates": [
                    -8.6291 + (i % 200) * 0.0001,
                    41.1579 + (i % 200) * 0.0001
                ]
            },
            "availability": "AVAILABLE",
            "timestamp": base + timedelta(seconds=offset + i)
        }
        for i in range(quantity)
    ]


def remove_mongo_benchmark_documents(db):
    """Delete documents left by an interrupted benchmark run.

    Benchmark locations are dated from 2026-11-02 (the seeded data ends
    at the reference date 2026-11-01) and benchmark notifications use
    type BENCHMARK, so seeded documents are never matched.
    """

    removed = (
        db.driver_locations.delete_many({
            "timestamp": {
                "$gte": datetime(2026, 11, 2, tzinfo=timezone.utc)
            }
        }).deleted_count
        + db.notifications.delete_many({
            "type": "BENCHMARK",
            "message": "Benchmark notification"
        }).deleted_count
    )

    if removed:
        print(f"Removed {removed} leftover benchmark documents")


def mongo_write_workload(db, runs, warmup):
    """Bulk inserts into the indexed collections, removed afterwards."""

    remove_mongo_benchmark_documents(db)

    results = []

    def bulk_locations():

        documents = mongo_location_documents(WRITE_BATCH, 0)
        inserted = db.driver_locations.insert_many(documents).inserted_ids
        return ("driver_locations", inserted)

    def bulk_notifications():

        base = datetime(2026, 11, 2, tzinfo=timezone.utc)

        documents = [
            {
                "recipient_type": "DRIVER" if i % 2 else "PASSENGER",
                "recipient_id": 1 + (i % 1000),
                "type": "BENCHMARK",
                "message": "Benchmark notification",
                "related_trip_id": None,
                "status": "UNREAD",
                "created_at": base + timedelta(seconds=i)
            }
            for i in range(WRITE_BATCH)
        ]

        inserted = db.notifications.insert_many(documents).inserted_ids
        return ("notifications", inserted)

    for label, operation in [
        ("W1 bulk: insert_many driver_locations", bulk_locations),
        ("W1 bulk: insert_many notifications", bulk_notifications)
    ]:

        samples = []

        try:

            for run in range(warmup + runs):

                start = time.perf_counter()
                collection, inserted = operation()
                elapsed = (time.perf_counter() - start) * 1000

                db[collection].delete_many({"_id": {"$in": inserted}})

                if run >= warmup:
                    samples.append(elapsed)

        finally:
            remove_mongo_benchmark_documents(db)

        results.append({
            "operation": f"{label} ({WRITE_BATCH} documents, removed)",
            "batch_size": WRITE_BATCH,
            "ms_per_batch": summarize(samples),
            "us_per_document_median": round(
                statistics.median(samples) * 1000 / WRITE_BATCH, 2
            )
        })

    return results


def mongo_index_sizes(db):

    sizes = []

    for collection in ["driver_locations", "trip_events", "notifications"]:

        stats = list(db[collection].aggregate([
            {"$collStats": {"storageStats": {}}}
        ]))[0]["storageStats"]

        for name, size in stats["indexSizes"].items():
            sizes.append({
                "collection": collection,
                "index": name,
                "size_kib": round(size / 1024, 1),
                "part2": name in MONGO_INDEXES.get(collection, [])
            })

    return sizes


# ==========================================
# Phases: baseline / indexed
# ==========================================

def run_query_phase(phase, runs, warmup):

    output = EVIDENCE_DIR / phase
    plans = output / "plans"
    plans.mkdir(parents=True, exist_ok=True)

    client = get_mongo_client()
    db = get_mongo_database(client)

    with get_postgres_connection() as conn:

        conn.prepare_threshold = None
        conn.autocommit = True

        check_index_state(conn, db, expect_present=(phase == "indexed"))

        environment = {
            "measured_at": datetime.now(timezone.utc).isoformat(),
            "phase": phase,
            "runs": runs,
            "warmup_runs": warmup,
            "cache_state": "warm (warm-up runs executed first)",
            "host": host_description(),
            "postgresql": postgres_description(conn),
            "mongodb": mongo_description(client, db)
        }

        write_json(output / "environment.json", environment)

        pg_params = postgres_parameters(conn)
        pg_results = []

        for key, definition in POSTGRES_QUERIES.items():

            print(f"PostgreSQL {key}: {definition['title']}")

            result = measure_postgres_query(
                conn, key, definition["sql"],
                pg_params[key], runs, warmup
            )

            result["title"] = definition["title"]
            result["parameters"] = pg_params[key]

            (plans / f"{key}.txt").write_text(
                result.pop("text_plan"), encoding="utf-8"
            )

            pg_results.append(result)

            print(
                f"  client median {result['client_ms_per_execution']['median_ms']} ms"
                f" | server median {result['server_execution_ms']['median_ms']} ms"
                f" | {result['plan']}"
            )

        # Storage is measured before the write workload, which would
        # otherwise add temporary index entries.
        pg_sizes = postgres_index_sizes(conn)

        print("PostgreSQL write workload")
        pg_write = postgres_write_workload(conn, runs, warmup)
        print(f"  median {pg_write['ms_per_batch']['median_ms']} ms per batch")

    mongo_params = mongo_parameters(db)
    mongo_results = []

    for key in ["M1", "M2", "M3", "M4", "M5"]:

        print(f"MongoDB {key}: {MONGO_TITLES[key]}")

        result = measure_mongo_query(
            db, key, mongo_params[key], runs, warmup
        )

        result["title"] = MONGO_TITLES[key]
        result["parameters"] = mongo_params[key]

        write_json(plans / f"{key}_explain.json", result.pop("explain"))

        mongo_results.append(result)

        print(
            f"  client median {result['client_ms_per_execution']['median_ms']} ms"
            f" | docs examined {result['docs_examined'][0]}"
            f" | {result['plan']}"
        )

    mongo_sizes = mongo_index_sizes(db)

    print("MongoDB write workload")
    mongo_write = mongo_write_workload(db, runs, warmup)

    for item in mongo_write:
        print(f"  {item['operation']}: median "
              f"{item['ms_per_batch']['median_ms']} ms")

    client.close()

    write_json(output / "results.json", {
        "environment": environment,
        "postgresql": {
            "queries": pg_results,
            "write": pg_write,
            "storage": pg_sizes
        },
        "mongodb": {
            "queries": mongo_results,
            "write": mongo_write,
            "index_sizes": mongo_sizes
        }
    })

    print(f"Results written to {output}")


# ==========================================
# Phase: server settings
# ==========================================

POSTGRES_SETTINGS = [
    {
        "setting": "work_mem",
        "query": "P4",
        "values": [
            {"work_mem": "64kB"},
            {"work_mem": "4MB"},
            {"work_mem": "32MB"}
        ],
        "default_label": "4MB"
    },
    {
        "setting": "random_page_cost",
        "query": "P2_month",
        "values": [
            {"random_page_cost": "4"},
            {"random_page_cost": "1.1"}
        ],
        "default_label": "4"
    },
    {
        "setting": "max_parallel_workers_per_gather",
        "query": "P4",
        "values": [
            {"max_parallel_workers_per_gather": "0"},
            {"max_parallel_workers_per_gather": "2"},
            {"max_parallel_workers_per_gather": "4"}
        ],
        "default_label": "2"
    },
    {
        "setting": "jit",
        "query": "P4",
        "values": [
            {"jit": "on"},
            {"jit": "on", "jit_above_cost": "0"},
            {"jit": "off"}
        ],
        "default_label": "on"
    }
]


def run_postgres_settings(runs, warmup):

    results = []
    plans = EVIDENCE_DIR / "settings" / "plans"
    plans.mkdir(parents=True, exist_ok=True)

    with get_postgres_connection() as conn:

        conn.prepare_threshold = None
        conn.autocommit = True

        params = postgres_parameters(conn)

        for experiment in POSTGRES_SETTINGS:

            key = experiment["query"]
            base_key = key.split("_")[0]
            sql = POSTGRES_QUERIES[base_key]["sql"]

            for values in experiment["values"]:

                label = ", ".join(f"{k}={v}" for k, v in values.items())
                print(f"PostgreSQL {label} on {key}")

                with conn.cursor() as cur:
                    for name, value in values.items():
                        cur.execute(f"SET {name} = '{value}'")

                try:
                    result = measure_postgres_query(
                        conn, key, sql, params[key], runs, warmup
                    )
                finally:
                    with conn.cursor() as cur:
                        cur.execute("RESET ALL")

                safe = label.replace(", ", "_").replace("=", "-")

                (plans / f"pg_{key}_{safe}.txt").write_text(
                    result.pop("text_plan"), encoding="utf-8"
                )

                results.append({
                    "dbms": "PostgreSQL",
                    "setting": experiment["setting"],
                    "value": label,
                    "default": experiment["default_label"],
                    **result
                })

                print(
                    f"  client median {result['client_ms_per_execution']['median_ms']} ms"
                    f" | {result['plan']} | {result['plan_details']}"
                )

    return results


def set_mongo_parameter(client, name, value):

    client.admin.command({"setParameter": 1, name: value})


def run_mongo_settings(runs, warmup):

    client = get_mongo_client()
    db = get_mongo_database(client)
    params = mongo_parameters(db)
    results = []

    original = client.admin.command({
        "getParameter": 1,
        "internalQueryFrameworkControl": 1,
        "journalCommitInterval": 1,
        "internalQueryMaxBlockingSortMemoryUsageBytes": 1
    })

    cache_bytes = client.admin.command("serverStatus")[
        "wiredTiger"]["cache"]["maximum bytes configured"]
    original_cache = f"cache_size={int(cache_bytes // 2**20)}M"

    def record(setting, value, default, key, result):

        result.pop("explain", None)

        results.append({
            "dbms": "MongoDB",
            "setting": setting,
            "value": value,
            "default": default,
            **result
        })

        print(
            f"MongoDB {setting}={value} on {key}: client median "
            f"{result['client_ms_per_execution']['median_ms']} ms"
            f" | {result.get('plan', '')}"
        )

    try:

        # 1. Query execution engine (SBE vs classic).
        for value in ["trySbeRestricted", "trySbeEngine",
                      "forceClassicEngine"]:

            set_mongo_parameter(
                client, "internalQueryFrameworkControl", value
            )

            for key in ["M4", "M1"]:
                record(
                    "internalQueryFrameworkControl", value,
                    original["internalQueryFrameworkControl"], key,
                    measure_mongo_query(
                        db, key, params[key], runs, warmup
                    )
                )

        set_mongo_parameter(
            client, "internalQueryFrameworkControl",
            original["internalQueryFrameworkControl"]
        )

        # 2. Memory limit for blocking (in-memory) sorts.
        def blocking_sort():
            return list(
                db.notifications.find(
                    {"status": "UNREAD"}, {"_id": 0}
                ).sort("created_at", -1)
            )

        for value in [104857600, 1048576, 262144]:

            set_mongo_parameter(
                client,
                "internalQueryMaxBlockingSortMemoryUsageBytes",
                value
            )

            samples = measure(blocking_sort, runs, warmup)

            explain = db.notifications.find(
                {"status": "UNREAD"}, {"_id": 0}
            ).sort("created_at", -1).explain()

            record(
                "internalQueryMaxBlockingSortMemoryUsageBytes",
                f"{value // 1024} KiB",
                f"{original['internalQueryMaxBlockingSortMemoryUsageBytes'] // 1024} KiB",
                "blocking sort of UNREAD notifications",
                {
                    "query": "S1 notifications.find({status:'UNREAD'})"
                             ".sort({created_at:-1})",
                    "client_ms_per_execution": summarize(samples),
                    "plan": mongo_stage_chain(
                        find_key(explain, "winningPlan")
                    ),
                    "used_disk": find_key(explain, "usedDisk"),
                    "spills": find_key(explain, "spills"),
                    "returned": [len(blocking_sort())]
                }
            )

        set_mongo_parameter(
            client, "internalQueryMaxBlockingSortMemoryUsageBytes",
            original["internalQueryMaxBlockingSortMemoryUsageBytes"]
        )

        # 3. Journal durability: single-document inserts.
        for interval, journaled in [(100, False), (500, False),
                                    (100, True)]:

            set_mongo_parameter(client, "journalCommitInterval", interval)

            label = (f"journalCommitInterval={interval} ms, "
                     f"writeConcern j={str(journaled).lower()}")

            # Only the inserts are timed; the clean-up delete is not.
            insert_samples = []

            for run in range(warmup + runs):

                documents = mongo_location_documents(SINGLE_WRITES, 0)
                collection = db.driver_locations.with_options(
                    write_concern=WriteConcern(w=1, j=journaled)
                )

                start = time.perf_counter()
                ids = [
                    collection.insert_one(document).inserted_id
                    for document in documents
                ]
                elapsed = (time.perf_counter() - start) * 1000

                db.driver_locations.delete_many({"_id": {"$in": ids}})

                if run >= warmup:
                    insert_samples.append(elapsed)

            record(
                "journal durability", label,
                f"journalCommitInterval={original['journalCommitInterval']} ms, j=false",
                f"{SINGLE_WRITES} single insert_one",
                {
                    "query": f"{SINGLE_WRITES} x insert_one(driver_locations)",
                    "client_ms_per_execution": summarize(insert_samples),
                    "us_per_insert_median": round(
                        statistics.median(insert_samples) * 1000
                        / SINGLE_WRITES, 1
                    )
                }
            )

        set_mongo_parameter(
            client, "journalCommitInterval",
            original["journalCommitInterval"]
        )

        # 4. WiredTiger cache size (runtime reconfiguration).
        for value in [original_cache, "cache_size=256M"]:

            set_mongo_parameter(
                client, "wiredTigerEngineRuntimeConfig", value
            )

            for key in ["M4", "M3"]:
                record(
                    "wiredTiger cache_size", value, original_cache, key,
                    measure_mongo_query(
                        db, key, params[key], runs, warmup
                    )
                )

    finally:

        remove_mongo_benchmark_documents(db)

        set_mongo_parameter(
            client, "internalQueryFrameworkControl",
            original["internalQueryFrameworkControl"]
        )
        set_mongo_parameter(
            client, "journalCommitInterval",
            original["journalCommitInterval"]
        )
        set_mongo_parameter(
            client, "internalQueryMaxBlockingSortMemoryUsageBytes",
            original["internalQueryMaxBlockingSortMemoryUsageBytes"]
        )
        set_mongo_parameter(
            client, "wiredTigerEngineRuntimeConfig", original_cache
        )

        client.close()

    return results


def run_sizes_phase():
    """Record index storage right after 06_indexes.sql / 05_indexes.js.

    Must run on freshly created indexes: the write workloads of the
    other phases leave free pages inside index files (PostgreSQL VACUUM
    and MongoDB deletes make that space reusable but do not shrink the
    files), which would overstate the storage cost.
    """

    client = get_mongo_client()
    db = get_mongo_database(client)

    with get_postgres_connection() as conn:

        check_index_state(conn, db, expect_present=True)

        data = {
            "measured_at": datetime.now(timezone.utc).isoformat(),
            "note": "Measured immediately after index creation, "
                    "before any benchmark write workload.",
            "postgresql": postgres_index_sizes(conn),
            "mongodb": mongo_index_sizes(db)
        }

    client.close()

    write_json(EVIDENCE_DIR / "index_sizes.json", data)

    for index in data["postgresql"]["indexes"]:
        if index["part2"]:
            print(f"PostgreSQL {index['index']}: {index['size_kib']} KiB")

    for index in data["mongodb"]:
        if index["part2"]:
            print(f"MongoDB {index['index']}: {index['size_kib']} KiB")

    print(f"Index sizes written to {EVIDENCE_DIR / 'index_sizes.json'}")


def run_settings_phase(runs, warmup):

    client = get_mongo_client()
    db = get_mongo_database(client)

    with get_postgres_connection() as conn:
        check_index_state(conn, db, expect_present=True)

    client.close()

    results = run_postgres_settings(runs, warmup)
    results += run_mongo_settings(runs, warmup)

    write_json(EVIDENCE_DIR / "settings" / "results.json", {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "runs": runs,
        "warmup_runs": warmup,
        "cache_state": "warm",
        "indexes": "Part 2 indexes present",
        "results": results
    })

    print(f"Results written to {EVIDENCE_DIR / 'settings'}")


# ==========================================
# Report
# ==========================================

def stat(item):

    value = item["client_ms_per_execution"]

    return f"{value['median_ms']:.3f} (IQR {value['iqr_ms']:.3f})"


def build_report():

    baseline = json.loads(
        (EVIDENCE_DIR / "baseline" / "results.json").read_text("utf-8")
    )
    indexed = json.loads(
        (EVIDENCE_DIR / "indexed" / "results.json").read_text("utf-8")
    )

    # Prefer sizes measured right after index creation (--phase sizes).
    sizes_file = EVIDENCE_DIR / "index_sizes.json"

    if sizes_file.exists():
        sizes = json.loads(sizes_file.read_text("utf-8"))
        pg_index_sizes = sizes["postgresql"]["indexes"]
        mongo_index_sizes_list = sizes["mongodb"]
        sizes_note = (
            "Index sizes measured right after index creation "
            f"({sizes['measured_at']})."
        )
    else:
        pg_index_sizes = indexed["postgresql"]["storage"]["indexes"]
        mongo_index_sizes_list = indexed["mongodb"]["index_sizes"]
        sizes_note = (
            "Index sizes measured during the indexed phase; they may "
            "include free space left by earlier write workloads."
        )

    lines = [
        "# Query Tuning Results",
        "",
        sizes_note,
        "",
        f"Baseline measured at: {baseline['environment']['measured_at']}",
        f"Indexed measured at: {indexed['environment']['measured_at']}",
        "",
        "Times are client-side milliseconds per execution: median of "
        f"{baseline['environment']['runs']} measured runs after "
        f"{baseline['environment']['warmup_runs']} warm-up runs "
        "(warm cache). Each run executes the full parameter set.",
        "",
        "## PostgreSQL",
        "",
        "| Query | Baseline ms | Indexed ms | Speed-up | "
        "Server ms (base → idx) | Buffers (base → idx) | "
        "Plan (baseline) | Plan (indexed) |",
        "|---|---:|---:|---:|---|---|---|---|"
    ]

    for before, after in zip(
        baseline["postgresql"]["queries"],
        indexed["postgresql"]["queries"]
    ):
        b = before["client_ms_per_execution"]["median_ms"]
        a = after["client_ms_per_execution"]["median_ms"]

        lines.append(
            f"| {before['query']} | {stat(before)} | {stat(after)} | "
            f"{b / a:.1f}× | "
            f"{before['server_execution_ms']['median_ms']:.3f} → "
            f"{after['server_execution_ms']['median_ms']:.3f} | "
            f"{statistics.median(before['shared_buffers_accessed']):.0f} → "
            f"{statistics.median(after['shared_buffers_accessed']):.0f} | "
            f"{before['plan']} | {after['plan']} |"
        )

    bw = baseline["postgresql"]["write"]
    iw = indexed["postgresql"]["write"]

    lines += [
        "",
        "| Write workload | Baseline ms | Indexed ms | Overhead |",
        "|---|---:|---:|---:|",
        f"| {bw['operation']} | {bw['ms_per_batch']['median_ms']:.1f} | "
        f"{iw['ms_per_batch']['median_ms']:.1f} | "
        f"{(iw['ms_per_batch']['median_ms'] / bw['ms_per_batch']['median_ms'] - 1) * 100:+.0f}% |",
        "",
        "| Part 2 index | Table | Size (KiB) |",
        "|---|---|---:|"
    ]

    for index in pg_index_sizes:
        if index["part2"]:
            lines.append(
                f"| {index['index']} | {index['table']} | "
                f"{index['size_kib']} |"
            )

    lines += [
        "",
        "## MongoDB",
        "",
        "| Query | Baseline ms | Indexed ms | Speed-up | "
        "Docs examined (base → idx) | Keys examined (idx) | "
        "Plan (baseline) | Plan (indexed) |",
        "|---|---:|---:|---:|---|---|---|---|"
    ]

    for before, after in zip(
        baseline["mongodb"]["queries"],
        indexed["mongodb"]["queries"]
    ):
        b = before["client_ms_per_execution"]["median_ms"]
        a = after["client_ms_per_execution"]["median_ms"]

        lines.append(
            f"| {before['query']} | {stat(before)} | {stat(after)} | "
            f"{b / a:.1f}× | "
            f"{statistics.median(before['docs_examined']):.0f} → "
            f"{statistics.median(after['docs_examined']):.0f} | "
            f"{statistics.median(after['keys_examined']):.0f} | "
            f"{before['plan']} | {after['plan']} |"
        )

    lines += [
        "",
        "| Write workload | Baseline ms | Indexed ms | Overhead |",
        "|---|---:|---:|---:|"
    ]

    for before, after in zip(
        baseline["mongodb"]["write"], indexed["mongodb"]["write"]
    ):
        b = before["ms_per_batch"]["median_ms"]
        a = after["ms_per_batch"]["median_ms"]

        lines.append(
            f"| {before['operation']} | {b:.1f} | {a:.1f} | "
            f"{(a / b - 1) * 100:+.0f}% |"
        )

    lines += [
        "",
        "| Part 2 index | Collection | Size (KiB) |",
        "|---|---|---:|"
    ]

    for index in mongo_index_sizes_list:
        if index["part2"]:
            lines.append(
                f"| {index['index']} | {index['collection']} | "
                f"{index['size_kib']} |"
            )

    settings_file = EVIDENCE_DIR / "settings" / "results.json"

    if settings_file.exists():

        settings = json.loads(settings_file.read_text("utf-8"))

        lines += [
            "",
            "## Server settings",
            "",
            "| DBMS | Setting | Tested value | Default | Workload | "
            "Median ms (IQR) | Plan / notes |",
            "|---|---|---|---|---|---:|---|"
        ]

        for item in settings["results"]:

            notes = []
            details = item.get("plan_details") or {}

            if "Hash Batches" in details:
                notes.append(f"hash batches max {max(details['Hash Batches'])}")
            if "Disk" in details.get("Sort Space Type", []):
                notes.append(
                    f"sort spilled to disk ({max(details['Sort Space Used'])} kB)"
                )
            if details.get("Workers Launched"):
                notes.append(
                    f"parallel workers {max(details['Workers Launched'])}"
                )
            if item.get("jit"):
                timing = item["jit"].get("Timing", {}).get("Total")
                notes.append(
                    f"JIT {item['jit'].get('Functions')} functions, "
                    f"{timing:.1f} ms" if timing is not None else "JIT used"
                )
            if "Index Scan" in item.get("plan", "") and item["dbms"] == "PostgreSQL":
                notes.append(
                    "join: " + (
                        "nested loop" if "Nested Loop" in item["plan"]
                        else "hash join" if "Hash Join" in item["plan"]
                        else "other"
                    )
                )
            if item.get("used_disk") is not None:
                notes.append(
                    f"usedDisk={item['used_disk']}, spills={item.get('spills')}"
                )
            if item.get("us_per_insert_median") is not None:
                notes.append(f"{item['us_per_insert_median']} µs/insert")
            if item["dbms"] == "MongoDB" and item.get("plan"):
                notes.append(item["plan"])

            notes = "; ".join(notes)

            lines.append(
                f"| {item['dbms']} | {item['setting']} | {item['value']} | "
                f"{item['default']} | {item['query']} | {stat(item)} | "
                f"{notes.strip()} |"
            )

    report = EVIDENCE_DIR / "comparison.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Report written to {report}")


# ==========================================
# Entry point
# ==========================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="TVDE query testing and server tuning benchmark"
    )

    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument(
        "--phase",
        choices=["baseline", "sizes", "indexed", "settings"]
    )

    group.add_argument("--report", action="store_true")

    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--warmup", type=int, default=3)

    arguments = parser.parse_args()

    if arguments.runs < 5:
        parser.error("At least 5 measured runs are required.")

    if arguments.report:
        build_report()
    elif arguments.phase == "sizes":
        run_sizes_phase()
    elif arguments.phase == "settings":
        run_settings_phase(arguments.runs, arguments.warmup)
    else:
        run_query_phase(arguments.phase, arguments.runs, arguments.warmup)
