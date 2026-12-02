
# ADMBD 2026/2027
# Group 17
# TVDE - Complete Data Seeding

import argparse
import time

from seed_config import (
    PROFILES,
    get_mongo_client,
    get_mongo_database
)

from seed_postgresql import main as seed_postgresql

from seed_mongodb import (
    main as seed_mongodb,
    ensure_empty_database
)


def main(profile):

    start_time = time.perf_counter()

    print("=" * 60)
    print("TVDE Complete Data Seeding")
    print(f"Selected profile: {profile}")
    print("=" * 60)

    # Check MongoDB before modifying PostgreSQL.

    with get_mongo_client() as client:

        db = get_mongo_database(client)

        ensure_empty_database(db)

    print("\nSTEP 1 - PostgreSQL")

    seed_postgresql(profile)

    print("\nSTEP 2 - MongoDB")

    seed_mongodb(profile)

    elapsed = time.perf_counter() - start_time

    print("=" * 60)
    print("All databases seeded successfully.")
    print(f"Execution time: {elapsed:.2f} seconds")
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
