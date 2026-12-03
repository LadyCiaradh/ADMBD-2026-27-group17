# ADMBD-2026-27-group17

**Academic Year:** 2026/2027  
**Institution:** ISEP  
**Course:** ADMBD
**Project:** Ride-Hailing Platform (TVDE)  
**Repository:** [ADMBD-2026-27-group17](https://github.com/LadyCiaradh/ADMBD-2026-27-group17)

## 1. Project Overview

This project is developed as part of the Database Administration course at ISEP.

The objective is to design and develop a Ride-Hailing Platform (TVDE) that connects passengers with drivers and supports the management of trips, vehicles, payments, ratings, and operational information.

The project adopts a **polyglot persistence architecture**, combining relational and non-relational database management systems to address different data consistency, storage, and workload requirements.

The project is organized into two iterations:

- **Iteration 1 — Specification and Planning:** Requirements analysis, database technology selection, conceptual data models, deployment architecture, backup policy, and scalability planning.
- **Iteration 2 — Implementation and Validation:** Database implementation, administration, security configuration, performance evaluation, backup and recovery testing, and demonstration.

## 2. Project Team

| Student Number | Student Name |
|---|---|
| 1221715 | Jorge Cruz |
| 1131504 | Joana Soares |
| 1201806 | João Veríssimo |
| 1250522 | João Fonseca |
| 1211622 | Rafael Fonseca |


## 3. Technology Stack

The following technologies have been selected for the project:

| Component | Technology | Purpose |
|---|---|---|
| Backend | Django (Python) | Application logic and database integration |
| Relational DBMS | PostgreSQL | Transactional and business data |
| Non-relational DBMS | MongoDB | Operational data, driver locations, trip events and notifications |
| Prototype Deployment | Docker Compose | Local development and testing |



## 4. Local database setup — Iteration 2

This guide allows each group member to reproduce the PostgreSQL and MongoDB environment on their own computer. No shared VM or database dump is required. Git contains the scripts, not the contents of the local Docker volumes.

### Step 1 — Install prerequisites

- [Git](https://git-scm.com/downloads)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/macOS), or Docker Engine with the Compose v2 plugin on Linux.
- [Python](https://www.python.org/downloads/) (Python 3.12 or 3.13 recommended, subject to availability of the pinned dependencies).
- [Visual Studio Code](https://code.visualstudio.com/) (optional).
- DBeaver and MongoDB Compass (optional graphical clients).

On Windows, enable the WSL 2 backend in Docker Desktop and start Docker Desktop. Open PowerShell (or the VS Code terminal) and check:

```powershell
git --version
docker --version
docker compose version
docker info
python --version
```

On Linux/macOS, use `python3` if `python` is unavailable. The Docker daemon must be running and your account must be authorized to use it.

### Step 2 — Clone the repository

Open a terminal in the directory where you want to store the project:

```bash
git clone --branch main https://github.com/LadyCiaradh/ADMBD-2026-27-group17.git
cd ADMBD-2026-27-group17
git branch --show-current
git rev-parse --short HEAD
```

Use the **main** branch: it contains the implemented database setup. The older iteration2/schema-and-seeding branch contains placeholders and is not the installation baseline.

If you already cloned the repository, check for uncommitted changes before switching branches:

```bash
git status
git switch main
git pull --ff-only origin main
```

Do not discard local changes. Record the commit SHA when comparing experiments. Run all subsequent terminal commands from the repository root.

### Step 3 — Configure local credentials

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux/macOS (Bash):

```bash
cp .env.example .env
```

Only copy the template if a local .env does not already exist. Open .env in your editor and replace the two password placeholders with strong, unique local passwords:

```dotenv
POSTGRES_DB=tvde
POSTGRES_USER=tvde_admin
POSTGRES_PASSWORD=REPLACE_WITH_LOCAL_PASSWORD

MONGO_INITDB_ROOT_USERNAME=tvde_admin
MONGO_INITDB_ROOT_PASSWORD=REPLACE_WITH_ANOTHER_LOCAL_PASSWORD
MONGO_DATABASE=tvde_operations
```

Keep the database and username values as shown because the schema scripts and commands depend on these names. Use passwords that do not require Compose interpolation or shell escaping, for example long random alphanumeric strings. Never commit or share .env. Verify:

```bash
git check-ignore .env
git ls-files -- .env
```

The first command should print .env; the second should print nothing.

### Step 4 — Start the databases

```bash
docker compose config --quiet
docker compose pull
docker compose up -d
docker compose ps
```

The Compose file starts:

| Service | Container | Image | Host address | Database |
|---|---|---|---|---|
| postgres | tvde_postgres | postgres:17 | 127.0.0.1:5432 | tvde |
| mongodb | tvde_mongodb | mongo:8.0 | 127.0.0.1:27017 | tvde_operations |

The ports are bound to loopback. Each team member has independent local databases and named volumes.

Wait until PostgreSQL is ready:

```bash
docker exec tvde_postgres pg_isready -U tvde_admin -d tvde
```

Check MongoDB authentication (enter your MongoDB password when prompted):

```bash
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --eval "db.adminCommand({ping:1})" -p
```

Expected: PostgreSQL accepts connections and MongoDB reports ok: 1. If either fails, inspect the service logs before continuing.

### Step 5 — Install the PostgreSQL schema

**First installation only.** Docker Compose does not automatically execute the SQL or JavaScript schema files. Run these commands in order, stopping if any command fails. They work in PowerShell and Bash.

```bash
docker cp database/postgresql/01_schema.sql tvde_postgres:/tmp/01_schema.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/01_schema.sql

docker cp database/postgresql/02_constraints.sql tvde_postgres:/tmp/02_constraints.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/02_constraints.sql
```

The first script creates the seven tables. The second installs additional constraints, functions and triggers. Both should finish with COMMIT.

Verify:

```bash
docker exec tvde_postgres psql -U tvde_admin -d tvde -c '\dt'
docker exec tvde_postgres psql -U tvde_admin -d tvde -c '\df public.*'
```

Expected tables: passenger, driver, vehicle, driver_vehicle, trip, payment and rating.

### Step 6 — Install the MongoDB schema

**First installation only.** Enter your MongoDB password when requested.

```bash
docker cp database/mongodb/01_collections.js tvde_mongodb:/tmp/01_collections.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/01_collections.js -p

docker cp database/mongodb/02_validation.js tvde_mongodb:/tmp/02_validation.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/02_validation.js -p
```

The first script creates three collections; the second adds geographic and notification validation rules. Do not rerun these setup scripts on an already initialized database.

Verify:

```bash
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p
```

Inside mongosh:

```javascript
use tvde_operations
show collections
db.getCollectionInfos({name: "driver_locations"})
exit
```

Expected collections: driver_locations, trip_events and notifications.

### Step 7 — Create the Python environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use a session-only policy or call the virtual environment interpreter directly:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Verify dependencies and connections:

```bash
python -c "import faker, psycopg, pymongo, dotenv; print('Dependencies OK')"
python -c "from scripts.seed_config import get_postgres_connection; c=get_postgres_connection(); print('PostgreSQL OK'); c.close()"
python -c "from scripts.seed_config import get_mongo_client; c=get_mongo_client(); print(c.admin.command('ping')); c.close()"
```

Use the pinned requirements rather than upgrading dependencies independently. If a pinned version cannot be installed on your platform, record the error and coordinate with the group before modifying requirements.txt.

### Step 8 — Generate synthetic data

Choose ONE profile on an empty, initialized database:

| Profile | Passengers | Drivers | Vehicles | Trips | Driver locations |
|---|---:|---:|---:|---:|---:|
| minimum | 2,000 | 300 | 300 | 10,000 | 40,000 |
| recommended | 10,000 | 1,000 | 1,000 | 50,000 | 200,000 |
| extended | 50,000 | 5,000 | 5,000 | 250,000 | 1,000,000 |

Payments, ratings, events and notifications are derived from the trips. Use **minimum** for a first functional installation or **recommended** for the agreed performance baseline if the group chooses it. All members comparing performance should use the same profile and commit.

```bash
python scripts/seed_all.py --profile minimum
```

Alternatively, for a fresh environment where a larger dataset is required:

```bash
python scripts/seed_all.py --profile recommended
```

Do not run both commands on the same populated database. The script runs PostgreSQL first and MongoDB second. It refuses to overwrite existing data. The seed and reference date are defined in scripts/seed_config.py. Generated IDs may vary with database history.

If PostgreSQL completed successfully but MongoDB failed before inserting any documents, resolve the error and run only:

```bash
python scripts/seed_mongodb.py --profile minimum
```

Use the original profile. If MongoDB contains partially inserted documents, stop and inspect or restore the local dataset before retrying. Do not blindly rerun the full seeding process.

### Step 9 — Verify and validate the dataset

```bash
python scripts/validate_data.py
```

Expected: Overall result: PASSED; exit code 0. Run with no concurrent writers for a stable comparison.

Check the main PostgreSQL table:

```bash
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "SELECT COUNT(*) FROM trip;"
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "SELECT status, COUNT(*) FROM trip GROUP BY status ORDER BY status;"
```

Check MongoDB:

```bash
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p
```

Inside mongosh:

```javascript
use tvde_operations
db.driver_locations.countDocuments({})
db.trip_events.countDocuments({})
db.notifications.countDocuments({})
exit
```

For minimum, expect 10,000 trips and 40,000 driver locations. For recommended, expect 50,000 trips and 200,000 driver locations.

### Step 10 — Optional integrity tests

Execute on the local test database, not during another member's workload or a performance measurement.

```bash
docker cp database/postgresql/03_validation.sql tvde_postgres:/tmp/03_validation.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/03_validation.sql

docker cp database/postgresql/04_negative_tests.sql tvde_postgres:/tmp/04_negative_tests.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/04_negative_tests.sql

docker cp database/mongodb/03_negative_tests.js tvde_mongodb:/tmp/03_negative_tests.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/03_negative_tests.js -p

python scripts/validate_data.py --negative-test
```

Check each PASS/FAIL line. PostgreSQL negative tests roll back changes, but identity sequences may advance. The cross-database test intentionally inserts a temporary orphan reference, detects it, and removes it. An intermediate FAIL during that test is expected; the final overall result should be PASSED.

### Step 11 — Collect baseline statistics

Use the same profile used for seeding:

```bash
python scripts/database_stats.py --profile minimum
```

This reports actual counts, table/collection storage and index sizes and exports statistics to evidence/schema_and_seeding/. It does not generate data. Use --profile recommended if you generated that profile. Preserve existing baseline evidence before running again; the export files use fixed names.

### Step 12 — Connect using graphical clients (optional)

| Setting | DBeaver (PostgreSQL) | MongoDB Compass |
|---|---|---|
| Host | 127.0.0.1 | 127.0.0.1 |
| Port | 5432 | 27017 |
| Database | tvde | tvde_operations |
| Username | tvde_admin | tvde_admin |
| Password | Your local PostgreSQL password | Your local MongoDB password |
| Authentication database | Not applicable | admin |

The administrator credentials are for local setup and testing. Security experiments should use appropriate separate users and roles.

### Step 13 — Stop and restart without losing data

```bash
docker compose stop
docker compose start
```

Alternatively, docker compose down removes containers and networks but preserves the named volumes by default. To recreate the containers and reuse the data:

```bash
docker compose down
docker compose up -d
```

Do not repeat schema installation or seeding when resuming an existing environment.

### Step 14 — Reset the local environment (only when necessary)

> **WARNING:** The following command permanently removes the local Compose database volumes and all their contents, including changes made for other experiments. Back up any data you need and confirm the correct project before proceeding. Never run this on a shared or production environment.

```bash
docker compose down -v
docker compose up -d
```

After both services are ready, repeat Steps 5, 6, 8 and 9 (reuse the existing Python environment and local credentials). This is also how to switch dataset profiles after backing up the old dataset.

### Step 15 — Troubleshooting

| Problem | Action |
|---|---|
| Docker daemon unavailable | Start Docker Desktop or the Docker service. |
| Port 5432 or 27017 already in use | Identify and stop the conflicting local service if safe. If changing ports, also update scripts/seed_config.py and client settings. |
| Container name already in use | Inspect docker ps -a; do not remove another project's container without checking ownership and data. |
| Authentication failed | Check your local .env and the password used to initialize the existing volume. Changing .env does not reset existing database users. |
| Relation or collection already exists | Schema installation was already run; inspect existing objects instead of rerunning blindly. |
| Table or collection is not empty | Seeding protection is working; validate existing data or perform an intentional backed-up reset. |
| Missing Python module | Activate .venv and install requirements.txt. |
| Script missing or empty | Check that you are on main and that git pull succeeded. |

Useful diagnostics:

```bash
docker compose ps
docker compose logs --tail=100 postgres
docker compose logs --tail=100 mongodb
git status
git branch --show-current
```

Do not share logs containing credentials.

### Step 16 — Team workflow

Create a separate branch for your own administration tasks from the agreed baseline commit. Keep credentials, virtual environments and backups out of Git. Do not overwrite another member's evidence or change shared schema scripts without coordination.

```bash
git switch -c feature/my-task
git status
```

The baseline is ready when both services are running, seven SQL tables and three MongoDB collections exist, the chosen dataset is populated, validation passes, and the baseline statistics have been recorded.


## 5. Repository structure

```text
.env.example
.gitignore
docker-compose.yml
requirements.txt
database/
  postgresql/   # Schema, constraints and validation tests
  mongodb/      # Collections, validators and negative tests
scripts/        # Seeding, validation and statistics
docs/
  iteration1/
  iteration2/
evidence/schema_and_seeding/
```

## 6. Iteration 1 — Documentation

The following documentation is currently available:

1. [Project Description and Requirements](docs/iteration1/01-project-description-requirements.md)
2. [Selection of Database Technologies](docs/iteration1/02-database-technologies.md)
3. [Database Models Specification](docs/iteration1/03-database-models.md)
4. [Deployment and Architecture Analysis](docs/iteration1/04-deployment-architecture.md)
5. [Backup Policy Specification](docs/iteration1/05-backup-policy.md)
6. [Scalability and Elasticity Plan](docs/iteration1/06-scalability-elasticity.md)
7. [Use of Generative AI Tools](docs/iteration1/07-generative-ai.md)
8. [Project Repository and Group Self-Evaluation](docs/iteration1/08-self-assessment.md)

Additional documentation:

- [Iteration 1 Documentation Index](docs/iteration1/README.md)
- [Technical Diagrams](docs/iteration1/diagrams/)



## 7. Iteration 2 — Documentation

- [Schema Implementation and Data Seeding](docs/iteration2/01_schema_and_seeding.md)

**Current phase:** Iteration 2 — Implementation and Validation.

## 8. Project Scope

The implementation will focus on database administration rather than the development of a complete commercial ride-hailing application.

The main areas of work include:

- Database design and data integrity.
- SQL and NoSQL database administration.
- Security and access control.
- Database performance and indexing.
- Backup and recovery procedures.
- Scalability and availability planning.
- Workload analysis and technical validation.
