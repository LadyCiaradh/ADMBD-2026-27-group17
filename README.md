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
| Application layer | Django (proposed in Iteration 1, **not implemented**) | Replaced in the prototype by Python scripts (psycopg 3, PyMongo) |
| Relational DBMS | PostgreSQL 17 | Transactional and business data |
| Non-relational DBMS | MongoDB 8.0 | Operational data, driver locations, trip events and notifications |
| Prototype Deployment | Docker Compose | Local deployment of both DBMSs (implemented) |


## 4. Repository Structure

```text
├── README.md
├── instructions.md          # Step-by-step execution guide (setup, seeding, tests, backups, drill)
├── docker-compose.yml       # PostgreSQL 17 and MongoDB 8.0 containers
├── requirements.txt         # Pinned Python dependencies
├── .env.example             # Template for local credentials (copy to .env)
├── config/postgresql/       # pg_hba.conf, pg_ident.conf
├── database/
│   ├── postgresql/          # 01_schema ... 09_logging_audit (.sql)
│   └── mongodb/             # 01_collections ... 07_logging_audit (.js)
├── scripts/                 # Seeding, validation, benchmark, security, logging, backup, recovery drill
├── evidence/                # Results of each part (schema_and_seeding, query_tuning, security,
│                            #   logging_auditing, backup_recovery, incident_response)
└── docs/
    ├── iteration1/          # Iteration 1 report (sections 1-8) and diagrams/
    └── iteration2/          # Iteration 2 report: 6 part files (01-06) and the consolidated
                             #   ADMBD-2026-27-group17-it2.md used to generate the PDF
```

The `docs/iteration1/diagrams/` directory contains database models in DBML and PNG formats, as well as deployment, backup, and scalability diagrams.

## How to Run

Full commands are in [instructions.md](instructions.md). Summary:

**Prerequisites:** Git, Docker Desktop (or Docker Engine with Compose v2), Python 3.12 or 3.13. Reference environment: 16 GB laptop with 7.4 GiB available to Docker. With the `recommended` profile, the data takes about 40 MiB in PostgreSQL and 22 MiB in MongoDB (compressed), plus the Docker images.

**Versions:** PostgreSQL 17 (`postgres:17`), MongoDB 8.0 (`mongo:8.0`); Python packages pinned in [requirements.txt](requirements.txt).

**Configuration:** copy `.env.example` to `.env` and set the passwords. `.env` is ignored by Git.

**Execution order:**

1. `docker compose up -d` (start both databases)
2. Install the PostgreSQL schema and the MongoDB collections (`database/postgresql/01_schema.sql`, `02_constraints.sql`; `database/mongodb/01_collections.js`, `02_validation.js`)
3. Create the Python environment and install `requirements.txt`
4. `python scripts/seed_all.py --profile recommended` (generate data; the default profile is `minimum`)
5. Create the indexes (`06_indexes.sql`, `05_indexes.js`), then `python scripts/validate_data.py`. Optional: `scripts/benchmark.py`
6. Security: `scripts/security_setup.py` and `scripts/security_tests.py`
7. Logging and auditing: apply `09_logging_audit.sql` and `07_logging_audit.js`, then `scripts/logging_audit.py`
8. Backup and restore: `scripts/backup_restore.py`
9. Incident drill: `scripts/recovery_drill.py`

## 5. Iteration 1 — Documentation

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


## Iteration 2 — Documentation

- [Iteration 2 report, Parts 1-6](docs/iteration2/): [01 Schema and seeding](docs/iteration2/01_schema_and_seeding.md), [02 Query testing and tuning](docs/iteration2/02_query_testing_and_tuning.md), [03 Security](docs/iteration2/03_security_and_access_management.md), [04 Logging and auditing](docs/iteration2/04_logging_and_auditing.md), [05 Backup and recovery](docs/iteration2/05_backup_and_recovery.md), [06 Incident response plan](docs/iteration2/06_incident_response_plan.md)
- [Consolidated report (source of the PDF)](docs/iteration2/ADMBD-2026-27-group17-it2.md)
- [Evidence](evidence/)

## 6. Project Status

**Current phase:** Iteration 2 — Implementation and Validation (parts 1-6 implemented; see `docs/iteration2/`).

**Iteration 1 deadline:** November 8, 2026 (tag `iteration1`)  
**Iteration 2 deadline:** December 18, 2026 (tag `iteration2`)

## 7. Project Scope

The implementation focuses on database administration rather than the development of a complete commercial ride-hailing application.

The main areas of work include:

- Database design and data integrity.
- SQL and NoSQL database administration.
- Security and access control.
- Database performance and indexing.
- Backup and recovery procedures.
- Scalability and availability planning.
- Workload analysis and technical validation.
