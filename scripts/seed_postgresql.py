# ADMBD 2026/2027
# Group 17
# TVDE - PostgreSQL Data Seeding

import argparse
import random

from datetime import timedelta
from decimal import Decimal
from collections import Counter

from seed_config import (
    PROFILES,
    REFERENCE_DATE,
    BATCH_SIZE,
    CITIES,
    initialize_random,
    get_postgres_connection
)

fake = initialize_random()


# ==========================================
# Batch insertion
# ==========================================

def insert_batches(conn, query, records):

    total = len(records)

    with conn.cursor() as cur:

        for start in range(0, total, BATCH_SIZE):

            batch = records[
                start:start + BATCH_SIZE
            ]

            cur.executemany(query, batch)

    return total


# ==========================================
# Check database before seeding
# ==========================================

def ensure_empty_database(conn):

    tables = [
        "passenger",
        "driver",
        "vehicle",
        "driver_vehicle",
        "trip",
        "payment",
        "rating"
    ]

    with conn.cursor() as cur:

        cur.execute("""
            LOCK TABLE
                passenger,
                driver,
                vehicle,
                driver_vehicle,
                trip,
                payment,
                rating
            IN SHARE ROW EXCLUSIVE MODE
        """)

        for table in tables:

            cur.execute(
                f"SELECT EXISTS (SELECT 1 FROM {table})"
            )

            if cur.fetchone()[0]:

                raise RuntimeError(
                    f"Table {table} is not empty. "
                    "Seeding cancelled to protect existing data."
                )


# ==========================================
# Seed Passenger
# ==========================================

def seed_passengers(conn, quantity):

    passengers = []

    for i in range(quantity):

        created_at = (
            REFERENCE_DATE
            - timedelta(
                days=random.randint(365, 730)
            )
        )

        status = random.choices(
            ["ACTIVE", "INACTIVE", "SUSPENDED"],
            weights=[95, 4, 1]
        )[0]

        passengers.append((
            fake.first_name(),
            fake.last_name(),
            f"passenger{i}@example.test",
            f"TEST-P-{i:08d}",
            status,
            created_at,
            created_at
        ))

    query = """
        INSERT INTO passenger (
            first_name,
            last_name,
            email,
            phone_number,
            status,
            created_at,
            updated_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    count = insert_batches(
        conn,
        query,
        passengers
    )

    print(f"Passengers inserted: {count}")


# ==========================================
# Seed Driver
# ==========================================

def seed_drivers(conn, quantity):

    drivers = []

    for i in range(quantity):

        created_at = (
            REFERENCE_DATE
            - timedelta(days=730)
        )

        license_expiry = (
            REFERENCE_DATE.date()
            + timedelta(
                days=random.randint(365, 1825)
            )
        )

        drivers.append((
            fake.first_name(),
            fake.last_name(),
            f"driver{i}@example.test",
            f"TEST-D-{i:08d}",
            f"LIC-PT-{i:08d}",
            license_expiry,
            "ACTIVE",
            created_at,
            created_at
        ))

    query = """
        INSERT INTO driver (
            first_name,
            last_name,
            email,
            phone_number,
            license_number,
            license_expiry_date,
            status,
            created_at,
            updated_at
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s
        )
    """

    count = insert_batches(
        conn,
        query,
        drivers
    )

    print(f"Drivers inserted: {count}")


# ==========================================
# Seed Vehicle
# ==========================================

def seed_vehicles(conn, quantity):

    vehicle_models = {
        "Toyota": ["Corolla", "Prius", "Yaris"],
        "Renault": ["Clio", "Megane", "Captur"],
        "Peugeot": ["208", "308", "3008"],
        "Volkswagen": ["Golf", "Polo", "Passat"],
        "Tesla": ["Model 3", "Model Y"],
        "Hyundai": ["Ioniq", "Kona", "Tucson"],
        "Kia": ["Niro", "Ceed", "Sportage"],
        "Dacia": ["Sandero", "Jogger"]
    }

    vehicles = []

    for i in range(quantity):

        make = random.choice(
            list(vehicle_models.keys())
        )

        model = random.choice(
            vehicle_models[make]
        )

        vehicles.append((
            f"TEST-V-{i:08d}",
            make,
            model,
            random.randint(2019, 2024),
            random.choice([4, 4, 4, 6]),
            "ACTIVE",
            REFERENCE_DATE - timedelta(days=730)
        ))

    query = """
        INSERT INTO vehicle (
            registration_number,
            make,
            model,
            manufacture_year,
            capacity,
            status,
            created_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    count = insert_batches(
        conn,
        query,
        vehicles
    )

    print(f"Vehicles inserted: {count}")


# ==========================================
# Seed DriverVehicle
# ==========================================

def seed_driver_vehicles(conn):

    with conn.cursor() as cur:

        cur.execute("""
            SELECT driver_id
            FROM driver
            WHERE status = 'ACTIVE'
            ORDER BY driver_id
        """)

        driver_ids = [
            row[0] for row in cur.fetchall()
        ]

        cur.execute("""
            SELECT vehicle_id
            FROM vehicle
            WHERE status = 'ACTIVE'
            ORDER BY vehicle_id
        """)

        vehicle_ids = [
            row[0] for row in cur.fetchall()
        ]

    random.shuffle(vehicle_ids)

    associations = []

    for driver_id, vehicle_id in zip(
        driver_ids,
        vehicle_ids
    ):

        associations.append((
            driver_id,
            vehicle_id,
            REFERENCE_DATE - timedelta(days=730),
            None,
            True
        ))

    query = """
        INSERT INTO driver_vehicle (
            driver_id,
            vehicle_id,
            valid_from,
            valid_until,
            active
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    count = insert_batches(
        conn,
        query,
        associations
    )

    print(f"Driver-vehicle associations: {count}")


# ==========================================
# Trip generation helpers
# ==========================================

def generate_coordinates(city):

    latitude, longitude = CITIES[city]

    return (
        round(
            latitude + random.uniform(-0.02, 0.02),
            6
        ),
        round(
            longitude + random.uniform(-0.02, 0.02),
            6
        )
    )


def money(cents):

    return Decimal(cents) / Decimal(100)


def generate_price():

    return money(
        random.randint(450, 4500)
    )


def historical_request_time(day_offset):

    hour = random.choices(
        [7, 8, 9, 12, 13, 17, 18, 19, 20, 22],
        weights=[8, 15, 12, 6, 5, 15, 15, 12, 7, 5]
    )[0]

    return (
        REFERENCE_DATE
        - timedelta(days=day_offset)
        + timedelta(
            hours=hour,
            minutes=random.randint(0, 59)
        )
    )


# ==========================================
# Seed Trip
# ==========================================

def seed_trips(conn, quantity):

    with conn.cursor() as cur:

        cur.execute("""
            SELECT passenger_id
            FROM passenger
            WHERE status = 'ACTIVE'
            ORDER BY passenger_id
        """)

        passenger_ids = [
            row[0] for row in cur.fetchall()
        ]

        cur.execute("""
            SELECT driver_id, vehicle_id
            FROM driver_vehicle
            WHERE active = TRUE
            ORDER BY driver_id, vehicle_id
        """)

        pairs = cur.fetchall()

    if not passenger_ids or not pairs:
        raise RuntimeError(
            "No eligible passengers or driver-vehicle pairs."
        )

    # --------------------------------------
    # Trip status distribution
    # --------------------------------------

    desired_progress = quantity * 3 // 100
    desired_assigned = quantity * 2 // 100
    desired_arriving = quantity // 100

    active_total = min(
        desired_progress
        + desired_assigned
        + desired_arriving,
        len(pairs)
    )

    in_progress = active_total * 3 // 6
    assigned = active_total * 2 // 6
    arriving = active_total - in_progress - assigned

    cancelled = quantity * 12 // 100
    requested = quantity * 2 // 100

    completed = (
        quantity
        - in_progress
        - assigned
        - arriving
        - cancelled
        - requested
    )

    states = (
        ["COMPLETED"] * completed
        + ["CANCELLED"] * cancelled
        + ["IN_PROGRESS"] * in_progress
        + ["DRIVER_ASSIGNED"] * assigned
        + ["DRIVER_ARRIVING"] * arriving
        + ["REQUESTED"] * requested
    )

    random.shuffle(states)

    active_pairs = pairs.copy()
    random.shuffle(active_pairs)

    active_passengers = passenger_ids.copy()
    random.shuffle(active_passengers)

    historical_slots = Counter()

    cities = list(CITIES.keys())

    driver_cities = {
        driver_id: random.choices(
            cities,
            weights=[30, 35, 10, 10, 10, 5]
        )[0]
        for driver_id, vehicle_id in pairs
    }

    trips = []

    for status in states:

        passenger_id = random.choice(
            passenger_ids
        )

        driver_id = None
        vehicle_id = None

        accepted_at = None
        started_at = None
        completed_at = None
        cancelled_at = None

        estimated_price = generate_price()
        final_price = None

        city = random.choice(cities)

        # ----------------------------------
        # Completed trips
        # ----------------------------------

        if status == "COMPLETED":

            driver_id, vehicle_id = random.choice(
                pairs
            )

            city = driver_cities[driver_id]

            historical_slots[driver_id] += (
                random.randint(1, 3)
            )

            day_offset = (
                2 + historical_slots[driver_id]
            )

            requested_at = historical_request_time(
                day_offset
            )

            accepted_at = (
                requested_at
                + timedelta(
                    minutes=random.randint(1, 3)
                )
            )

            started_at = (
                accepted_at
                + timedelta(
                    minutes=random.randint(3, 10)
                )
            )

            completed_at = (
                started_at
                + timedelta(
                    minutes=random.randint(5, 50)
                )
            )

            final_price = (
                estimated_price
                * Decimal(random.randint(90, 120))
                / Decimal(100)
            ).quantize(Decimal("0.01"))

        # ----------------------------------
        # Cancelled trips
        # ----------------------------------

        elif status == "CANCELLED":

            requested_at = historical_request_time(
                random.randint(2, 180)
            )

            cancelled_at = (
                requested_at
                + timedelta(
                    minutes=random.randint(1, 10)
                )
            )

        # ----------------------------------
        # Requested trips
        # ----------------------------------

        elif status == "REQUESTED":

            if active_passengers:
                passenger_id = active_passengers.pop()

            requested_at = (
                REFERENCE_DATE
                - timedelta(
                    minutes=random.randint(1, 5)
                )
            )

        # ----------------------------------
        # Active assigned trips
        # ----------------------------------

        else:

            driver_id, vehicle_id = active_pairs.pop()

            if active_passengers:
                passenger_id = active_passengers.pop()

            city = driver_cities[driver_id]

            if status == "IN_PROGRESS":

                requested_at = (
                    REFERENCE_DATE
                    - timedelta(minutes=25)
                )

                accepted_at = (
                    requested_at
                    + timedelta(minutes=2)
                )

                started_at = (
                    accepted_at
                    + timedelta(minutes=5)
                )

            elif status == "DRIVER_ARRIVING":

                requested_at = (
                    REFERENCE_DATE
                    - timedelta(minutes=8)
                )

                accepted_at = (
                    requested_at
                    + timedelta(minutes=2)
                )

            else:

                requested_at = (
                    REFERENCE_DATE
                    - timedelta(minutes=3)
                )

                accepted_at = (
                    requested_at
                    + timedelta(minutes=1)
                )

        pickup_lat, pickup_lon = (
            generate_coordinates(city)
        )

        destination_lat, destination_lon = (
            generate_coordinates(city)
        )

        trips.append((
            passenger_id,
            driver_id,
            vehicle_id,
            pickup_lat,
            pickup_lon,
            destination_lat,
            destination_lon,
            requested_at,
            accepted_at,
            started_at,
            completed_at,
            cancelled_at,
            status,
            estimated_price,
            final_price
        ))

    query = """
        INSERT INTO trip (
            passenger_id,
            driver_id,
            vehicle_id,
            pickup_latitude,
            pickup_longitude,
            destination_latitude,
            destination_longitude,
            requested_at,
            accepted_at,
            started_at,
            completed_at,
            cancelled_at,
            status,
            estimated_price,
            final_price
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
    """

    count = insert_batches(
        conn,
        query,
        trips
    )

    print(f"Trips inserted: {count}")

    print("Trip status distribution:")

    for status, total in sorted(
        Counter(states).items()
    ):
        print(f"  {status}: {total}")


# ==========================================
# Seed Payment
# ==========================================

def seed_payments(conn):

    with conn.cursor() as cur:

        cur.execute("""
            SELECT
                trip_id,
                final_price,
                completed_at
            FROM trip
            WHERE status = 'COMPLETED'
            ORDER BY trip_id
        """)

        completed_trips = cur.fetchall()

    payments = []

    for trip_id, amount, completed_at in completed_trips:

        method = random.choices(
            ["CARD", "MBWAY", "PAYPAL", "CASH"],
            weights=[50, 30, 10, 10]
        )[0]

        status = random.choices(
            ["PAID", "PENDING", "FAILED", "REFUNDED"],
            weights=[92, 3, 3, 2]
        )[0]

        created_at = completed_at

        paid_at = None

        if status in ["PAID", "REFUNDED"]:

            paid_at = (
                created_at
                + timedelta(
                    seconds=random.randint(10, 120)
                )
            )

        payments.append((
            trip_id,
            amount,
            method,
            status,
            f"PAY-{trip_id:012d}",
            created_at,
            paid_at
        ))

    query = """
        INSERT INTO payment (
            trip_id,
            amount,
            method,
            status,
            provider_reference,
            created_at,
            paid_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    count = insert_batches(
        conn,
        query,
        payments
    )

    print(f"Payments inserted: {count}")


# ==========================================
# Seed Rating
# ==========================================

def seed_ratings(conn):

    with conn.cursor() as cur:

        cur.execute("""
            SELECT trip_id, completed_at
            FROM trip
            WHERE status = 'COMPLETED'
            ORDER BY trip_id
        """)

        completed_trips = cur.fetchall()

    comments = {
        1: [
            "Very poor experience.",
            "Service did not meet expectations."
        ],
        2: [
            "Below expectations.",
            "Several issues during the trip."
        ],
        3: [
            "Average experience.",
            "Acceptable service."
        ],
        4: [
            "Good experience.",
            "Everything went well."
        ],
        5: [
            "Excellent experience.",
            "Highly recommended."
        ]
    }

    ratings = []

    for trip_id, completed_at in completed_trips:

        for rater_type, probability in [
            ("PASSENGER", 0.85),
            ("DRIVER", 0.65)
        ]:

            if random.random() > probability:
                continue

            score = random.choices(
                [1, 2, 3, 4, 5],
                weights=[2, 3, 10, 30, 55]
            )[0]

            created_at = (
                completed_at
                + timedelta(
                    minutes=random.randint(1, 120)
                )
            )

            comment = (
                random.choice(comments[score])
                if random.random() < 0.70
                else None
            )

            ratings.append((
                trip_id,
                rater_type,
                score,
                comment,
                created_at
            ))

    query = """
        INSERT INTO rating (
            trip_id,
            rater_type,
            score,
            comment,
            created_at
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    count = insert_batches(
        conn,
        query,
        ratings
    )

    print(f"Ratings inserted: {count}")


# ==========================================
# Main PostgreSQL seeding process
# ==========================================

def main(profile="minimum"):

    initialize_random()

    config = PROFILES[profile]

    print("=" * 60)
    print("TVDE PostgreSQL Data Seeding")
    print(f"Profile: {profile}")
    print(f"Reference date: {REFERENCE_DATE}")
    print("=" * 60)

    with get_postgres_connection() as conn:

        ensure_empty_database(conn)

        seed_passengers(
            conn,
            config["passengers"]
        )

        seed_drivers(
            conn,
            config["drivers"]
        )

        seed_vehicles(
            conn,
            config["vehicles"]
        )

        seed_driver_vehicles(conn)

        seed_trips(
            conn,
            config["trips"]
        )

        seed_payments(conn)

        seed_ratings(conn)

    print("=" * 60)
    print("PostgreSQL seeding completed successfully.")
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
