
# ADMBD 2026/2027
# Group 17
# TVDE - Cross-Database Data Validation

import argparse

from collections import Counter
from datetime import timedelta

from bson import ObjectId
from bson.int64 import Int64
from psycopg.rows import dict_row

from seed_config import (
    REFERENCE_DATE,
    get_postgres_connection,
    get_mongo_client,
    get_mongo_database
)


# ==========================================
# Validation result helper
# ==========================================

def check_result(name, invalid_count, results):

    passed = invalid_count == 0

    status = "PASS" if passed else "FAIL"

    print(
        f"{name}: {invalid_count} | {status}"
    )

    results.append(passed)

    return passed


# ==========================================
# Load PostgreSQL reference data
# ==========================================

def load_reference_data(conn):

    with conn.cursor(
        row_factory=dict_row
    ) as cur:

        cur.execute("""
            SELECT passenger_id
            FROM passenger
        """)

        valid_passengers = {
            row["passenger_id"]
            for row in cur.fetchall()
        }

        cur.execute("""
            SELECT driver_id
            FROM driver
        """)

        valid_drivers = {
            row["driver_id"]
            for row in cur.fetchall()
        }

        cur.execute("""
            SELECT vehicle_id
            FROM vehicle
        """)

        valid_vehicles = {
            row["vehicle_id"]
            for row in cur.fetchall()
        }

        cur.execute("""
            SELECT
                t.trip_id,
                t.passenger_id,
                t.driver_id,
                t.vehicle_id,
                t.status,
                t.requested_at,
                t.accepted_at,
                t.started_at,
                t.completed_at,
                t.cancelled_at,
                p.payment_id,
                p.created_at AS payment_created_at
            FROM trip t
            LEFT JOIN payment p
                ON p.trip_id = t.trip_id
        """)

        trips = {
            row["trip_id"]: row
            for row in cur.fetchall()
        }

    return (
        valid_passengers,
        valid_drivers,
        valid_vehicles,
        trips
    )


# ==========================================
# Validate driver_locations references
# ==========================================

def validate_driver_locations(
    db,
    valid_drivers,
    results
):

    invalid_references = 0

    cursor = db.driver_locations.find(
        {},
        {
            "_id": 0,
            "driver_id": 1
        }
    ).batch_size(1000)

    for document in cursor:

        driver_id = document.get("driver_id")

        if driver_id not in valid_drivers:

            invalid_references += 1

    return check_result(
        "Invalid driver location references",
        invalid_references,
        results
    )


# ==========================================
# Validate trip_events references
# ==========================================

def validate_trip_events(
    db,
    trips,
    results
):

    invalid_references = 0

    cursor = db.trip_events.find(
        {},
        {
            "_id": 0,
            "trip_id": 1
        }
    ).batch_size(1000)

    for document in cursor:

        trip_id = document.get("trip_id")

        if trip_id not in trips:

            invalid_references += 1

    return check_result(
        "Invalid trip event references",
        invalid_references,
        results
    )


# ==========================================
# Validate notification references
# ==========================================

def validate_notifications(
    db,
    valid_passengers,
    valid_drivers,
    trips,
    results
):

    invalid_passengers = 0
    invalid_drivers = 0
    invalid_types = 0
    invalid_trips = 0
    invalid_participants = 0

    cursor = db.notifications.find(
        {},
        {
            "_id": 0,
            "recipient_type": 1,
            "recipient_id": 1,
            "related_trip_id": 1
        }
    ).batch_size(1000)

    for document in cursor:

        recipient_type = document.get(
            "recipient_type"
        )

        recipient_id = document.get(
            "recipient_id"
        )

        trip_id = document.get(
            "related_trip_id"
        )

        # Validate recipient reference.

        if recipient_type == "PASSENGER":

            if recipient_id not in valid_passengers:
                invalid_passengers += 1

        elif recipient_type == "DRIVER":

            if recipient_id not in valid_drivers:
                invalid_drivers += 1

        else:

            invalid_types += 1

        # Validate optional trip reference.

        if trip_id is not None:

            if trip_id not in trips:

                invalid_trips += 1

                continue

            trip = trips[trip_id]

            # Validate trip participants.

            if recipient_type == "PASSENGER":

                if recipient_id != trip["passenger_id"]:
                    invalid_participants += 1

            elif recipient_type == "DRIVER":

                if recipient_id != trip["driver_id"]:
                    invalid_participants += 1

    check_result(
        "Invalid notification passenger references",
        invalid_passengers,
        results
    )

    check_result(
        "Invalid notification driver references",
        invalid_drivers,
        results
    )

    check_result(
        "Invalid notification recipient types",
        invalid_types,
        results
    )

    check_result(
        "Invalid notification trip references",
        invalid_trips,
        results
    )

    check_result(
        "Invalid notification trip participants",
        invalid_participants,
        results
    )


# ==========================================
# Determine expected trip events
# ==========================================

def expected_events(trip):

    events = {
        "TRIP_REQUESTED": trip["requested_at"]
    }

    if trip["accepted_at"] is not None:

        events["DRIVER_ASSIGNED"] = (
            trip["accepted_at"]
        )

    if trip["status"] in [
        "DRIVER_ARRIVING",
        "IN_PROGRESS",
        "COMPLETED"
    ]:

        accepted = trip["accepted_at"]

        end = (
            trip["started_at"]
            or REFERENCE_DATE
        )

        events["DRIVER_ARRIVING"] = (
            accepted + (end - accepted) / 2
        )

    if trip["started_at"] is not None:

        events["TRIP_STARTED"] = (
            trip["started_at"]
        )

    if trip["completed_at"] is not None:

        events["TRIP_COMPLETED"] = (
            trip["completed_at"]
        )

    if trip["cancelled_at"] is not None:

        events["TRIP_CANCELLED"] = (
            trip["cancelled_at"]
        )

    if trip["payment_id"] is not None:

        events["PAYMENT_REGISTERED"] = (
            trip["payment_created_at"]
        )

    return events


# ==========================================
# Validate trip event consistency
# ==========================================

def validate_event_consistency(
    db,
    trips,
    results
):

    expected = {
        trip_id: expected_events(trip)
        for trip_id, trip in trips.items()
    }

    observed = Counter()

    unexpected_events = 0
    invalid_timestamps = 0

    cursor = db.trip_events.find(
        {},
        {
            "_id": 0,
            "trip_id": 1,
            "event_type": 1,
            "timestamp": 1
        }
    ).batch_size(1000)

    for document in cursor:

        trip_id = document.get("trip_id")
        event_type = document.get("event_type")
        timestamp = document.get("timestamp")

        if trip_id not in expected:

            unexpected_events += 1
            continue

        trip_events = expected[trip_id]

        if event_type not in trip_events:

            unexpected_events += 1
            continue

        observed[(trip_id, event_type)] += 1

        expected_timestamp = (
            trip_events[event_type]
        )

        if timestamp is None:

            invalid_timestamps += 1

        elif abs(
            timestamp - expected_timestamp
        ) >= timedelta(milliseconds=1):

            invalid_timestamps += 1

    missing_events = 0
    duplicate_events = 0

    for trip_id, events in expected.items():

        for event_type in events:

            count = observed[
                (trip_id, event_type)
            ]

            if count == 0:

                missing_events += 1

            elif count > 1:

                duplicate_events += count - 1

    check_result(
        "Unexpected trip events",
        unexpected_events,
        results
    )

    check_result(
        "Missing trip events",
        missing_events,
        results
    )

    check_result(
        "Duplicate generated trip events",
        duplicate_events,
        results
    )

    check_result(
        "Inconsistent event timestamps",
        invalid_timestamps,
        results
    )


# ==========================================
# Validate notification consistency
# ==========================================

def validate_notification_consistency(
    db,
    trips,
    results
):

    invalid_status = 0
    invalid_read_times = 0
    invalid_event_times = 0
    unexpected_types = 0
    missing_notifications = 0
    duplicate_notifications = 0

    expected = {}

    for trip_id, trip in trips.items():

        if trip["status"] == "COMPLETED":

            expected[
                (
                    trip_id,
                    "PASSENGER",
                    trip["passenger_id"],
                    "TRIP_COMPLETED"
                )
            ] = trip["completed_at"]

            expected[
                (
                    trip_id,
                    "DRIVER",
                    trip["driver_id"],
                    "TRIP_COMPLETED"
                )
            ] = trip["completed_at"]

        elif trip["status"] == "CANCELLED":

            expected[
                (
                    trip_id,
                    "PASSENGER",
                    trip["passenger_id"],
                    "TRIP_CANCELLED"
                )
            ] = trip["cancelled_at"]

        elif trip["driver_id"] is not None:

            expected[
                (
                    trip_id,
                    "PASSENGER",
                    trip["passenger_id"],
                    "DRIVER_ASSIGNED"
                )
            ] = trip["accepted_at"]

        else:

            expected[
                (
                    trip_id,
                    "PASSENGER",
                    trip["passenger_id"],
                    "TRIP_REQUESTED"
                )
            ] = trip["requested_at"]

    observed = Counter()

    for document in db.notifications.find(
        {}
    ).batch_size(1000):

        status = document.get("status")
        created_at = document.get("created_at")
        read_at = document.get("read_at")

        if status == "READ":

            if read_at is None:
                invalid_status += 1

            elif (
                created_at is None
                or read_at < created_at
                or read_at > REFERENCE_DATE
            ):
                invalid_read_times += 1

        elif status == "UNREAD":

            if read_at is not None:
                invalid_status += 1

        else:

            invalid_status += 1

        key = (
            document.get("related_trip_id"),
            document.get("recipient_type"),
            document.get("recipient_id"),
            document.get("type")
        )

        if key not in expected:

            unexpected_types += 1
            continue

        observed[key] += 1

        if (
            created_at is None
            or abs(
                created_at - expected[key]
            ) >= timedelta(milliseconds=1)
        ):

            invalid_event_times += 1

    for key in expected:

        count = observed[key]

        if count == 0:

            missing_notifications += 1

        elif count > 1:

            duplicate_notifications += count - 1

    check_result(
        "Invalid notification status",
        invalid_status,
        results
    )

    check_result(
        "Invalid notification read timestamps",
        invalid_read_times,
        results
    )

    check_result(
        "Unexpected generated notifications",
        unexpected_types,
        results
    )

    check_result(
        "Inconsistent notification event timestamps",
        invalid_event_times,
        results
    )

    check_result(
        "Missing generated notifications",
        missing_notifications,
        results
    )

    check_result(
        "Duplicate generated notifications",
        duplicate_notifications,
        results
    )


# ==========================================
# PostgreSQL integrity validation
# ==========================================

def validate_postgresql(conn, results):

    queries = {

        "Ratings associated with invalid trips": """
            SELECT COUNT(*)
            FROM rating r
            JOIN trip t
                ON r.trip_id = t.trip_id
            WHERE t.status <> 'COMPLETED'
               OR r.created_at < t.completed_at
        """,

        "Inconsistent payments": """
            SELECT COUNT(*)
            FROM payment p
            JOIN trip t
                ON p.trip_id = t.trip_id
            WHERE t.status <> 'COMPLETED'
               OR p.amount IS DISTINCT FROM t.final_price
               OR p.created_at < t.completed_at
        """,

        "Unauthorized driver-vehicle assignments": """
            SELECT COUNT(*)
            FROM trip t
            WHERE t.driver_id IS NOT NULL
            AND NOT EXISTS (
                SELECT 1
                FROM driver_vehicle dv
                WHERE dv.driver_id = t.driver_id
                  AND dv.vehicle_id = t.vehicle_id
                  AND dv.valid_from <= t.accepted_at
                  AND (
                      dv.valid_until IS NULL
                      OR dv.valid_until >= t.accepted_at
                  )
                  AND (
                      dv.active = TRUE
                      OR dv.valid_until IS NOT NULL
                  )
            )
        """,

        "Drivers with multiple active trips": """
            SELECT COUNT(*)
            FROM (
                SELECT driver_id
                FROM trip
                WHERE status IN (
                    'DRIVER_ASSIGNED',
                    'DRIVER_ARRIVING',
                    'IN_PROGRESS'
                )
                GROUP BY driver_id
                HAVING COUNT(*) > 1
            ) AS invalid_drivers
        """,

        "Vehicles with multiple active trips": """
            SELECT COUNT(*)
            FROM (
                SELECT vehicle_id
                FROM trip
                WHERE status IN (
                    'DRIVER_ASSIGNED',
                    'DRIVER_ARRIVING',
                    'IN_PROGRESS'
                )
                GROUP BY vehicle_id
                HAVING COUNT(*) > 1
            ) AS invalid_vehicles
        """
    }

    with conn.cursor() as cur:

        for name, query in queries.items():

            cur.execute(query)

            invalid_count = cur.fetchone()[0]

            check_result(
                name,
                invalid_count,
                results
            )


# ==========================================
# T13 - Cross-database negative test
# ==========================================

def test_invalid_cross_reference(
    db,
    valid_drivers,
    results
):

    print("\nT13 - Cross-database negative test")

    missing_driver_id = max(
        valid_drivers,
        default=0
    ) + 1

    test_id = ObjectId()

    document = {
        "_id": test_id,

        "driver_id": Int64(
            missing_driver_id
        ),

        "location": {
            "type": "Point",
            "coordinates": [
                -8.629105,
                41.157944
            ]
        },

        "availability": "AVAILABLE",

        "timestamp": REFERENCE_DATE
    }

    test_results = []

    try:

        db.driver_locations.insert_one(
            document
        )

        print(
            "Structurally valid document "
            "accepted by MongoDB."
        )

        print(
            "Non-existent driver ID:",
            missing_driver_id
        )

        validate_driver_locations(
            db,
            valid_drivers,
            test_results
        )

        saved_document = (
            db.driver_locations.find_one(
                {"_id": test_id}
            )
        )

        detected = (
            saved_document is not None
            and saved_document["driver_id"]
                not in valid_drivers
            and test_results == [False]
        )

        if detected:

            print(
                "T13 | PASS | Invalid reference detected"
            )

        else:

            print(
                "T13 | FAIL | Invalid reference not detected"
            )

        results.append(detected)

    finally:

        db.driver_locations.delete_one({
            "_id": test_id
        })

        remaining = (
            db.driver_locations.count_documents({
                "_id": test_id
            })
        )

        check_result(
            "T13 temporary document cleanup",
            remaining,
            results
        )


# ==========================================
# Main validation process
# ==========================================

def main(run_negative_test=False):

    results = []

    print("=" * 60)
    print("TVDE Database Integrity Validation")
    print(f"Reference date: {REFERENCE_DATE}")
    print("=" * 60)

    with get_postgres_connection() as conn:

        with conn.cursor() as cur:

            cur.execute("""
                SET TRANSACTION ISOLATION LEVEL
                REPEATABLE READ READ ONLY
            """)

        (
            valid_passengers,
            valid_drivers,
            valid_vehicles,
            trips
        ) = load_reference_data(conn)

        print("\nPOSTGRESQL REFERENCE DATA")

        print(
            "Passengers:", len(valid_passengers)
        )

        print(
            "Drivers:", len(valid_drivers)
        )

        print(
            "Vehicles:", len(valid_vehicles)
        )

        print(
            "Trips:", len(trips)
        )

        print("\n1. POSTGRESQL VALIDATION")

        validate_postgresql(
            conn,
            results
        )

        with get_mongo_client() as client:

            client.admin.command("ping")

            db = get_mongo_database(client)

            print("\n2. DATASET REQUIREMENTS")

            trip_count = len(trips)

            location_count = (
                db.driver_locations.count_documents({})
            )

            print(
                "PostgreSQL trips:", trip_count
            )

            print(
                "MongoDB driver locations:",
                location_count
            )

            check_result(
                "PostgreSQL minimum requirement",
                int(trip_count < 10000),
                results
            )

            check_result(
                "MongoDB minimum requirement",
                int(location_count < 10000),
                results
            )

            print("\n3. CROSS-DATABASE REFERENCES")

            validate_driver_locations(
                db,
                valid_drivers,
                results
            )

            validate_trip_events(
                db,
                trips,
                results
            )

            validate_notifications(
                db,
                valid_passengers,
                valid_drivers,
                trips,
                results
            )

            print("\n4. EVENT CONSISTENCY")

            validate_event_consistency(
                db,
                trips,
                results
            )

            print("\n5. NOTIFICATION CONSISTENCY")

            validate_notification_consistency(
                db,
                trips,
                results
            )

            if run_negative_test:

                print("\n6. NEGATIVE REFERENCE TEST")

                test_invalid_cross_reference(
                    db,
                    valid_drivers,
                    results
                )

                print("\n7. FINAL REFERENCE CHECK")

                validate_driver_locations(
                    db,
                    valid_drivers,
                    results
                )

    passed = sum(results)
    failed = len(results) - passed

    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    print("Checks executed:", len(results))
    print("Checks passed:", passed)
    print("Checks failed:", failed)

    if failed == 0:

        print("Overall result: PASSED")

        return 0

    print("Overall result: FAILED")

    return 1


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--negative-test",
        action="store_true",
        help="Run the T13 orphan reference test."
    )

    args = parser.parse_args()

    raise SystemExit(
        main(args.negative_test)
    )