
# ADMBD 2026/2027
# Group 17
# TVDE - Data Seeding Configuration

import os
import random

import psycopg

from pathlib import Path
from datetime import datetime, timezone
from faker import Faker
from pymongo import MongoClient
from dotenv import load_dotenv


# ==========================================
# Project configuration
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

SEED = 42

REFERENCE_DATE = datetime(
    2026, 11, 1, 0, 0,
    tzinfo=timezone.utc
)

BATCH_SIZE = 1000


# ==========================================
# Dataset profiles
# ==========================================

PROFILES = {
    "minimum": {
        "passengers": 2000,
        "drivers": 300,
        "vehicles": 300,
        "trips": 10000,
        "locations": 40000
    },

    "recommended": {
        "passengers": 10000,
        "drivers": 1000,
        "vehicles": 1000,
        "trips": 50000,
        "locations": 200000
    },

    "extended": {
        "passengers": 50000,
        "drivers": 5000,
        "vehicles": 5000,
        "trips": 250000,
        "locations": 1000000
    }
}


# ==========================================
# Synthetic urban areas
# (latitude, longitude)
# ==========================================

CITIES = {
    "Porto": (41.1579, -8.6291),
    "Lisboa": (38.7223, -9.1393),
    "Braga": (41.5454, -8.4265),
    "Aveiro": (40.6405, -8.6538),
    "Coimbra": (40.2033, -8.4103),
    "Faro": (37.0194, -7.9304)
}


# ==========================================
# Reproducibility
# ==========================================

def initialize_random(seed=SEED):

    random.seed(seed)
    Faker.seed(seed)

    fake = Faker("pt_PT")
    fake.seed_instance(seed)

    return fake


# ==========================================
# PostgreSQL connection
# ==========================================

def get_postgres_connection():

    return psycopg.connect(
        host="127.0.0.1",
        port=5432,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=10,
        options="-c timezone=UTC"
    )


# ==========================================
# MongoDB connection
# ==========================================

def get_mongo_client():

    return MongoClient(
        host="127.0.0.1",
        port=27017,
        username=os.environ[
            "MONGO_INITDB_ROOT_USERNAME"
        ],
        password=os.environ[
            "MONGO_INITDB_ROOT_PASSWORD"
        ],
        authSource="admin",
        tz_aware=True,
        serverSelectionTimeoutMS=5000
    )


def get_mongo_database(client):

    return client[
        os.environ.get(
            "MONGO_DATABASE",
            "tvde_operations"
        )
    ]
