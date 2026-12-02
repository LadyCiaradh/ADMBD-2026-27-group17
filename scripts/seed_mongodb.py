
# ADMBD 2026/2027
# Group 17
# TVDE - MongoDB Data Seeding

import argparse
import random

from bisect import bisect_right
from datetime import timedelta
from collections import defaultdict

from psycopg.rows import dict_row
from bson.int64 import Int64

from seed_config import (
    PROFILES,
    REFERENCE_DATE,
    BATCH_SIZE,
    SEED,
    CITIES,
    initialize_random,
    get_postgres_connection,
    get_mongo_client,
    get_mongo_database
)


# ==========================================
# MongoDB batch insertion
# ==========================================

def insert_batches(collection, documents):

    batch = []
    total = 0

    for document in documents:

        batch.append(document)

        if len(batch) >= BATCH_SIZE:

            result = collection.insert_many(
                batch,
                ordered=True
            )

            total += len(result.inserted_ids)

            batch.clear()

    if batch:

        result = collection.insert_many(
            batch,
            ordered=True
        )

        total += len(result.inserted_ids)

    return total


# ==========================================
# Check MongoDB before seeding
# ==========================================

def ensure_empty_database(db):

    collections = [
        "driver_locations",
        "trip_events",
        "notifications"
    ]

    existing = db.list_collection_names()

    for name in collections:

        if name not in existing:

            raise RuntimeError(
                f"Collection {name} does not exist. "
                "Run the MongoDB schema scripts first."
            )

        if db[name].find_one({}) is not None:

            raise RuntimeError(
                f"Collection {name} is not empty. "
                "Seeding cancelled to protect existing data."
            )


# ==========================================
# Read PostgreSQL authoritative data
# ==========================================

def load_postgresql_data():

    with get_postgres_connection() as conn:

        with conn.cursor(
            row_factory=dict_row
        ) as cur:

            cur.execute("""
                SELECT driver_id
                FROM driver
                WHERE status = 'ACTIVE'
                ORDER BY driver_id
            """)

            driver_ids = [
                row["driver_id"]
                for row in cur.fetchall()
            ]

            cur.execute("""
                SELECT
                    t.trip_id,
                    t.passenger_id,
                    t.driver_id,
                    t.vehicle_id,
                    t.status,
                    t.pickup_latitude,
                    t.pickup_longitude,
                    t.destination_latitude,
                    t.destination_longitude,
                    t.requested_at,
                    t.accepted_at,
                    t.started_at,
                    t.completed_at,
                    t.cancelled_at,
                    t.final_price,
                    p.payment_id,
                    p.status AS payment_status,
                    p.created_at AS payment_created_at
                FROM trip t
                LEFT JOIN payment p
                    ON p.trip_id = t.trip_id
                ORDER BY t.trip_id
            """)

            trips = cur.fetchall()

    if not driver_ids or not trips:

        raise RuntimeError(
            "PostgreSQL data not found. "
            "Run seed_postgresql.py first."
        )

    return driver_ids, trips


# ==========================================
# GeoJSON helpers
# ==========================================

def geo_point(longitude, latitude):

    return {
        "type": "Point",
        "coordinates": [
            round(float(longitude), 6),
            round(float(latitude), 6)
        ]
    }


def pickup_location(trip):

    return geo_point(
        trip["pickup_longitude"],
        trip["pickup_latitude"]
    )


def destination_location(trip):

    return geo_point(
        trip["destination_longitude"],
        trip["destination_latitude"]
    )


def interpolate_location(trip, progress):

    progress = max(
        0.0,
        min(1.0, progress)
    )

    lon1 = float(
        trip["pickup_longitude"]
    )

    lat1 = float(
        trip["pickup_latitude"]
    )

    lon2 = float(
        trip["destination_longitude"]
    )

    lat2 = float(
        trip["destination_latitude"]
    )

    longitude = (
        lon1 + (lon2 - lon1) * progress
    )

    latitude = (
        lat1 + (lat2 - lat1) * progress
    )

    return geo_point(longitude, latitude)


# ==========================================
# Generate driver locations
# ==========================================

def generate_driver_locations(
    driver_ids,
    trips,
    target
):

    driver_trips = defaultdict(list)

    for trip in trips:

        if (
            trip["driver_id"] is not None
            and trip["accepted_at"] is not None
        ):

            driver_trips[
                trip["driver_id"]
            ].append(trip)

    start_times = {}
    home_locations = {}

    for driver_id in driver_ids:

        history = driver_trips[driver_id]

        history.sort(
            key=lambda t: t["accepted_at"]
        )

        start_times[driver_id] = [
            t["accepted_at"]
            for t in history
        ]

        if history:

            home_locations[driver_id] = (
                float(history[0]["pickup_latitude"]),
                float(history[0]["pickup_longitude"])
            )

        else:

            home_locations[driver_id] = (
                random.choice(list(CITIES.values()))
            )

    def location_document(driver_id, timestamp):

        history = driver_trips[driver_id]

        index = bisect_right(
            start_times[driver_id],
            timestamp
        ) - 1

        # Check whether the driver is assigned
        # to a trip at the observation time.

        if index >= 0:

            trip = history[index]

            end_time = (
                trip["completed_at"]
                or trip["cancelled_at"]
            )

            if (
                end_time is None
                or timestamp < end_time
            ):

                location = pickup_location(trip)

                if (
                    trip["started_at"] is not None
                    and timestamp >= trip["started_at"]
                ):

                    start = trip["started_at"]

                    end = (
                        trip["completed_at"]
                        or (start + timedelta(minutes=60))
                    )

                    duration = max(
                        (end - start).total_seconds(),
                        1
                    )

                    progress = (
                        (timestamp - start)
                        .total_seconds()
                        / duration
                    )

                    location = interpolate_location(
                        trip,
                        progress
                    )

                return {
                    "driver_id": Int64(driver_id),
                    "location": location,
                    "availability": "BUSY",
                    "timestamp": timestamp
                }

        # Driver has no assigned trip at this time.

        latitude, longitude = (
            home_locations[driver_id]
        )

        if index >= 0:

            previous_trip = history[index]

            if previous_trip["completed_at"]:

                latitude = float(
                    previous_trip["destination_latitude"]
                )

                longitude = float(
                    previous_trip["destination_longitude"]
                )

        return {
            "driver_id": Int64(driver_id),

            "location": geo_point(
                longitude
                + random.uniform(-0.005, 0.005),
                latitude
                + random.uniform(-0.005, 0.005)
            ),

            "availability": random.choices(
                ["AVAILABLE", "OFFLINE"],
                weights=[85, 15]
            )[0],

            "timestamp": timestamp
        }

    generated = 0

    # Generate observations linked to real trips.

    for trip in trips:

        if trip["driver_id"] is None:
            continue

        timestamps = [
            trip["accepted_at"]
        ]

        if trip["started_at"] is not None:
            timestamps.append(trip["started_at"])

        if trip["completed_at"] is not None:

            timestamps.append(
                trip["completed_at"]
                - timedelta(seconds=1)
            )

        else:

            timestamps.append(
                REFERENCE_DATE
            )

        for timestamp in timestamps:

            if timestamp is None:
                continue

            if generated >= target:
                return

            yield location_document(
                trip["driver_id"],
                timestamp
            )

            generated += 1

    # Generate additional historical observations.

    while generated < target:

        driver_id = random.choice(driver_ids)

        timestamp = (
            REFERENCE_DATE
            - timedelta(
                seconds=random.randint(
                    0,
                    180 * 24 * 60 * 60
                )
            )
        )

        yield location_document(
            driver_id,
            timestamp
        )

        generated += 1


# ==========================================
# Generate Trip Events
# ==========================================

def generate_trip_events(trips):

    for trip in trips:

        trip_id = Int64(trip["trip_id"])

        def event(
            event_type,
            timestamp,
            location=None,
            metadata=None
        ):

            document = {
                "trip_id": trip_id,
                "event_type": event_type,
                "timestamp": timestamp,
                "metadata": metadata or {}
            }

            if location is not None:
                document["location"] = location

            return document

        # Trip requested

        yield event(
            "TRIP_REQUESTED",
            trip["requested_at"],
            pickup_location(trip),
            {
                "passenger_id": Int64(
                    trip["passenger_id"]
                )
            }
        )

        # Driver assignment

        if trip["accepted_at"] is not None:

            yield event(
                "DRIVER_ASSIGNED",
                trip["accepted_at"],
                pickup_location(trip),
                {
                    "driver_id": Int64(
                        trip["driver_id"]
                    ),
                    "vehicle_id": Int64(
                        trip["vehicle_id"]
                    )
                }
            )

        # Driver approaching pickup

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

            arriving_at = (
                accepted + (end - accepted) / 2
            )

            yield event(
                "DRIVER_ARRIVING",
                arriving_at,
                pickup_location(trip)
            )

        # Trip started

        if trip["started_at"] is not None:

            yield event(
                "TRIP_STARTED",
                trip["started_at"],
                pickup_location(trip)
            )

        # Trip completed

        if trip["completed_at"] is not None:

            yield event(
                "TRIP_COMPLETED",
                trip["completed_at"],
                destination_location(trip),
                {
                    "final_price_cents": int(
                        trip["final_price"] * 100
                    ),
                    "currency": "EUR"
                }
            )

        # Trip cancelled

        if trip["cancelled_at"] is not None:

            yield event(
                "TRIP_CANCELLED",
                trip["cancelled_at"],
                metadata={
                    "reason": "PASSENGER_CANCELLED"
                }
            )

        # Payment registered

        if trip["payment_id"] is not None:

            yield event(
                "PAYMENT_REGISTERED",
                trip["payment_created_at"],
                metadata={
                    "payment_id": Int64(
                        trip["payment_id"]
                    ),
                    "payment_status": trip[
                        "payment_status"
                    ]
                }
            )


# ==========================================
# Generate Notifications
# ==========================================

def generate_notifications(trips):

    def notification(
        recipient_type,
        recipient_id,
        trip_id,
        notification_type,
        message,
        created_at
    ):

        status = "UNREAD"
        read_at = None

        candidate_read_at = (
            created_at
            + timedelta(
                minutes=random.randint(1, 120)
            )
        )

        if (
            random.random() < 0.80
            and candidate_read_at <= REFERENCE_DATE
        ):

            status = "READ"
            read_at = candidate_read_at

        return {
            "recipient_type": recipient_type,
            "recipient_id": Int64(recipient_id),
            "type": notification_type,
            "message": message,
            "related_trip_id": Int64(trip_id),
            "status": status,
            "created_at": created_at,
            "read_at": read_at
        }

    for trip in trips:

        trip_id = trip["trip_id"]
        passenger_id = trip["passenger_id"]

        if trip["status"] == "COMPLETED":

            yield notification(
                "PASSENGER",
                passenger_id,
                trip_id,
                "TRIP_COMPLETED",
                "Your trip has been completed.",
                trip["completed_at"]
            )

            yield notification(
                "DRIVER",
                trip["driver_id"],
                trip_id,
                "TRIP_COMPLETED",
                "The trip has been completed.",
                trip["completed_at"]
            )

        elif trip["status"] == "CANCELLED":

            yield notification(
                "PASSENGER",
                passenger_id,
                trip_id,
                "TRIP_CANCELLED",
                "Your trip has been cancelled.",
                trip["cancelled_at"]
            )

        elif trip["driver_id"] is not None:

            yield notification(
                "PASSENGER",
                passenger_id,
                trip_id,
                "DRIVER_ASSIGNED",
                "Your driver has been assigned.",
                trip["accepted_at"]
            )

        else:

            yield notification(
                "PASSENGER",
                passenger_id,
                trip_id,
                "TRIP_REQUESTED",
                "Your trip request has been received.",
                trip["requested_at"]
            )


# ==========================================
# Main MongoDB seeding process
# ==========================================

def main(profile="minimum"):

    initialize_random(SEED + 1)

    config = PROFILES[profile]

    print("=" * 60)
    print("TVDE MongoDB Data Seeding")
    print(f"Profile: {profile}")
    print(f"Reference date: {REFERENCE_DATE}")
    print("=" * 60)

    driver_ids, trips = load_postgresql_data()

    if len(trips) != config["trips"]:

        raise RuntimeError(
            "PostgreSQL trip count does not match "
            f"the selected profile: {profile}"
        )

    print(f"PostgreSQL drivers loaded: {len(driver_ids)}")
    print(f"PostgreSQL trips loaded: {len(trips)}")

    with get_mongo_client() as client:

        client.admin.command("ping")

        db = get_mongo_database(client)

        ensure_empty_database(db)

        locations_count = insert_batches(
            db.driver_locations,
            generate_driver_locations(
                driver_ids,
                trips,
                config["locations"]
            )
        )

        print(
            f"Driver locations inserted: {locations_count}"
        )

        events_count = insert_batches(
            db.trip_events,
            generate_trip_events(trips)
        )

        print(
            f"Trip events inserted: {events_count}"
        )

        notifications_count = insert_batches(
            db.notifications,
            generate_notifications(trips)
        )

        print(
            f"Notifications inserted: {notifications_count}"
        )

    print("=" * 60)
    print("MongoDB seeding completed successfully.")
    print("=" * 60)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--profile",
        choices=PROFILES.keys(),
        default="minimum"
    )

    args = parser.parse_args()

    main(args.profile)