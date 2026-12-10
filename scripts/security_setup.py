# Creates the application, support and backup accounts in PostgreSQL and MongoDB.
# Passwords come from .env and are never printed. Safe to run again (rotates passwords).
#
#   python scripts/security_setup.py [--only pg|mongo]

import argparse
import os
import sys

from pathlib import Path

from psycopg import sql
from pymongo.errors import OperationFailure

sys.path.insert(0, str(Path(__file__).resolve().parent))

from seed_config import (  # noqa: E402  (also loads .env)
    PROJECT_ROOT,
    get_mongo_client,
    get_mongo_database,
    get_postgres_connection,
)


PG_ROLES_FILE = PROJECT_ROOT / "database" / "postgresql" / "08_security_roles.sql"

# Login account -> environment variable holding its password
PG_ACCOUNTS = {
    "tvde_app": "TVDE_PG_APP_PASSWORD",
    "tvde_support": "TVDE_PG_SUPPORT_PASSWORD",
    "tvde_backup": "TVDE_PG_BACKUP_PASSWORD",
}

MONGO_ACCOUNTS = {
    "tvde_app": "TVDE_MONGO_APP_PASSWORD",
    "tvde_support": "TVDE_MONGO_SUPPORT_PASSWORD",
    "tvde_backup": "TVDE_MONGO_BACKUP_PASSWORD",
}

MIN_PASSWORD_LENGTH = 12


# ==========================================
# Password handling
# ==========================================

def read_password(variable):

    value = os.environ.get(variable, "")

    if not value:
        sys.exit(f"ERROR: {variable} is not defined in .env (see .env.example).")

    if value.upper().startswith(("SUBSTITUIR", "REPLACE")):
        sys.exit(f"ERROR: {variable} still contains the placeholder from .env.example.")

    if len(value) < MIN_PASSWORD_LENGTH:
        sys.exit(
            f"ERROR: {variable} must have at least "
            f"{MIN_PASSWORD_LENGTH} characters."
        )

    return value


# ==========================================
# PostgreSQL
# ==========================================

def setup_postgresql():

    passwords = {
        account: read_password(variable)
        for account, variable in PG_ACCOUNTS.items()
    }

    script = PG_ROLES_FILE.read_text(encoding="utf-8")

    with get_postgres_connection() as conn:

        # The SQL file has its own BEGIN/COMMIT
        conn.autocommit = True
        conn.execute(script)
        conn.autocommit = False

        with conn.transaction():
            # Keep the password statements out of the server log
            conn.execute("SET LOCAL log_statement = 'none'")
            conn.execute("SET LOCAL log_min_duration_statement = -1")
            conn.execute("SET LOCAL password_encryption = 'scram-sha-256'")

            for account, password in passwords.items():
                conn.execute(
                    sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(
                        sql.Identifier(account),
                        sql.Literal(password),
                    )
                )

        rows = conn.execute(
            """
            SELECT rolname,
                   rolcanlogin,
                   rolsuper,
                   left(rolpassword, 13) AS password_type
            FROM pg_authid
            WHERE rolname LIKE 'tvde\\_%'
            ORDER BY rolname
            """
        ).fetchall()

    print("PostgreSQL roles:")
    for name, can_login, is_super, password_type in rows:
        print(
            f"  {name:<16} login={str(can_login):<5} "
            f"superuser={str(is_super):<5} password={password_type or '-'}"
        )


# ==========================================
# MongoDB
# ==========================================

APP_COLLECTION_ACTIONS = {
    "driver_locations": ["find", "insert", "update"],
    "trip_events": ["find", "insert"],  # append-only
    "notifications": ["find", "insert", "update"],
}


def upsert_role(db, name, privileges, roles):

    try:
        db.command("createRole", name, privileges=privileges, roles=roles)
        print(f"  role {name}: created")
    except OperationFailure as error:
        if error.code != 51002:  # RoleAlreadyExists
            raise
        db.command("updateRole", name, privileges=privileges, roles=roles)
        print(f"  role {name}: updated")


def upsert_user(db, name, password, roles):

    try:
        db.command(
            "createUser",
            name,
            pwd=password,
            roles=roles,
            mechanisms=["SCRAM-SHA-256"],
        )
        print(f"  user {name}@{db.name}: created")
    except OperationFailure as error:
        if error.code != 51003:  # UserAlreadyExists
            raise
        db.command(
            "updateUser",
            name,
            pwd=password,
            roles=roles,
            mechanisms=["SCRAM-SHA-256"],
        )
        print(f"  user {name}@{db.name}: updated")


def setup_mongodb():

    passwords = {
        account: read_password(variable)
        for account, variable in MONGO_ACCOUNTS.items()
    }

    client = get_mongo_client()

    try:
        operations = get_mongo_database(client)
        admin = client.admin
        db_name = operations.name

        print("MongoDB roles and users:")

        upsert_role(
            operations,
            "tvdeAppRole",
            privileges=[
                {
                    "resource": {"db": db_name, "collection": collection},
                    "actions": actions,
                }
                for collection, actions in APP_COLLECTION_ACTIONS.items()
            ],
            roles=[],
        )

        # authSource = tvde_operations
        upsert_user(
            operations,
            "tvde_app",
            passwords["tvde_app"],
            roles=[{"role": "tvdeAppRole", "db": db_name}],
        )

        upsert_user(
            operations,
            "tvde_support",
            passwords["tvde_support"],
            roles=[{"role": "read", "db": db_name}],
        )

        # backup only; restores are done by tvde_admin
        upsert_user(
            admin,
            "tvde_backup",
            passwords["tvde_backup"],
            roles=[{"role": "backup", "db": "admin"}],
        )

    finally:
        client.close()


# ==========================================
# Main
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="Create the TVDE least-privilege accounts and roles."
    )
    parser.add_argument("--only", choices=["pg", "mongo"])
    args = parser.parse_args()

    if args.only in (None, "pg"):
        setup_postgresql()

    if args.only in (None, "mongo"):
        setup_mongodb()

    print("Security setup completed.")


if __name__ == "__main__":
    main()
