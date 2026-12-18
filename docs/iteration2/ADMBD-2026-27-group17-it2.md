# Ride-Hailing Platform (TVDE)

## Iteration 2 Report: Implementation and Demonstration (Final Report — Iterations 1 and 2)

## How This Report Is Organised

- **Sections 1–6** summarise the Iteration 1 specification (tag `iteration1`). They describe the **proposed** design. Where the design was revised after the feedback, the section points to Appendix B.
- **Section 7** links the two iterations: the real environment, the data per DBMS, the changes from Iteration 1 and what was implemented versus only proposed.
- **Sections 8–13** correspond to Parts 1–6 of the Iteration 2 requirements (Part *n* = Section *n* + 7). Each one states what was done, the results and the limitations.
- **Sections 14–15** cover the use of Generative AI, the repository and the group self-evaluation (as in Iteration 1).
- **Appendix A** lists the improvements to the Iteration 1 components. **Appendix B** answers the Iteration 1 feedback on deployment and scalability.

Detailed procedures and raw outputs are kept in the repository and referenced in each section: `docs/iteration2/01_*.md` to `06_*.md`, `evidence/` and `instructions.md`.

## Requirements Traceability

| Requirement | Report section | Main artefacts in the repository |
|---------------------------------------------------|-----------|----------------------------------------------------------|
| **Iteration 1** | | |
| Project description, actors, use cases, requirements, workloads | 1 | — |
| Selection of SQL and NoSQL DBMSs, alternatives | 2 | — |
| Database models specification | 3 | `docs/iteration1/diagrams/relational-model.png`, `docs/iteration1/diagrams/mongodb-model.png` |
| Deployment and architecture analysis | 4 | `docs/iteration1/diagrams/` (architecture and deployment diagrams) |
| Backup policy specification | 5 | `docs/iteration1/diagrams/backup-recovery-strategy.png` |
| Scalability and elasticity plan | 6 | `docs/iteration1/diagrams/scalability-strategy.png` |
| **Iteration 2** | | |
| Actual environment and differences from the proposed architecture | 7.1 | `docker-compose.yml`, `requirements.txt` |
| Data and operations per DBMS; identification of related data across DBMSs; duplicated data | 7.2, 8.4 | `scripts/validate_data.py` |
| Changes from Iteration 1 and their justification | 7.3, 12.1 | — |
| Proposed vs implemented and tested features | 7.4 | — |
| Part 1 – Schema implementation and data seeding | 8 | `database/postgresql/01_schema.sql`, `02_constraints.sql`, `04_negative_tests.sql`; `database/mongodb/01_collections.js`, `02_validation.js`, `03_negative_tests.js`; `scripts/seed_config.py`, `seed_postgresql.py`, `seed_mongodb.py`, `seed_all.py`, `validate_data.py`, `database_stats.py`; `evidence/schema_and_seeding/` |
| Part 2 – Query testing and server tuning | 9 | `database/postgresql/05_operations.sql`, `06_indexes.sql`, `07_drop_indexes.sql`; `database/mongodb/04_operations.js`, `05_indexes.js`, `06_drop_indexes.js`; `scripts/benchmark.py`; `evidence/query_tuning/` |
| Part 3 – Security and access management | 10 | `database/postgresql/08_security_roles.sql`; `config/postgresql/pg_hba.conf`, `pg_ident.conf`; `scripts/security_setup.py`, `security_tests.py`; `.env.example`; `evidence/security/` |
| Part 4 – Logging and auditing | 11 | `docker-compose.yml`; `database/postgresql/09_logging_audit.sql`; `database/mongodb/07_logging_audit.js`; `scripts/logging_audit.py`; `evidence/logging_auditing/` |
| Part 5 – Backup and recovery | 12 | `scripts/backup_restore.py`; `evidence/backup_recovery/` |
| Part 6 – Incident response and data recovery plan | 13 | `scripts/recovery_drill.py`; `evidence/incident_response/` |
| Part 7 – README, execution instructions, repository, tag | 15.2 | `README.md`, `instructions.md` |
| Use of Generative AI | 14 | — |
<<<<<<< HEAD
| Member contributions and group self-evaluation | 15.3, 15.4 | — |
| Improvements to Iteration 1 and response to its feedback | Appendix A | — |
=======
| Member contributions and group self-evaluation | 15.3 | — |
| Improvements to Iteration 1 | Appendix A | — |
| Response to Iteration 1 feedback (architecture diagram, on-premises vs cloud with costs and metrics, load–growth–scaling link, thresholds and trade-offs) | Appendix B | `docs/iteration2/diagrams/` (Figures B.1–B.3 and their Graphviz sources) |
>>>>>>> 6dd0e28025975b0f71f069aa631c586356931740

# 1. Project Description and Requirements

## 1.1 Domain and Motivation

The project is a ride-hailing (TVDE) platform. Passengers request trips, drivers accept them with an authorised vehicle, the trip goes through a controlled lifecycle and ends with a payment and ratings. The domain was chosen because it combines two very different kinds of data. Trips and payments need strong consistency, since an error there means a wrong charge or a trip given to two drivers. Driver positions and trip events, on the other hand, arrive continuously and in large volume. This makes the domain a natural case for using a relational and a non-relational DBMS together.

## 1.2 Actors

| Actor | Main responsibilities |
|---------------|---------------------------------------------------------------------------------------------------------|
| Passenger | Manages the account, requests and cancels trips, follows the trip, consults history and payments, rates the driver, receives notifications |
| Driver | Manages the profile and authorised vehicles, changes availability, sends location, accepts or rejects requests, updates the trip state, rates passengers |
| Administrator | Manages accounts and vehicles, suspends accounts, inspects trips and payments, investigates failed operations |
| Support operator | Searches users and trips, inspects the events and payment of a trip, follows incidents |

## 1.3 Use Cases

| ID | Actor | Use Case |
|---|---|---|
| UC01 | Passenger | Register account |
| UC02 | Passenger | Manage profile |
| UC03 | Passenger | Request trip |
| UC04 | Passenger | Cancel trip |
| UC05 | Passenger | View trip status |
| UC06 | Passenger | View trip history |
| UC07 | Passenger | Rate driver |
| UC08 | Driver | Manage profile |
| UC09 | Driver | Manage availability |
| UC10 | Driver | Update current location |
| UC11 | Driver | Receive trip request |
| UC12 | Driver | Accept/reject trip |
| UC13 | Driver | Start trip |
| UC14 | Driver | Complete trip |
| UC15 | Driver | Rate passenger |
| UC16 | System | Register payment |
| UC17 | System | Generate notification |
| UC18 | Administrator | Manage users |
| UC19 | Administrator | Manage vehicles |
| UC20 | Administrator | Inspect trips/payments |
| UC21 | Support Operator | Investigate trip incident |

The core use case in this system is **Request Trip (UC03)**. The passenger inputs his/her pick-up location and destination, and a new trip request gets created. The system finds a suitable available driver and puts him/her in a position to accept the request.

When a driver accepts the request (UC12), the trip gets assigned to that particular driver and his/her current car. The trip will move through all its states till it gets either completed or cancelled.

During the course of the trip, many operational events and location data may be created at frequent intervals. When the trip gets completed, all the details of that particular trip get saved in the system and its related payment process is also noted. The passengers and drivers may rate the completed trips.

**Trip lifecycle.** `REQUESTED → DRIVER_ASSIGNED → DRIVER_ARRIVING → IN_PROGRESS → COMPLETED`, with `CANCELLED` allowed before the trip starts. The trip state is critical business data, so invalid transitions must be impossible.

## 1.4 Functional Requirements

| ID | Requirement |
|-------|-----------------------------------------------------------------------------------------------------------------|
| FR01 | The system shall allow passengers to create and manage an account. |
| FR02 | The system shall allow drivers to maintain a driver profile. |
| FR03 | The system shall maintain information about vehicles authorized for use on the platform. |
| FR04 | The system shall allow drivers to change their availability status. |
| FR05 | The system shall receive and maintain the current location of available/active drivers. |
| FR06 | The system shall allow passengers to request a trip by specifying pickup and destination locations. |
| FR07 | The system shall associate a trip request with an eligible driver. |
| FR08 | The system shall allow a driver to accept or reject a trip request. |
| FR09 | The system shall maintain the lifecycle and current status of each trip. |
| FR10 | The system shall allow eligible trips to be cancelled. |
| FR11 | The system shall record the final price and payment information associated with a completed trip. |
| FR12 | The system shall allow passengers to consult their trip history. |
| FR13 | The system shall allow drivers to consult their trip history. |
| FR14 | The system shall allow passengers and drivers to rate each other after a completed trip. |
| FR15 | The system shall generate and store relevant notifications. |
| FR16 | The system shall record relevant operational events generated during a trip. |
| FR17 | Administrators shall be able to manage users, drivers and vehicles. |
| FR18 | Authorized administrative/support users shall be able to search and inspect trips and their associated operational information. |

## 1.5 Data Requirements

- **Core transactional data:** passengers, drivers, vehicles, driver–vehicle authorisations, trips (participants, status, locations, timestamps, prices), payments and ratings. Referential integrity must always hold.
- **Operational data:** driver locations and availability, trip lifecycle events and notifications. It is produced at a much higher rate and its structure can vary.
- **Identifiers:** every business entity has a stable surrogate key that does not change with name, e-mail or licence plate. Both DBMSs use these keys to refer to the same entity.

## 1.6 Typical Operations and Workload

| Operation | Type | Frequency | Criticality |
|---|---|---:|---|
| Authenticate user | Read | High | High |
| Retrieve passenger profile | Read | Medium | Medium |
| Retrieve driver profile | Read | Medium | Medium |
| Update driver availability | Write | High | High |
| Update driver location | Write | Very High | High |
| Find available drivers | Read | Very High | High |
| Create trip request | Write | High | Critical |
| Assign driver to trip | Read/Write | High | Critical |
| Update trip status | Write | High | Critical |
| Retrieve active trip | Read | Very High | Critical |
| Complete trip | Transaction | High | Critical |
| Register payment | Transaction | Medium/High | Critical |
| Retrieve trip history | Read | Medium | Medium |
| Create rating | Write | Medium | Low/Medium |
| Generate notification | Write | High | Medium |
| Retrieve notifications | Read | High | Medium |
| Store trip event | Write | Very High | Medium |
| Administrative reporting | Read/Aggregation | Low | Low/Medium |

Two load profiles exist. Transactional operations are less frequent but need strong guarantees: creating, assigning, completing and paying a trip change the business state. Operational writes (locations, events, notifications) are far more frequent but each one has less value. Demand is not constant: at rush hours or special events, trip requests, location updates and driver searches grow at the same time. The Iteration 1 report described this load only in relative terms; Appendix B.2 now quantifies it.

# 2. Selection of Database Technologies

## 2.1 PostgreSQL (relational)

PostgreSQL stores the authoritative business state: passengers, drivers, vehicles, trips, payments and ratings. The reasons are:

- the core data is strongly related (a trip links a passenger, a driver, a vehicle, a payment and ratings), and keys, foreign keys, `UNIQUE` and `CHECK` constraints keep these relations valid;
- several operations must be atomic. The typical case is two drivers accepting the same request ("Trip #451") at the same moment: only one may win. Completing a trip and recording the payment must also succeed or fail together;
- history and reporting queries need joins, filters and aggregations;
- it offers partial indexes, rich procedural logic (triggers, functions) and mature tooling (`pg_dump`, WAL archiving);
- part of the team already knew it, which reduces risk.

## 2.2 MongoDB (non-relational)

MongoDB stores selected operational data: driver locations, trip events and notifications. The reasons are:

- this data is written very often and does not need joins;
- event types carry different metadata, which suits a flexible document model;
- MongoDB has native geospatial indexes (`2dsphere`) for the "nearest available driver" search;
- separating this write-heavy workload protects the transactional database.

MongoDB **complements** PostgreSQL: it never stores the authoritative version of a business entity.

## 2.3 Data Ownership and Polyglot Persistence

Every kind of data has one official source. PostgreSQL is authoritative for passengers, drivers, vehicles, trips, payments and ratings. MongoDB documents may contain their identifiers (`driver_id`, `trip_id`) but must not copy mutable business data.

| Information | DBMS | Main reason |
|---------------------------------------------|--------------|-------------------------------------------------------------|
| Passengers, drivers, vehicles, driver–vehicle | PostgreSQL | Structured data, integrity and relationships |
| Trips, payments | PostgreSQL | Transactional consistency |
| Ratings | PostgreSQL | Must belong to a completed trip |
| Driver locations | MongoDB | Frequent updates, geospatial queries |
| Trip events | MongoDB | Event-oriented, heterogeneous documents |
| Notifications | MongoDB | Flexible, high-volume, independent of the core |

## 2.4 Alternatives Considered

| Alternative | Assessment | Decision |
|--------|--------------------------------------------------------|--------------------------------------------------------|
| MySQL | Mature relational DBMS, technically able to meet the requirements | Not chosen: PostgreSQL fits the model and the team has more experience with it |
| Redis | Very fast in-memory key-value store with expiration; good for sessions, caches or live availability | Not a main store in this phase; may be added if tests show a need |
| Neo4j | Suited to relationship traversal, e.g. road networks or routing | Not needed: routing is out of scope and the core relations fit the relational model |

# 3. Database Models Specification

## 3.1 PostgreSQL Relational Model

![PostgreSQL relational model (Iteration 1)](../iteration1/diagrams/relational-model.png)

Seven entities: `passenger`, `driver`, `vehicle`, `driver_vehicle` (time-bounded authorisation of a driver to use a vehicle), `trip`, `payment` (at most one per trip) and `rating` (passenger→driver and driver→passenger, only for completed trips). A passenger and a driver have many trips; a trip has one passenger, at most one driver and vehicle, at most one payment and up to two ratings. The constraints specified in Iteration 1 (unique e-mail and plate, valid scores, positive amounts, coherent timestamps) were all implemented (Section 8.2).

## 3.2 MongoDB Document Model

![MongoDB document model (Iteration 1)](../iteration1/diagrams/mongodb-model.png)

Three collections:

- `driver_locations`: `driver_id`, GeoJSON `location` (Point), `availability` (`AVAILABLE`, `BUSY`, `OFFLINE`), `timestamp`;
- `trip_events`: `trip_id`, `event_type`, `timestamp`, optional `location` and a free `metadata` object, so new event types need no schema change;
- `notifications`: recipient (`recipient_type` + `recipient_id`), type, message, optional `related_trip_id`, `status`, `created_at` and optional `read_at`.

Example of a location document:

```json
{ "driver_id": 82,
  "location": { "type": "Point", "coordinates": [-8.629105, 41.157944] },
  "availability": "AVAILABLE",
  "timestamp": "2026-10-01T18:32:10Z" }
```

References to PostgreSQL are logical, not foreign keys. Their validity is the responsibility of the application and of the validation script (Section 8.4).

# 4. Deployment and Architecture Analysis (Summary)

Iteration 1 proposed a multi-tier architecture: client applications talk only to a Django backend, which is the only component connected to PostgreSQL and MongoDB. Two deployments were distinguished:

- a **prototype** for development and validation: Docker Compose on a local machine, one container per DBMS, private Docker network;
- a **target** production deployment on **Microsoft Azure**: Django on Azure Container Apps (several stateless instances behind a load balancer), Azure Database for PostgreSQL with a primary and a standby, a managed MongoDB-compatible service with replication, Azure Monitor for observability, and no public database access.

The cloud was chosen because the load of a ride-hailing platform varies strongly over the day and between days, and because managed services provide replication, backups and monitoring with less operational effort. On-premises was considered suitable only when full hardware control, data locality or existing infrastructure are decisive.

Iteration 1 also required: stateless application instances, no single PostgreSQL server holding the business state, a MongoDB replica set, HTTPS between clients and the application, database access only from the application and administrators, least privilege, no secrets in Git and encrypted database connections.

**Revision after feedback.** The feedback asked for a clearer diagram and a comparison supported by costs and metrics. **Appendix B.1 and B.4 replace this section as the reference**: three new diagrams (target, on-premises equivalent, prototype as implemented) and a comparison of both options for the same availability target and load, with cost estimates. The implemented environment is described in Section 7.1.

# 5. Backup Policy Specification (Summary)

The policy treats the two DBMSs differently, according to the criticality of their data. PostgreSQL holds the business state and has the highest recovery priority. In MongoDB, trip events matter more than location observations, which are replaced every few seconds.

## 5.1 Schedule and Retention

| Database | Mechanism | Frequency | Retention | Purpose |
|---------------|----------------------------|--------------------|-------------------------|--------------------------------|
| PostgreSQL | Logical `pg_dump` | Daily | 7 days | Short-term recovery |
| PostgreSQL | Logical/base backup | Weekly | 4 weeks | Medium-term recovery |
| PostgreSQL | Backup | Monthly | 6 months | Historical recovery |
| PostgreSQL | WAL archive | Continuous (target) | According to PITR window | Point-in-time recovery |
| MongoDB | `mongodump` / snapshot | Daily | 7 days | Short-term recovery |
| MongoDB | Snapshot/backup | Weekly | 4 weeks | Medium-term recovery |
| MongoDB | Snapshot/backup | Monthly | 6 months | Historical recovery |

Exact time for backup execution must try to stay away from high activity periods within the database if possible.

It is very important to keep track of the results of backups. The successful execution of the scheduled backup cannot be based on only starting the process; its result must also be verified.

## 5.2 Recovery Objectives and Principles

| Database | Target RPO | Target RTO |
|---|---:|---:|
| PostgreSQL | 15 minutes | 1 hour |
| MongoDB | 1 hour | 2 hours |

- Prototype: logical backups (`pg_dump -Fc`, `mongodump`). Target: base backups with continuous WAL archiving and point-in-time recovery for PostgreSQL, and snapshots or continuous backup for MongoDB.
- Replication is **not** a backup: a wrong `DELETE` is replicated too.
- Backups are stored apart from the database volumes, with restricted access, encryption where possible and protection against deletion. No credentials in scripts; no backup files in Git.
- Full platform recovery restores and validates PostgreSQL first, then MongoDB, then the cross-database references.
- A backup is only valid if restoring it has been tested.

The implementation and its measured results are in Section 12.

# 6. Scalability and Elasticity Plan (Summary)

Iteration 1 identified two different growth profiles. PostgreSQL receives fewer but critical writes and grows with users and trips. MongoDB receives most writes and grows fastest, mainly in `driver_locations`. The plan was incremental: optimise queries and indexes, scale vertically, add replicas for suitable reads, then partition (`trip`) or shard (`driver_locations`, `trip_events`) only when measurements justify it. The Django tier scales horizontally; database tiers scale more conservatively because they hold state.

## 6.1 Trade-offs Identified in Iteration 1

| Strategy | Advantages | Trade-offs |
|--------------------|---------------------------------------------|-------------------------------------------------------|
| Query/index optimization | Can improve performance without additional infrastructure | Requires workload analysis; excessive indexes increase write/storage cost |
| Vertical DB scaling | Simple architecture; no data distribution | Finite capacity; larger instances may cost more |
| PostgreSQL read replicas | Reduces selected read load on primary; improves redundancy | Replication lag; additional infrastructure; not appropriate for all consistency-sensitive reads |
| PostgreSQL partitioning | Improves manageability of large tables; may benefit suitable queries | More complex schema/maintenance; benefit depends on workload |
| MongoDB replica set | Availability and redundancy | Replicates rather than divides dataset; does not by itself solve storage/write scaling |
| MongoDB sharding | Horizontal storage and workload distribution | Greater operational complexity; shard-key choice is critical |
| Django horizontal scaling | Application capacity can follow demand | More DB connections and infrastructure coordination |
| Cloud elasticity | Resources can be adjusted to workload | Cost can vary; requires monitoring and scaling policies |

**Revision after feedback.** The feedback asked for a concrete link between load, growth and scaling, with thresholds and limitations. **Appendix B.2, B.3 and B.5 replace this plan as the reference**: three quantified load scenarios, growth estimates from measured record sizes, and a table of metrics, thresholds, actions and limitations per component.

# 7. Iteration 2 — Implemented Solution Overview

<div class="keybox"><div class="keytitle">At a glance</div><ul><li>Local prototype: PostgreSQL 17 + MongoDB 8.0 in Docker Compose; Python scripts play the role of the application.</li><li>PostgreSQL is authoritative for business data; MongoDB holds operational data and refers to PostgreSQL keys.</li><li>Implemented and tested: models, seeding, operations, indexing, security, auditing, backup/restore and a recovery drill.</li><li>Proposed only: cloud deployment, HA, replication, sharding, TLS and point-in-time recovery.</li></ul></div>

Sections 1–6 describe the solution proposed in Iteration 1. This section summarises what was actually built in Iteration 2, how it differs from the proposal and why. Sections 8–13 give the details and the evidence.

## 7.1 Implemented Environment and Differences from the Proposed Architecture

The prototype runs locally with Docker Compose. As allowed by the project requirements, no complete application or graphical interface was built: Python scripts act as the application client for seeding, representative operations, tests, backups and the recovery drill.

| Component | Proposed in Iteration 1 (Section 4) | Implemented in Iteration 2 | Justification |
|--------|------------------------------|-------------------------------------------|--------------------------------------|
| Application layer | Django backend (REST API), several instances behind a load balancer, deployed on Azure Container Apps | No Django application. Python scripts (psycopg 3, PyMongo) connect to both DBMSs with the application account `tvde_app` and the other database accounts | The requirements accept scripts as the means of demonstrating database operations. Django remains the target application layer; its role is played by the scripts that use the application account (Section 10.2) |
| Relational DBMS | Azure Database for PostgreSQL, primary and replica(s) | PostgreSQL 17.12, single instance, container `tvde_postgres`, database `tvde` | Local, reproducible environment; replication and high availability are optional in Iteration 2 |
| Non-relational DBMS | Azure Cosmos DB for MongoDB, replica set, sharding considered | MongoDB 8.0 Community Edition, standalone, WiredTiger, container `tvde_mongodb`, database `tvde_operations` | Same reasons. Consequences of the standalone Community deployment: no multi-document transactions across the seeding batches (Section 8.5), no native auditing (Section 11.2), no oplog-based backup (Section 12.7) |
| Deployment | Cloud (Microsoft Azure) | Windows 11 laptop, Docker Desktop with WSL 2, named volumes `postgres_data` and `mongo_data` (hardware in Section 9.1.1) | The cloud deployment remains the justified target (Section 4); the requirements allow local or container deployment |
| Network exposure | Private network, no public database access, TLS required | Ports published only on `127.0.0.1`; Docker bridge network; no TLS | Section 10.6 and 10.6 |
| Backup | Logical dumps, WAL archiving and PITR for PostgreSQL; snapshots or continuous backup for MongoDB; separate encrypted storage | `pg_dump --format=custom` and `mongodump --archive --gzip`, restored and validated in separate databases; files kept on the host disk | Section 12.1 |
| Logging and monitoring | Azure Monitor and Application Insights | Native server logs (Docker `json-file` driver with rotation), PostgreSQL audit trigger, MongoDB profiler and instrumented audit collection | Section 11 |
| Scalability | Vertical scaling, read replicas, partitioning, sharding (plan) | Not implemented (optional in Iteration 2). Section 9 provides the measured baseline: index effects, write overhead, storage cost and server settings | The revised plan in Appendix B (load scenarios, growth estimates and thresholds) replaces Section 6 as the design reference |

**Versions.** The Compose file uses the image tags `postgres:17` and `mongo:8.0`, which are not pinned to a patch version. The stored evidence was generated with PostgreSQL 17.12 and MongoDB 8.0.38 (Sections 8 and 9) and MongoDB 8.0.40 (Section 10).

## 7.2 Data and Operations per DBMS and Cross-Database Identification

| DBMS | Data | Main operations |
|---------------|--------------------------------------------|-------------------------------------------------------------|
| PostgreSQL (`tvde`) | `passenger`, `driver`, `vehicle`, `driver_vehicle`, `trip`, `payment`, `rating`; audit table `audit_records` | Trip creation, atomic driver assignment (`assign_trip()`), status changes, trip completion with payment registration, trip history, revenue and rating reports |
| MongoDB (`tvde_operations`) | `driver_locations`, `trip_events`, `notifications`; audit collection `audit_records` | Driver location updates, search for available drivers nearby, last known location, trip event timelines, notification inbox, operational analytics |

PostgreSQL is the authoritative source for passengers, drivers, vehicles, trips, payments and ratings, as decided in Section 2.3.

**Identification of related data.** MongoDB documents refer to PostgreSQL rows through their `BIGINT` primary keys: `driver_locations.driver_id`, `trip_events.trip_id`, `notifications.recipient_type` with `recipient_id`, and the optional `notifications.related_trip_id` (Section 8.4).

**Duplicated data.** No mutable business entity is stored in both DBMSs. The only derived data are the timestamps of `trip_events`, which are generated from the lifecycle timestamps of the corresponding PostgreSQL trip. PostgreSQL remains authoritative for these values. Their consistency is checked by `scripts/validate_data.py` (event type and timestamp checks, Section 8.6).

**Consistency mechanisms and limitations.** References are created from existing PostgreSQL keys, verified afterwards by `validate_data.py`, and preserved in backups by the backup and restore order (Section 12.3). No distributed transactions are used, so a failure between the two DBMSs can leave PostgreSQL committed and MongoDB incomplete (Section 8.8).

## 7.3 Changes from Iteration 1

| Area | Iteration 1 proposal | Iteration 2 implementation | Justification | Details |
|------------|------------------------|------------------------------------------|--------------------------------------|----|
| Application layer | Django backend | Python scripts; Django not implemented | A complete application is not required; the scripts exercise the same database operations | 7.1 |
| Enforcement of business rules | Application logic, reinforced by the database "whenever appropriate" | CHECK constraints, six trigger functions and the conditional-update function `assign_trip()` in PostgreSQL | Rules such as "rating only for completed trips" and valid status transitions cannot be expressed with row-level CHECK constraints alone | 8.2.1 |
| Trip cancellation | Allowed "from an eligible state" (not defined) | Allowed from `REQUESTED`, `DRIVER_ASSIGNED` and `DRIVER_ARRIVING`; `COMPLETED` and `CANCELLED` are terminal; no direct reassignment | Simple rule that can be enforced by a trigger | 8.2.1 |
| Notifications | "Potentially" in MongoDB (Section 2.2) | Implemented as a MongoDB collection with JSON Schema and expression-based validation | Flexible, high-volume operational data, independent of the transactional core | 8.3 |
| MongoDB validation | Required fields | `validationLevel: "strict"`, `validationAction: "error"`, geographic bounds and read/creation timestamp coherence; `event_type` is not enumerated | Keeps the event model extensible; event semantics are checked by `validate_data.py` | 8.3.1 |
| Indexing | Planned for Iteration 2 | 5 PostgreSQL indexes (2 partial) and 4 MongoDB indexes (including a compound `2dsphere` index) | Chosen from measured query plans | 9.3 |
| Database accounts | Least privilege, separate administrative and application accounts | Accounts `tvde_admin`, `tvde_app`, `tvde_support`, `tvde_backup`; NOLOGIN owner `tvde_owner`; replacement `pg_hba.conf` | Dedicated backup account and owner role were added; the image's local `trust` rules were found during implementation | 10.3, 10.10 |
| Audit storage | Not part of the data model | `audit_records` table (trigger on `payment`) and `audit_records` collection (instrumented client) | Required audit trail; MongoDB Community has no native auditing | 11 |
| MongoDB backup format | `mongodump --out` (folder) | `mongodump --archive --gzip` (single file) | One file is easier to copy, hash and restore under another database name | 12.1 |
| Backup order across DBMSs | Restore PostgreSQL before MongoDB | Backup MongoDB first, then PostgreSQL; restore PostgreSQL first, then MongoDB | Every identifier in the MongoDB backup exists in the later PostgreSQL backup | 12.3 |
| Backup retention | Daily, weekly and monthly copies | `prune --keep 7` (seven most recent backups); no scheduler | Simplified prototype; weekly and monthly copies remain proposed | 12.2 |
| Synthetic data distribution | — | Active-trip proportion reduced from 6% to 3% in the `minimum` profile | Number of active trips limited by the available driver–vehicle pairs | 8.5.2 |

## 7.4 Proposed vs Implemented and Tested Features

| Feature | Status | Evidence |
|---------------------------------------------------------|---------------------------------------------------|-------------|
| Relational model with keys, constraints and triggers | Implemented and tested (18/18 tests) | 8.2, 8.6.1 |
| Document model with validators | Implemented and tested (19/19 tests) | 8.3, 8.6.2 |
| Cross-database reference validation | Implemented and tested at application level (24/24 and 27/27 checks) | 8.6 |
| Atomic trip assignment (`assign_trip()`) | Implemented and tested in a single session; concurrent sessions not tested | 8.2.5, 8.9.1 |
| Representative operations, indexing and server settings | Implemented and measured | 9 |
| Least-privilege accounts and permissions matrix | Implemented and tested (46/46 tests) | 10 |
| Encrypted database connections (TLS) | Proposed only | 10.6 |
| Diagnostic logging and audit trail | Implemented; MongoDB audit limited to instrumented paths | 11 |
| Logical backup, isolated restore and validation | Implemented and tested (30/30 checks) | 12 |
| WAL archiving and PITR (PostgreSQL); continuous backup (MongoDB) | Proposed only | 5.3.2, 5.4.2, 12.8 |
| Encrypted, separate backup storage | Proposed only | 5.5, 12.10 |
| Daily/weekly/monthly retention | Partly implemented (daily retention by count) | 12.2 |
| Incident response plan (4 scenarios) and controlled data-loss drill | Implemented; drill passed (5/5 checks) | 13 |
| Replication, high availability, partitioning, sharding, autoscaling | Proposed only (optional in Iteration 2) | 4.6, 6 |
| Cloud deployment on Microsoft Azure | Proposed only | 4 |
| Django application | Proposed only | 2.2.3, 4 |

# 8. Schema Implementation and Data Seeding

<div class="keybox"><div class="keytitle">Key results</div><ul><li>7 tables, 6 trigger functions and <code>assign_trip()</code> in PostgreSQL; 3 validated collections in MongoDB.</li><li>Datasets: 10,000 trips (<code>minimum</code>) and 50,000 trips / 560,167 documents (<code>recommended</code>), fixed seeds.</li><li>Tests: PostgreSQL 18/18, MongoDB 19/19, cross-database 24/24 and 27/27 — all passed.</li></ul></div>

Detailed documentation: `docs/iteration2/01_schema_and_seeding.md`. Execution: `instructions.md`.

## 8.1 Implementation Environment

Both DBMSs run in Docker Compose (`tvde_postgres`, `tvde_mongodb`) with named volumes. Configuration comes from `.env` (template `.env.example`). Python dependencies are pinned in `requirements.txt`. Versions and hardware are in Section 9.1.1.

## 8.2 PostgreSQL Schema

`01_schema.sql` creates the seven tables with surrogate `BIGINT` identity keys, foreign keys, `UNIQUE` constraints (passenger and driver e-mail, licence plate, licence number, one payment per trip, one rating per direction and trip) and `CHECK` constraints (rating score 1–5, positive prices and capacities, valid enumerations, coherent timestamps). Times use `TIMESTAMPTZ` and money uses `NUMERIC`.

### 8.2.1 Triggers and Business Rules

The business rules that cannot be fully enforced using row-level CHECK constraints and foreign key constraints are enforced using [02_constraints.sql](../../database/postgresql/02_constraints.sql), which defines six functions, six triggers and two more CHECK constraints.

| Function | Mechanism and responsibility |
|--------------------------------|----------------------------------------------------------------------------------------|
| `update_timestamp()` | Updates `updated_at` on passenger and driver modifications (two triggers). |
| `validate_rating_trip()` | Rejects ratings for trips that are not completed. |
| `validate_driver_vehicle()` | Checks whether the driver is authorized to use the vehicle at the assignment timestamp. |
| `validate_trip_status()` | Rejects non-permitted trip status transitions during updates. |
| `protect_trip_participants()` | Prevents reassignment of an assigned trip, changes to completed trip participants and changes that would invalidate ratings. |
| `assign_trip()` | Performs an atomic conditional assignment of a requested and unassigned trip. |

The extra check conditions `chk_trip_status_timestamps` and `chk_trip_assignment_timestamp` help maintain consistency among trip status, assignments and timestamp information.

The conditional UPDATE statement in `assign_trip()` assigns a driver and vehicle to the trip only if the selected trip is currently requested and unassigned. It returns a Boolean value, which indicates success or failure in assigning the trip. In other words, it makes sure that the same trip is not assigned through this function more than once.

```mermaid
flowchart TD
    R["REQUESTED"] --> A["DRIVER_ASSIGNED"]
    A --> D["DRIVER_ARRIVING"]
    D --> I["IN_PROGRESS"]
    I --> C["COMPLETED"]
    R -.-> X["CANCELLED"]
    A -.-> X
    D -.-> X
```

*Figure — Implemented trip lifecycle and permitted cancellation transitions.*

The current version allows cancelation before a trip begins, prevents direct reassignment of an assigned trip, and considers the completed and canceled states as terminal for status transitions. Past history records may be entered during seeding process as long as they meet the required insertion constraints; the status transition trigger is applied for future updates.

**Evidence:** [installed tables](../../evidence/schema_and_seeding/07_postgresql_tables.txt), [functions](../../evidence/schema_and_seeding/09_postgresql_functions.txt), [triggers](../../evidence/schema_and_seeding/10_postgresql_triggers.txt), [trip constraints](../../evidence/schema_and_seeding/11_trip_constraints.txt), [rating constraints](../../evidence/schema_and_seeding/12_rating_constraints.txt).

## 8.3 MongoDB Schema

`01_collections.js` creates the three collections and `02_validation.js` installs the validators. Notifications are generated only for trip participants.

### 8.3.1 Document Validation

MongoDB uses JSON Schema validation for document structure and BSON data types, combined with expression-based validation for additional geographic and temporal rules.

| Collection | Structural validation | Additional expression-based rules |
|-------------|-------------------------------------------------------------|----------------------------------------------|
| `driver_locations` | Mandatory attributes, numeric identifier, GeoJSON Point, enumerated availability and BSON date. | Valid longitude and latitude limits. |
| `trip_events` | Mandatory trip identifier, string event type and timestamp; optional location and metadata. | A supplied non-null location must be a valid geographic Point. |
| `notifications` | Mandatory recipient, message, type, status and creation timestamp; enumerated recipient and status values. | Coherence between status, creation timestamp and read timestamp. |

The collections use `validationLevel: "strict"` and `validationAction: "error"`. Invalid ordinary inserts and updates are rejected. Local validators cannot establish references to entities in PostgreSQL.

**Evidence:** [created collections](../../evidence/schema_and_seeding/14_mongodb_collections.txt), [driver location validator](../../evidence/schema_and_seeding/15_mongodb_driver_locations_validator.txt), [trip event validator](../../evidence/schema_and_seeding/16_mongodb_trip_events_validator.txt), [notification validator](../../evidence/schema_and_seeding/17_mongodb_notifications_validator.txt).

## 8.4 Cross-Database Data Integrity

PostgreSQL and MongoDB have different data ownership concerns. The documents in MongoDB refer to relational data using PostgreSQL IDs rather than replicating the transactional data.

| MongoDB reference | PostgreSQL target |
|-----------------------------------------------|-------------------------------------------------------------------------|
| `driver_locations.driver_id` | `driver.driver_id` |
| `trip_events.trip_id` | `trip.trip_id` |
| `notifications.recipient_id` | `passenger.passenger_id` or `driver.driver_id`, depending on recipient type |
| `notifications.related_trip_id` | `trip.trip_id`, when supplied |

Native foreign keys cannot be set up among these separate databases. Cross-database integrity is hence achieved during creation through checking existing relational keys and later validating through [validate_data.py](../../scripts/validate_data.py). This script further checks whether the notification recipients belong to the respective trip participants.

A representative example (trip 433: payment of EUR 44.10 in PostgreSQL and six lifecycle events in MongoDB with matching timestamps) is in `evidence/schema_and_seeding/27_cross_database_trip_example.txt`.

## 8.5 Synthetic Data Generation

Scripts: `seed_config.py` (settings, seeds, profiles), `seed_postgresql.py` (relational data in dependency order), `seed_mongodb.py` (documents built from existing PostgreSQL trips), `seed_all.py`. Libraries: Faker (`pt_PT`), psycopg, PyMongo, python-dotenv. Seeds are fixed (42 for PostgreSQL, 43 for MongoDB), the reference date is 2026-11-01T00:00 UTC and batches have 1,000 records. Payments, ratings, events and notifications are derived from the generated trips, so the relations are valid by construction.

Run: `python scripts/seed_all.py --profile minimum` (or `recommended`, `extended`).

### 8.5.1 Dataset Volume

Three dataset profiles support different testing requirements.

| Profile | Passengers | Drivers | Vehicles | PostgreSQL trips | MongoDB driver locations |
|-------------------|----------------:|-----------:|------------:|-----------------------:|---------------------------------:|
| Minimum | 2,000 | 300 | 300 | 10,000 | 40,000 |
| Recommended | 10,000 | 1,000 | 1,000 | 50,000 | 200,000 |
| Extended | 50,000 | 5,000 | 5,000 | 250,000 | 1,000,000 |

The `minimum` profile was used for the integrity evidence and the `recommended` profile for all measurements (Sections 9–13). Profile Minimum has been chosen for the deployment and validation of the system’s integrity. This statement is supported by the number of entities created, such as 10,000 trips and 40,000 driver location objects, which meet the minimum number of entities needed.

Overall, the created data set contains **33,575 PostgreSQL records and 111,650 MongoDB documents**. The numbers of payments, ratings, events, and notifications have been calculated based on the created trips and not predefined.

### 8.5.2 Distributions

For the first design of the generation process, 80% were for completed trips, 12% for cancelled trips, 2% for requested trips, and 6% for active trips (assigned or on the way). However, with just 300 driver-car matches for the minimal profile, it is not possible to generate 600 active trips due to the chosen generation approach.

Due to the limitation imposed by the seeding script of the number of active trips based on the driver-car matches, the number of completed trips will be 83%, while that of active trips will be 3%.

| Trip status | Proposed percentage | Actual records | Actual percentage |
|---|---:|---:|---:|
| COMPLETED | 80% | 8,300 | 83.0% |
| CANCELLED | 12% | 1,200 | 12.0% |
| IN_PROGRESS | 3% | 150 | 1.5% |
| DRIVER_ASSIGNED | 2% | 100 | 1.0% |
| REQUESTED | 2% | 200 | 2.0% |
| DRIVER_ARRIVING | 1% | 50 | 0.5% |
| **Total** | **100%** | **10,000** | **100.0%** |

Historical trips for the same driver are created on different dates. The active trips are created around the fixed reference date through different pairs of drivers and vehicles. Overlapping trips and multiple active assignments were examined in the created data set.


Payments use four methods (CARD, CASH, MBWAY, PAYPAL) and four states. Ratings lean towards 4 and 5 (6,872 fives and 228 ones in the `minimum` profile). Coordinates are generated around six Portuguese cities (Porto, Lisbon, Braga, Aveiro, Coimbra, Faro), with morning and evening peaks. They are synthetic and do not follow real roads.

## 8.6 Data Validation

| Suite | Examples | Executed | Passed |
|--------------------------------------|-------------------------------------------------------------------------|----:|---:|
| PostgreSQL integrity tests | Rating of a non-completed trip, invalid transition, unauthorised vehicle, repeated assignment, duplicates, rollback | 10 | 10 |
| PostgreSQL negative tests (`04_negative_tests.sql`) | Duplicate e-mail → `23505`; unknown passenger → `23503`; score above 5 → `23514`; duplicate payment → `23505`; rating a non-completed trip → `P0001` | 8 | 8 |
| MongoDB validation tests | Required fields, BSON types, enumerations, coordinates, notification status coherence | 15 | 15 |
| MongoDB negative tests (`03_negative_tests.js`) | Missing `driver_id`, invalid availability, missing `trip_id`, missing recipient → error 121 | 4 | 4 |
| Cross-database (`validate_data.py`) | References, event types and timestamps, notification recipients | 24 | 24 |
| Cross-database with injected orphan T13 | A location with a non-existent `driver_id` (302) is accepted by MongoDB and detected by the validator | 27 | 27 |

All test changes were rolled back or removed. After seeding, no invalid ratings, inconsistent payments, unauthorised assignments, overlapping trips or documents violating the validators were found. Evidence: `evidence/schema_and_seeding/13, 18, 28–33`.

## 8.7 Database Statistics

| DBMS | Table / collection | `minimum` | `recommended` |
|---|---|---:|---:|
| PostgreSQL | passenger | 2,000 | 10,000 |
| PostgreSQL | driver / vehicle / driver_vehicle | 300 each | 1,000 each |
| PostgreSQL | trip | 10,000 | 50,000 |
| PostgreSQL | payment | 8,300 | 42,000 |
| PostgreSQL | rating | 12,375 | 63,123 |
| MongoDB | driver_locations | 40,000 | 200,000 |
| MongoDB | trip_events | 53,350 | 268,167 |
| MongoDB | notifications | 18,300 | 92,000 |

| Size | `minimum` | `recommended` |
|---|---:|---:|
| PostgreSQL database (with indexes) | 13.5 MiB | 40.3 MiB |
| MongoDB logical data | 19.3 MiB | 96.8 MiB |
| MongoDB allocated storage (compressed) + indexes | 4.7 + 1.5 MiB | 22.1 MiB + indexes |

Sizes come from `pg_database_size`, `pg_total_relation_size` and MongoDB `collStats`/`dbStats` (`scripts/database_stats.py`). WiredTiger compression explains why MongoDB storage is about four times smaller than its logical size.

## 8.8 Limitations

- **No cross-database atomicity.** A failure between the two writes can leave PostgreSQL committed and MongoDB incomplete; it is detected, not prevented.
- **Concurrency not tested.** `assign_trip()` prevents a second assignment of the same trip, but concurrent sessions were not tested, and nothing stops one driver from being assigned to two active trips at the same time.
- **Payment rule.** No trigger checks that a payment belongs to a completed trip; this is guaranteed by the generator and the application.
- **Synthetic data.** Positions do not follow real roads; sizes and identifiers can differ between installations.

# 9. Query Testing and Server Tuning

<div class="keybox"><div class="keytitle">Key results</div><ul><li>7 PostgreSQL and 8 MongoDB operations, all verified (7/7 and 8/8 PASS).</li><li>Indexes: MongoDB lookups 20–55× faster; PostgreSQL server time 13–83× lower on P1 and P3.</li><li>Cost: +19% (PostgreSQL) and +47–76% (MongoDB) on bulk inserts; 3.9 MiB and 12.3 MiB of index storage.</li><li>Best setting change: <code>random_page_cost = 1.1</code> on SSD (−18%).</li></ul></div>

Detailed documentation and full results: `docs/iteration2/02_query_testing_and_tuning.md`, `evidence/query_tuning/comparison.md`. Script: `scripts/benchmark.py`.

## 9.1 Test Environment and Measurement Procedure

### 9.1.1 Environment

| Component | Value |
|-----------------------|-------------------------------------------------------------------------------------------------|
| Host CPU | AMD Ryzen 7 5700U (8 cores / 16 threads, laptop, variable boost clock) |
| Host memory | 15.3 GiB |
| Storage | SK hynix BC711 512 GB NVMe SSD |
| Host OS | Windows 11 (10.0.26200) |
| Container runtime | Docker Desktop 29.10.1, WSL 2 kernel 6.6.87.2; 16 vCPUs and 7.4 GiB available to containers |
| PostgreSQL | 17.12 (`postgres:17` image), default configuration |
| MongoDB | 8.0.38 (`mongo:8.0` image), standalone, WiredTiger |
| Client | Python 3.14.3, psycopg 3.3.9, PyMongo 4.20.2, on the host, connecting to `127.0.0.1` |

### 9.1.2 Dataset

The `recommended` seeding profile was used (seed 42).

| PostgreSQL table | Rows | | MongoDB collection | Documents |
|---|---:|---|---|---:|
| passenger | 10,000 | | driver_locations | 200,000 |
| driver | 1,000 | | trip_events | 268,167 |
| vehicle | 1,000 | | notifications | 92,000 |
| driver_vehicle | 1,000 | | | |
| trip | 50,000 | | | |
| payment | 42,000 | | | |
| rating | 63,123 | | | |

PostgreSQL database size: 40.3 MiB with all indexes (trip table 7.7 MiB). MongoDB: 96.8 MiB logical data, 22.1 MiB compressed storage.

The whole dataset fits in memory in both DBMSs (PostgreSQL `shared_buffers` = 128 MB, MongoDB WiredTiger cache = 3,287 MiB). This shapes several results in Section 9.5.

### 9.1.3 Procedure

- **Workload.** Each query is executed with a fixed list of 10 parameter sets, drawn from the data with seed 42 (`random.Random(42 + salt)`). The same list is used before and after every change, so every comparison runs the same workload.
- **Runs.** 3 warm-up runs, then 10 measured runs of the full parameter list. The reported value is the time per execution. We report the median, interquartile range (IQR), min/max and standard deviation (all in `results.json`).
- **Cache state.** All tests use a **warm cache**, since the warm-up runs load the data into memory. A true cold-cache test is not reliable on Docker Desktop: the operating system cache inside the WSL 2 virtual machine is shared and cannot be flushed per container without privileged access. This is a stated limitation.
- **Client-side time** (Python `time.perf_counter`) includes the network round trip and result transfer. It is the main metric because it is available for both DBMSs.
- **Server-side time (PostgreSQL).** `EXPLAIN (ANALYZE, BUFFERS, SETTINGS)` gives execution and planning time plus buffers accessed. `EXPLAIN ANALYZE` adds timing overhead to every plan node, so for aggregation-heavy plans (P4) it can exceed the client time. psycopg automatic prepared statements were disabled (`prepare_threshold = None`), so each execution is planned with its actual parameters, like `EXPLAIN`.
- **Server-side diagnostics (MongoDB).** `explain("executionStats")` gives the winning plan, keys examined and documents examined. `executionTimeMillis` has whole-millisecond resolution, so it is only used for the slow queries.
- **Writes and repeatability.** Write workloads run inside a transaction that is rolled back (PostgreSQL) or are deleted afterwards (MongoDB). PostgreSQL runs `VACUUM trip` (not timed) after each batch, so every run starts from the same physical state. Record counts were checked to be unchanged after every phase.
- **Logging settings during measurements.** Default logging was in place: PostgreSQL `log_min_duration_statement = -1`, `log_statement = none`, `logging_collector = off`; MongoDB profiler level 0 (`slowms` 100). The auditing and logging configuration of Section 11 was not active.
- **Server settings** were changed one at a time, with indexes present. Changes were made per session (PostgreSQL `SET`) or at runtime (MongoDB `setParameter`), and the original values were restored automatically.

### 9.1.4 Measurement noise

The host is a laptop CPU with dynamic frequency scaling, running inside a virtual machine. The same unchanged query (P4: same plan, no index involved) measured a median of 40.1 ms in the baseline phase, 50.6 ms in the indexed phase and 38.4 ms in the settings phase. **Differences of up to about 25% between separate phases are therefore within environmental noise.** Only larger effects, or effects measured in the same session one after another (the settings experiments), and confirmed by plan or I/O changes, are treated as real.

## 9.2 Representative Operations

All operations are implemented in `05_operations.sql` / `04_operations.js`. Each script prints a `PASS`/`FAIL` line per operation. The last validation run gave **7/7 PASS (PostgreSQL)** and **8/8 PASS (MongoDB)**, with record counts unchanged afterwards.

### 9.2.1 PostgreSQL

| # | Operation | Type | Application purpose | Parameters | Expected result | Correctness check |
|---|---------------|------------------------|------------|---------------|---------------------|-------------------------------|
| P1 | Passenger trip history | Read (range + sort + limit) | "My trips" screen | `passenger_id` | ≤ 20 trips, newest first | Count = min(20, trips of passenger); no newer trip omitted |
| P2 | Weekly driver revenue ranking | **Non-trivial read** (join trip–payment, aggregation, date range) | Operations dashboard | `[week_start, week_end)` | Top 10 drivers by paid revenue | Revenue recomputed per driver with correlated subqueries; no driver outside the top 10 earns more |
| P3 | Pending requests in an area | Read (range + sort) | Dispatcher queue | latitude/longitude box (±0.02°) | ≤ 20 REQUESTED trips, oldest first | All rows match the filter; count = min(20, matches); no older match skipped |
| P4 | Top-rated drivers | **Non-trivial read** (3-table join, GROUP BY, HAVING) | Driver quality report | `min_ratings` (20) | 10 drivers with highest average passenger score | Average and count recomputed independently per driver |
| W1 | Create trip request | Write (INSERT) | Passenger requests a ride | passenger, coordinates, price | New trip in REQUESTED, no driver | Row exists with expected status |
| W2 | Assign driver (`assign_trip()`) | Write (conditional UPDATE) | Driver accepts the request | trip, driver, authorized vehicle | First call TRUE, second call FALSE | Status DRIVER_ASSIGNED; repeated assignment rejected |
| W3 | Complete trip and register payment | Write (UPDATE + INSERT, one transaction) | End of the ride | trip, final price, method | Trip COMPLETED, one PAID payment | Payment amount equals final price; exactly one payment |

W2 and W3 exercise the business rules of `02_constraints.sql`: the driver–vehicle authorization trigger, the status transition trigger (REQUESTED → DRIVER_ASSIGNED → DRIVER_ARRIVING → IN_PROGRESS → COMPLETED), and the timestamp CHECK constraints.

### 9.2.2 MongoDB

| # | Operation | Type | Application purpose | Parameters | Expected result | Correctness check |
|---|--------------|-------------------------|--------------|-------------|---------------------|-------------------------------|
| M1 | Trip event timeline | Read (equality + sort) | Trip detail / support view | `trip_id` | All events, chronological | Count = `countDocuments`; timestamps ascending |
| M2 | Unread notification inbox | Read (equality + sort + limit) | App notification list | `recipient_type`, `recipient_id` | ≤ 20 UNREAD, newest first | Count = min(20, unread); descending order; nothing newer omitted |
| M3 | Available drivers nearby | **Non-trivial read** (geospatial `$geoWithin` + time range) | Driver matching | point, reference time | AVAILABLE positions within 1 km in the last 30 min | Recomputed without the geo operator: time-window query plus distance filter in JavaScript |
| M4 | Average pickup time by hour | **Non-trivial read** (aggregation: `$match`, `$group`, `$arrayToObject`, `$dateDiff`) | Operations analytics | month interval | One row per hour: trips, average minutes | Total trips equals the intersection of `distinct()` trip_ids per event type |
| M5 | Last known driver location | Read (equality + sort + limit 1) | Show assigned driver on map | `driver_id` | Most recent location | Timestamp equals `$max` from an aggregation |
| W1 | Record driver location | Write (insertOne) | Periodic GPS update | location document | Accepted by validator | Document readable by `_id` |
| W2 | Mark inbox as read | Write (updateMany) | User opens notifications | recipient | All UNREAD → READ with `read_at` | No UNREAD left; modified count = previous unread count |
| W3 | Append trip event | Write (insertOne) | Trip state change | event document | Event in the timeline | Timeline count increases by one |

## 9.3 Index Design

### 9.3.1 PostgreSQL (`06_indexes.sql`)

The original schema only had primary keys and UNIQUE constraints. PostgreSQL does not index foreign-key columns automatically.

| Index | Definition | Supports | Justification |
|---------------------|-------------------------------------|------------------|--------------------------------------------|
| `idx_trip_passenger_requested` | `trip (passenger_id, requested_at DESC)` | P1, FK `trip.passenger_id` | Equality + sort column in index order |
| `idx_trip_driver_requested` | `trip (driver_id, requested_at DESC)` | Driver history, FK `trip.driver_id` | Avoids full scans on driver lookups and FK checks |
| `idx_trip_completed_at` | `trip (completed_at) WHERE status = 'COMPLETED'` | P2 | **Partial index**: reporting queries always filter `COMPLETED` |
| `idx_trip_requested_queue` | `trip (requested_at) WHERE status = 'REQUESTED'` | P3 | **Partial index** on the ~2% of trips still waiting (1,000 rows) |
| `idx_driver_vehicle_lookup` | `driver_vehicle (driver_id, vehicle_id, valid_from)` | W2 | Used by trigger `trg_validate_driver_vehicle` on every assignment |

After creation, `ANALYZE` refreshes the planner statistics. In production these indexes would be built with `CREATE INDEX CONCURRENTLY` so that writes are not blocked.

### 9.3.2 MongoDB (`05_indexes.js`)

| Index | Key | Supports | Justification |
|-----------------------|----------------------------------------------|----------------|-----------------------------------|
| `idx_trip_timeline` | `{trip_id: 1, timestamp: 1}` | M1, W3, cross-DB checks | Equality + sort |
| `idx_recipient_inbox` | `{recipient_type: 1, recipient_id: 1, status: 1, created_at: -1}` | M2, W2 | ESR rule: Equality fields, then Sort field |
| `idx_driver_latest` | `{driver_id: 1, timestamp: -1}` | M5, cross-DB checks | Equality + sort + limit 1 |
| `idx_available_time_location` | `{availability: 1, timestamp: 1, location: "2dsphere"}` | M3 | Equality → Range → Geo; also enables `$near` |

The M3 index was chosen after comparing three designs (`evidence/query_tuning/m3_index_design_comparison.txt`): with the geo key first, a query examined 8,864 keys (21.6 ms); with `{availability, timestamp, location}` it examined 7 keys (3.2 ms). A 1 km radius in a city centre contains thousands of old observations, so filtering by availability and time first is far more selective.

## 9.4 Results Before and After Indexing

Full results: `evidence/query_tuning/comparison.md`. Plans: `evidence/query_tuning/baseline/plans/` and `evidence/query_tuning/indexed/plans/`.

### 9.4.1 PostgreSQL

| Query | Baseline ms (IQR) | Indexed ms (IQR) | Speed-up (client) | Server execution ms | Buffers | Plan change |
|--------|-------------:|------------:|---------:|-------------------|----------|----------------------------------------------|
| **P1** | 7.31 (0.64) | 2.51 (0.07) | 2.9× | 6.116 → **0.074** (83×) | 982 → 6 | Seq Scan → Bitmap Index Scan `idx_trip_passenger_requested` |
| **P2** | 16.06 (0.93) | 11.16 (0.46) | 1.4× | 15.34 → 10.29 | 1,496 → 1,698 | Seq Scan on trip → Index Scan `idx_trip_completed_at` |
| **P3** | 15.54 (1.21) | 3.89 (0.09) | 4.0× | 13.13 → **1.03** (13×) | 982 → 633 | Seq Scan → Bitmap Index Scan `idx_trip_requested_queue` |
| P4 (control) | 40.13 (1.75) | 50.62 (2.16) | — | 47.28 → 49.73 | 1,648 → 1,648 | Unchanged (hash joins over full tables) |

**Interpretation.** P1 and P3 now read only the needed pages (982 → 6 buffers for P1); the client gain is smaller than the server gain because about 2.4 ms per call is the Docker port-forwarding round trip, which no index can remove. P2 improves moderately: a week holds about 7% of completed trips, and the nested loop into `payment` still reads about 1,700 pages. P4 reads every rating, so a sequential scan with hash joins is the right plan and indexes cannot help; its 26% difference is between-phase noise with an identical plan.

### 9.4.2 MongoDB

| Query | Baseline ms (IQR) | Indexed ms (IQR) | Speed-up | Docs examined | Keys examined | Plan change |
|-----------|------------------:|----------------:|---------:|-----------------|--------:|-------------------------------------|
| **M1** | 154.92 (12.32) | 2.82 (0.17) | **54.9×** | 268,167 → 6 | 6 | COLLSCAN + SORT → IXSCAN, no sort |
| **M2** | 56.96 (2.28) | 2.81 (0.16) | **20.3×** | 92,000 → 4 | 4 | COLLSCAN + SORT → IXSCAN + LIMIT |
| **M3** | 128.11 (4.03) | 2.95 (0.19) | **43.5×** | 200,000 → 1 | 7 | COLLSCAN → IXSCAN (2dsphere compound) |
| M4 (control) | 291.93 (10.97) | 330.88 (11.25) | — | 268,167 → 268,167 | 0 | Unchanged |
| **M5** | 108.68 (4.22) | 2.65 (0.08) | **41.0×** | 200,000 → 1 | 1 | COLLSCAN + SORT → IXSCAN + LIMIT 1 |

**Interpretation.** Every selective query moved from a full collection scan to examining only the returned documents, and the in-memory `SORT` stage disappeared. Indexed times converge to about 2.7–3 ms, the client round trip. M4 groups about 30,000 events; an extra `{event_type, timestamp}` index would reduce the documents read but not the `$group` cost, and would slow every event insert, so it was not added.

### 9.4.3 Storage Cost

Index sizes were measured right after index creation (`--phase sizes`, `evidence/query_tuning/index_sizes.json`).

| PostgreSQL index | KiB | | MongoDB index | KiB |
|---|---:|---|---|---:|
| idx_trip_passenger_requested | 1,552 | | idx_available_time_location | 4,552 |
| idx_trip_driver_requested | 1,528 | | idx_trip_timeline | 3,708 |
| idx_trip_completed_at (partial) | 848 | | idx_driver_latest | 2,788 |
| idx_trip_requested_queue (partial) | **16** | | idx_recipient_inbox | 1,512 |
| idx_driver_vehicle_lookup | 56 | | | |
| **Total** | **4,000 (3.9 MiB)** | | **Total** | **12,560 (12.3 MiB)** |

- In PostgreSQL the new indexes add about **51% of the size of the `trip` table** (7.7 MiB). The partial queue index is 97 times smaller than a full-table index on the same column, because it only stores pending trips.
- In MongoDB the new indexes (12.3 MiB) add about 56% to the compressed collection data (22.1 MiB for all three collections; `driver_locations` alone is 7.3 MiB of storage). WiredTiger compresses documents heavily, but index keys much less, so the indexes are a large share of the total.
- **Free space after writes.** Rolled-back inserts (PostgreSQL) and deleted documents (MongoDB) leave free space inside index files. `VACUUM` and WiredTiger make it reusable but do not return it to the operating system. During testing, indexes measured after repeated write benchmarks were up to 50% larger (for example 2,312 KiB instead of 1,552 KiB). This is why sizes are measured on freshly built indexes. Operationally, `REINDEX` / `compact` would be needed to reclaim the space.

### 9.4.4 Effect on Write Operations

| Workload | Baseline ms | Indexed ms | Overhead |
|---|---:|---:|---:|
| PostgreSQL: INSERT 5,000 trip requests (rolled back) | 80.9 | 96.5 | **+19%** |
| MongoDB: insert_many 5,000 driver_locations | 89.0 | 156.8 | **+76%** |
| MongoDB: insert_many 5,000 notifications | 76.9 | 112.9 | **+47%** |

The PostgreSQL indexes add about 51% of the `trip` table size; the partial queue index is 97 times smaller than a full index on the same column. The MongoDB indexes add about 56% to the compressed data, because WiredTiger compresses documents much more than index keys. Sizes were measured on freshly built indexes: after repeated write tests, free space inside the indexes made them up to 50% larger (reclaimable with `REINDEX`/`compact`).

## 9.5 Server Configuration Settings

All settings were measured in the same session, one after another, with indexes present (`evidence/query_tuning/settings/`).

### 9.5.1 PostgreSQL

| Setting | Original | Tested | Workload | Median ms (IQR) | Observation |
|-----------------|-------------|-------------|----------|---------------:|--------------------------------------------------|
| `work_mem` | 4MB | 64kB | P4 | 67.10 (2.20) | Hash join split into **32 batches** (spilled to disk): **+75%** |
| | | 4MB | P4 | 38.39 (1.87) | 1 batch, in memory |
| | | 32MB | P4 | 38.28 (10.45) | No change: peak hash memory is 2.2 MB, already below 4MB |
| `random_page_cost` | 4 | 4 | P2, 30-day windows | 12.60 (0.80) | Hash join + Seq Scan on payment |
| | | 1.1 | P2, 30-day windows | 10.39 (1.72) | Planner switches to **nested loop with index scans**: −18% |
| `max_parallel_workers_per_gather` | 2 | 0 / 2 / 4 | P4 | 43.14 / 40.11 / 39.80 | **No parallel plan in any case**: tables are below `min_parallel_table_scan_size` (8MB; trip = 7.7 MiB); differences are noise |
| `jit` | on (`jit_above_cost` 100000) | on (default) | P4 | 38.47 (1.21) | JIT not triggered (plan cost below threshold) |
| | | on, `jit_above_cost` = 0 | P4 | 50.09 (15.48) | JIT compiled 27 functions in **19 ms**: **+30%** |
| | | off | P4 | 40.55 (4.69) | Same as default |


### 9.5.2 MongoDB

| Setting | Original | Tested | Workload | Median ms (IQR) | Observation |
|-----------------------------|--------|------------|--------------------|-------------:|--------------------------------------|
| `internalQueryFrameworkControl` (query engine) | trySbeRestricted | trySbeRestricted | M4 | 315.60 (9.36) | `$group` pushed into the SBE engine |
| | | trySbeEngine | M4 | 272.98 (12.33) | Whole pipeline in SBE: **−14%** |
| | | forceClassicEngine | M4 | 335.51 (8.05) | Classic engine: +6% |
| | | all three | M1 | 2.63 / 3.05 / 2.66 | No relevant difference (index point lookup, round-trip bound) |
| `internalQueryMaxBlockingSortMemoryUsageBytes` | 100 MiB | 100 MiB | blocking sort of 19,817 UNREAD notifications | 186.97 (16.08) | Sort in memory, 0 spills |
| | | 1 MiB | same | 203.97 (12.75) | `usedDisk: true`, **5 spills**: +9% |
| | | 256 KiB | same | 223.61 (10.48) | **27 spills**: +20% |
| Journal durability (`journalCommitInterval` + write concern `j`) | 100 ms, j:false | 100 ms, j:false | 500 × insert_one | 3,163 µs/insert | Acknowledged before the journal flush |
| | | 500 ms, j:false | same | 3,270 µs/insert | No latency change (+3%, noise) |
| | | 100 ms, j:true | same | 5,360 µs/insert | Waits for the journal: **+69%** |
| WiredTiger `cache_size` | 3,287 MiB | 3,287 MiB | M4 / M3 | 298.61 / 2.82 | — |
| | | 256 MiB | M4 / M3 | 330.63 / 3.18 | +11% / +13%, within noise (IQR 15–17 ms on M4); no eviction because the data fits |


**Conclusions.** `random_page_cost = 1.1` is recommended on SSD storage (−18% on P2). The defaults of `work_mem`, `jit`, the parallel settings and the MongoDB sort limit are kept: too-small values cause disk spills, larger values bring nothing at this size, and JIT costs more than it saves. Full SBE helps aggregations (−14%) but is an internal parameter, so it was not applied. `j:false` is justified for replaceable GPS data; `j:true` (+69%) is kept for data that cannot be regenerated. `shared_buffers` and the cache size only matter once the working set exceeds memory, so these tests should be repeated with the `extended` profile.

## 9.6 Summary and Limitations

- Selective lookups benefited the most: **20–55× faster in MongoDB** (from full collection scans to examining only the matching documents) and **13–83× less server execution time for the PostgreSQL lookups P1 and P3**. The weekly revenue report (P2) improved 1.4× on the client side (1.5× in server execution time). Client-side gains are smaller because about 2.5 ms of each call is a fixed round-trip cost.
- Queries that read most of the data (P4, M4) did not improve with indexes. This was expected and confirmed by unchanged plans.
- The cost is **+19% (PostgreSQL) and +47–76% (MongoDB) on bulk inserts**, and 3.9 MiB / 12.3 MiB of extra storage.
- Two configuration changes gave measurable improvements: `random_page_cost = 1.1` (PostgreSQL, −18%) and the SBE engine for aggregations (MongoDB, −14%, internal parameter, not applied). Too-small memory settings were shown to cause disk spills. Parallel query, JIT and the cache size had **no benefit** at this dataset size, for the documented reasons.
- **Limitations:**
  - Measurements use a warm cache on a single laptop running Docker Desktop. CPU frequency scaling causes up to about 25% variation between phases (Section 9.1.4).
  - Server-side MongoDB timings have millisecond resolution.
  - Settings were tested with a single client, so the effects of concurrency (for example `work_mem` multiplied by many connections, or lock contention while building indexes) were not measured.
  - Results should be repeated at the `extended` profile before production sizing.

# 10. Security and Access Management

<div class="keybox"><div class="keytitle">Key results</div><ul><li>Separate administrative, application, support and backup accounts; non-login owner role.</li><li>SCRAM-SHA-256 everywhere; insecure default <code>pg_hba.conf</code> of the image replaced.</li><li>46/46 access tests passed: every permitted operation succeeds and every prohibited one is rejected.</li><li>Main limitation: no TLS in the local prototype.</li></ul></div>

Detailed documentation: `docs/iteration2/03_security_and_access_management.md`.

## 10.1 Authentication

**PostgreSQL 17.** All passwords are stored as SCRAM-SHA-256 verifiers (`password_encryption = scram-sha-256`), and every remote connection must authenticate with SCRAM-SHA-256.

The official `postgres:17` image generates a `pg_hba.conf` that **trusts every connection made inside the container**: the Unix socket and `127.0.0.1` accept any role without a password. Only connections arriving through the Docker network require a password. With the original file, any role could log in through `docker exec` without credentials. The project now mounts its own `config/postgresql/pg_hba.conf` (activated with `-c hba_file=...`). Its rules are:

| Rule | Connection | Accounts | Method |
|-------|---------------------|----------------------|----------------------------------------------------------------------|
| 1 | Unix socket | `tvde_admin` only | `peer`, mapped from the container OS users `root`/`postgres` (`pg_ident.conf`) |
| 2 | Unix socket | all other accounts | `scram-sha-256` |
| 3 | TCP, replication | all | `reject` (replication is not used) |
| 4 | TCP | all | `scram-sha-256` |

Rule 1 keeps the existing maintenance commands (`docker exec tvde_postgres psql -U tvde_admin ...`) working. This does not widen access, because anyone who can run `docker exec` already controls the host and the data volume. The effective rules are recorded in `evidence/security/postgresql_roles_and_privileges.txt` (view `pg_hba_file_rules`).

**MongoDB 8.0.** Because the root user is created through `MONGO_INITDB_ROOT_*`, the image starts `mongod --auth` (`security.authorization: enabled`). After that user exists, the localhost exception no longer applies. Users are created with the SCRAM-SHA-256 mechanism only. Application and support users are defined in the `tvde_operations` database, so they must authenticate with `authSource=tvde_operations`; the backup user is defined in `admin`.

## 10.2 Accounts and Roles

Administrative access and application access are separated. Each login account inherits its privileges from a group role (PostgreSQL) or a role (MongoDB), so privileges are managed per function and not per user.

| Account | Type | PostgreSQL | MongoDB | Used by |
|------------------|---------|-----------------------------------|--------------------|--------------------------------------|
| `tvde_admin` | Administrative | Superuser (created by the image) | `root` on `admin` | Installation, DDL, seeding, tuning, user management, restores |
| `tvde_app` | Application | Login, member of `tvde_app_rw` | Custom role `tvdeAppRole` | Application scripts (stand-in for the proposed Django backend) |
| `tvde_support` | Read-only | Login, member of `tvde_support_ro`, read-only sessions | Built-in `read` on `tvde_operations` | Support operator and reporting (UC20, UC21) |
| `tvde_backup` | Backup | Login, member of `pg_read_all_data`, read-only sessions | Built-in `backup` on `admin` | `pg_dump` / `mongodump` (Section 12) |
| `tvde_owner` | Object owner | `NOLOGIN`, owns all tables, sequences and functions | – | Nobody logs in as owner |
| `tvde_app_rw`, `tvde_support_ro` | Group roles | `NOLOGIN` | – | Hold the privileges |

Design decisions:

- **Object owner different from the superuser.** All objects in `public` are owned by `tvde_owner` (`NOLOGIN`). Owner-only operations (`DROP`, `ALTER`, `TRUNCATE` without privilege, `GRANT`) therefore cannot be used by any login account other than `tvde_admin`.
- **No privileges through `PUBLIC`.** By default every PostgreSQL role can connect to any database, use the `public` schema and execute any function. The script revokes these privileges and grants `CONNECT`/`USAGE` explicitly. `ALTER DEFAULT PRIVILEGES` applies the same policy to objects created in the future.
- **No account other than `tvde_admin` has `CREATEROLE`, `CREATEDB`, `REPLICATION` or `BYPASSRLS`.**
- **Session limits.** Connection limits (20 for the application, 5 for support, 2 for backup) and `statement_timeout` for the application and support accounts. `default_transaction_read_only = on` is set for the support and backup accounts as a second barrier.
- **No deletes by the application.** The domain never deletes business records: accounts and vehicles are suspended, trips are cancelled and payments are refunded. `DELETE` and `TRUNCATE` are therefore not granted. Payment amounts and ratings are immutable after creation, and trip events in MongoDB are append-only.
- **The restore role is not granted to the backup account.** A stolen backup credential can read data but cannot overwrite it. Restores are performed by `tvde_admin`.

## 10.3 Permissions Matrix

### 10.3.1 PostgreSQL (database `tvde`, schema `public`)

S = SELECT, I = INSERT, U = UPDATE, D = DELETE, T = TRUNCATE, X = EXECUTE, – = denied.

| Object / operation | `tvde_admin` | `tvde_app` | `tvde_support` | `tvde_backup` |
|-------------------------------------------------|---------|-----------------------------------|---------|------------------|
| `passenger`, `driver`, `vehicle`, `driver_vehicle` | All | S I U | S | S |
| `trip` | All | S I U | S | S |
| `payment` | All | S I, U only on `status`, `provider_reference`, `paid_at` | S | S |
| `rating` | All | S I | S | S |
| `audit_records` (written only by the trigger on `payment`) | All | – | S | S (through `pg_read_all_data`) |
| DELETE / TRUNCATE on any table | Yes | – | – | – |
| `assign_trip(bigint, bigint, bigint)` | X | X | – | – |
| Trigger functions | Owner | Fired automatically, not callable | – | – |
| CREATE / ALTER / DROP objects | Yes | – | – | – |
| CREATE ROLE, GRANT, REVOKE | Yes | – | – | – |
| Change server settings (`ALTER SYSTEM`, `log_*`) | Yes | – | – | – |
| Read `pg_authid` (password verifiers) | Yes | – | – | – |
| Session mode | Read write | Read write | Read only | Read only |
| Max. connections | Unlimited | 20 | 5 | 2 |

### 10.3.2 MongoDB (database `tvde_operations`)

| Collection / operation | `tvde_admin` (`root`) | `tvde_app` (`tvdeAppRole`) | `tvde_support` (`read`) | `tvde_backup` (`backup`) |
|----------------------------------------------------|---------------|---------------------|----------------|----------------|
| `driver_locations` | All | find, insert, update | find | find |
| `trip_events` | All | find, insert (append-only) | find | find |
| `notifications` | All | find, insert, update | find | find |
| Remove documents | Yes | – | – | – |
| `audit_records` (written by the instrumented administrator client) | All | – | find | find |
| Any other collection | Yes | – | find | find |
| createIndex, drop, collMod | Yes | – | – | – |
| createUser, grantRolesToUser | Yes | – | – | – |
| Server log, `system.users` | Yes | – | – | – |
| Restore (`mongorestore`) | Yes | – | – | – |

The exact privileges stored by the servers are in `evidence/security/postgresql_roles_and_privileges.txt` and `evidence/security/mongodb_users_and_roles.txt`.

## 10.4 Demonstration of Permitted and Denied Operations

`scripts/security_tests.py` opens a real authenticated connection with each account; it does not use `SET ROLE`. For every test it records the expected and observed outcome, the error code and the server message. Allowed writes are rolled back (PostgreSQL) or removed by the administrator (MongoDB), so the dataset is not changed. Every connection uses the application name `tvde_security_tests` and every test is timestamped in UTC. This lets the same actions be found in the logs and audit records of Section 11.

**Result of the stored run: 46/46 tests PASS** (27 PostgreSQL, 19 MongoDB). Full tables: [`postgresql_access_tests.md`](../../evidence/security/postgresql_access_tests.md) and [`mongodb_access_tests.md`](../../evidence/security/mongodb_access_tests.md).

Representative results:

| Test | DBMS | Account | Operation | Expected | Observed |
|---|---|---|---|---|---|

The tests also confirm that the backup accounts are sufficient for their purpose: `pg_dump -U tvde_backup` and `mongodump -u tvde_backup` completed successfully on the same environment (Section 10.6).

PG-ADM-01 and MG-ADM-01 show that the administrative account can still create a role or user, grant and revoke a privilege and drop it. These are the privilege-change events required by Section 11.

## 10.5 Credential Handling and Network Exposure

- Passwords exist only in the local `.env` (ignored by Git); `.env.example` is the template with placeholders. `security_setup.py` refuses placeholders and passwords under 12 characters.
- Eight separate passwords (one per account and DBMS). Both DBMSs store only SCRAM-SHA-256 verifiers.
- Passwords are set with `ALTER ROLE ... PASSWORD` inside a transaction with `SET LOCAL log_statement = 'none'`, so they never reach the server log. MongoDB users are created through the driver, not on a command line.
- Rotation: change `.env` and re-run `security_setup.py` (idempotent). Emergency block: `ALTER ROLE tvde_app NOLOGIN` or `revokeRolesFromUser`.
- Ports are published only on `127.0.0.1`; PostgreSQL rejects replication connections. TLS is not enabled (Section 10.6).

## 10.6 Limitations and Differences from the Target Architecture

- **No TLS.** It was not configured because no certificate infrastructure exists in the local prototype and traffic stays on the host. One consequence is that `ALTER ROLE ... PASSWORD` sends the new password to the server in clear text over that local connection. The target architecture (Iteration 1, Section 4) requires encrypted database connections. Azure Database for PostgreSQL and Azure Cosmos DB for MongoDB enforce TLS by default.
- **Administrative accounts are all-powerful.** `tvde_admin` is a PostgreSQL superuser and a MongoDB `root`, as created by the images. It can bypass every control described here, including disabling logging. In production, administration would be split into several personal accounts with narrower roles (for example `userAdmin` and `dbAdmin` in MongoDB, or `CREATEROLE` without superuser in PostgreSQL), with the credentials kept in a secret manager such as Azure Key Vault.
- **Access to Docker means access to everything.** Any user who can run `docker exec` or read the Docker volumes can read the data files and log in as `tvde_admin` (peer rule). The host account is therefore part of the trusted computing base.
- **`tvde_admin` in MongoDB also has a SCRAM-SHA-1 credential**, because the image creates it with both mechanisms. The accounts created by the project use SCRAM-SHA-256 only.
- **One application account for all application actors.** Row-level separation between passengers or drivers is the responsibility of the application. PostgreSQL row level security was not used, because the application connects with a single account.
- **No source-address restrictions.** All host connections arrive from the Docker bridge gateway, so restricting `pg_hba.conf` or MongoDB `authenticationRestrictions` by IP address would not distinguish clients.
- **Re-run after schema changes.** If the schema is recreated, `security_setup.py` must be run again to transfer ownership and re-apply the grants. Default privileges cover new tables for the support role only. New application tables must be granted explicitly, which is intentional.
- **Test environment.** The stored evidence (run `4ba1a5cad62d`) was generated on 2026-12-18 at 21:55 UTC on a Windows 11 host with Docker Desktop, using the project images (`postgres:17`, PostgreSQL 17.12, and `mongo:8.0`, MongoDB 8.0.40), the schema scripts, the Section 9 indexes and the `recommended` dataset profile (50,000 trips, 10,000 passengers, 200,000 driver locations). The results apply to this single-host prototype, not to a managed cloud deployment. Each member can regenerate them locally with `python scripts/security_tests.py`.

# 11. Logging and Auditing

<div class="keybox"><div class="keytitle">Key results</div><ul><li>Native server logs in both DBMSs; PostgreSQL audit trigger; MongoDB instrumented audit collection.</li><li>All five required events (login ok, login failed, denied operation, privilege change, data change) evidenced in both DBMSs.</li><li>The application account cannot read, change or delete audit records.</li></ul></div>

Detailed documentation: `docs/iteration2/04_logging_and_auditing.md`. Script: `scripts/logging_audit.py`.

## 11.1 PostgreSQL Configuration

PostgreSQL uses native server logging configured in `docker-compose.yml`:

- `log_connections = on`
- `log_disconnections = on`
- `log_statement = ddl`
- `log_min_duration_statement = 100`
- `log_line_prefix = %m [%p] user=%u db=%d app=%a host=%r`

The logging settings record UTC timestamps, process identifiers, database usernames, database names, application names and client addresses where available.

DDL statements are recorded. Authentication successes and failures are recorded by PostgreSQL through `log_connections` and the authentication error. SELECT and DML statements with an execution time above 100 ms are recorded as slow or long-running statements.

PostgreSQL also records data modifications using `audit_records`. A trigger on `payment` writes:

- occurrence timestamp;
- database name;
- session actor;
- operation;
- table name;
- payment identifier;
- old/new status details.
- PostgreSQL backend process ID as the session identifier.

The trigger function has `SECURITY DEFINER` and is owned by `tvde_owner`. Therefore, `tvde_app` can modify `payment` and generate an audit record without receiving direct privileges on `audit_records`.

## 11.2 MongoDB Configuration

MongoDB Community Edition does not provide the native enterprise database auditing feature. The project therefore uses a justified alternative:

- MongoDB server logs for authentication and diagnostic events;
- MongoDB profiler level 1 with `slowms = 100` for slow operations;
- an `audit_records` collection written by an instrumented administrator client;
- role restrictions that prevent `tvde_app` from deleting or updating audit records.

The `audit_records` collection uses strict JSON Schema validation and a time/actor/operation index.
The instrumented update uses a generated request ID both as the MongoDB command `comment` and in the audit record, allowing correlation with profiler output where retained.

The application account is not allowed to write to this collection through its custom role. The audit test is performed by `scripts/logging_audit.py` using `tvde_admin`, while the audited action itself is performed by `tvde_app`.

This alternative does not capture every MongoDB access path. It cannot audit operations performed directly by an independent external client unless that client is instrumented or captured by the server profiler. It also cannot reconstruct which application column or field was changed for every native server operation. These limitations are documented below.

## 11.3 Event-Coverage Matrix

| Event | PostgreSQL mechanism | MongoDB mechanism | Location | Limitation |
|-------------|------------------------|-------------------------|--------------------|--------------------------------------|
| Successful login | `log_connections` and application name | MongoDB authentication/server log | Server logs | PostgreSQL failed login is in the log; password is never logged |
| Failed login | PostgreSQL authentication failure | MongoDB authentication failure | Server logs | Username and source may be available, but credentials are not |
| Denied operation | Server log or SQL error code | Server log plus access-test script | Server logs and security evidence | Client result is definitive; native MongoDB audit export is unavailable |
| Create/alter/drop role or user | `log_statement = ddl` / security test evidence | Instrumented security test | Server logs and security evidence | MongoDB role changes are not complete native audit events |
| Data modification | PostgreSQL trigger on `payment` | Instrumented client record for tested notification update | `audit_records` | PostgreSQL trigger coverage is currently limited to `payment`; MongoDB coverage is limited to instrumented paths |
| Diagnostic error | Native PostgreSQL/MongoDB server log | Native server log | Docker container logs | Log rotation remains local to the container |
| Slow query | PostgreSQL `log_min_duration_statement = 100` | MongoDB profiler, `slowms = 100` | PostgreSQL server log / MongoDB `system.profile` | PostgreSQL threshold is 100 ms; MongoDB profiler captures operations over the threshold |

The password setup is also protected from statement logging. PostgreSQL user setup uses `SET LOCAL log_statement = 'none'` around `ALTER ROLE ... PASSWORD`. MongoDB credentials are not passed on command lines in the setup script.

## 11.4 Demonstrated Incident Timeline

The repeatable exercise performs the following sequence:

1. `tvde_app` successfully connects to PostgreSQL and MongoDB.
2. `tvde_app` commits a reversible status update to PostgreSQL `payment`.
3. The PostgreSQL trigger writes an attributable audit record.
4. `tvde_app` performs a reversible status update on one MongoDB notification.
5. The instrumented client writes an attributable MongoDB audit record using `tvde_admin`.
6. `tvde_app` attempts to delete PostgreSQL and MongoDB audit records; both operations are denied.
7. The server logs are collected and linked to the security test application names.

The security test script additionally demonstrates successful login, failed login and denied operations. Its privilege-change test creates and removes temporary PostgreSQL and MongoDB roles/users.

The following timeline was reconstructed from the server logs, the audit records and the test results of 2026-12-18. All times are UTC.

| Time | DBMS | Actor | Action | Resource | Outcome | Source |
<<<<<<< HEAD
|---|---|---|---|---|---|---|
| 21:55:42.436 | PostgreSQL | `tvde_app` | Login | `tvde` | Success | Server log |
| 21:55:42.460 | PostgreSQL | `tvde_app` | Login with a wrong password | `tvde` | Failed | Server log |
| 21:55:42.566 | PostgreSQL | `tvde_app` | `DELETE` | `payment` | Denied | Server log |
| 21:55:42.778–42.785 | PostgreSQL | `tvde_admin` | `CREATE ROLE`, `GRANT`, `REVOKE`, `DROP ROLE` | Temporary role `tvde_probe_4ba1a5cad62d`, table `rating` | Success | Server log |
| 21:55:43.489 | MongoDB | `tvde_app` | Login | `tvde_operations` | Success | Server log |
| 21:55:43.539 | MongoDB | `tvde_app` | Login with a wrong password | `tvde_operations` | Failed (code 18) | Server log |
| 21:55:43.647 | MongoDB | `tvde_app` | `delete` | `trip_events` | Denied (code 13) | Server log |
| 21:55:43.998 | MongoDB | `tvde_admin` | Create user, grant and revoke role, drop user | Temporary user | Success | `access_tests.json`, `MG-ADM-01` |
| 21:55:56.713 | PostgreSQL | `tvde_app` | `UPDATE` of `status`, `PAID` to `PENDING` | `payment/1` | Success | `audit_records`, session 79 |
| 21:55:56.892 | PostgreSQL | `tvde_app` | `DELETE` | `audit_records` | Denied | Server log |
| 21:55:56.970 | MongoDB | `tvde_app` | `UPDATE` of `status`, `READ` to `UNREAD` | `notifications/6b1d81f8d69b28f9e5a522d0` | Success | `audit_records` document, request `d1743583-f8ef-4edc-80a3-15a67afaec58` |
| 21:55:57.002 | MongoDB | `tvde_app` | `delete` | `audit_records` | Denied (code 13) | Server log; `audit_records` document, request `411529ef-eb59-4357-89fc-8a2ec35041c7` |
=======
|------------|-------|---------|------------------------|----------------------------|----------|-----------------------------|
| 00:18:31.119 | PostgreSQL | `tvde_app` | Login | `tvde` | Success | Server log |
| 00:18:31.144 | PostgreSQL | `tvde_app` | Login with a wrong password | `tvde` | Failed | Server log |
| 00:18:31.255 | PostgreSQL | `tvde_app` | `DELETE` | `payment` | Denied | Server log |
| 00:18:31.468–31.471 | PostgreSQL | `tvde_admin` | `CREATE ROLE`, `GRANT`, `REVOKE` | Temporary role `tvde_probe_b06a63751e2d`, table `rating` | Success | Server log |
| 00:18:32.069 | MongoDB | `tvde_app` | Login | `tvde_operations` | Success | Server log |
| 00:18:32.101 | MongoDB | `tvde_app` | Login with a wrong password | `tvde_operations` | Failed (code 18) | Server log |
| 00:18:32.285 | MongoDB | `tvde_app` | `delete` | `trip_events` | Denied (code 13) | Server log |
| 00:18:32.614 | MongoDB | `tvde_admin` | Create user, grant and revoke role, drop user | Temporary user | Success | `access_tests.json`, `MG-ADM-01` |
| 00:21:20.893 | PostgreSQL | `tvde_app` | `UPDATE` of `status`, `PAID` to `PENDING` | `payment/1` | Success | `audit_records`, session 86 |
| 00:21:20.964 | PostgreSQL | `tvde_app` | `DELETE` | `audit_records` | Denied | Server log |
| 00:21:21.061 | MongoDB | `tvde_app` | `UPDATE` of `status` | `notifications/6b1d81f8d69b28f9e5a522d0` | Success | `logging_audit_events.json`, request `2d5bc824-3353-4cb7-9739-117ff912b4d9` |
| 00:21:21.061 | MongoDB | `tvde_app` | `delete` | `audit_records` | Denied (code 13) | Server log |
>>>>>>> 6dd0e28025975b0f71f069aa631c586356931740

**Reading the timeline.** The application account tried to delete business data and audit records in both DBMSs, and every attempt was denied. Its two audited changes, one payment and one notification, were restored by the test afterwards. The server log times come from `part4_log_excerpt.txt`. The time of the MongoDB update is the `timestamp` of its `audit_records` document, written by the instrumented client immediately after the operation. The stored audit records of both DBMSs (the PostgreSQL row and the two MongoDB documents) are exported in the `audit_record` fields of `logging_audit_events.json`.

| Required action | PostgreSQL evidence | MongoDB evidence |
|------------|----------------------------------------------------|--------------------------------------------------------|
| Successful login | `part4_log_excerpt.txt`, `connection authorized` for `tvde_app` | `part4_log_excerpt.txt`, `Successfully authenticated` for `tvde_app` |
| Failed login | `part4_log_excerpt.txt`, `FATAL: password authentication failed`; also `PG-AUTH-02` | `part4_log_excerpt.txt`, authentication failure; also `MG-AUTH-02` |
| Denied operation | `part4_log_excerpt.txt`, permission error; result in `logging_audit_events.json` | `part4_log_excerpt.txt`, `Checking authorization failed`; result in `logging_audit_events.json` |
| Privilege change | `part4_log_excerpt.txt`, `CREATE ROLE` / `GRANT` / `REVOKE` from `tvde_admin`; `PG-ADM-01` | `MG-ADM-01` in `mongodb_access_tests.md` and `access_tests.json`; MongoDB Community does not provide native successful role-change audit records |
| Data modification | `part4_log_excerpt.txt` and `logging_audit_events.json`, actor, timestamp, payment ID and session PID | `part4_log_excerpt.txt` and `logging_audit_events.json`, actor, timestamp, notification ID and request ID |

## 11.5 Protection and Retention

PostgreSQL `audit_records` is owned by `tvde_owner`. `tvde_app` has no SELECT, INSERT, UPDATE or DELETE privilege on it. Trigger inserts are possible through the trigger function's security context. `tvde_support` can only read it. `tvde_backup` has no direct grant on the table, but can read it because it is a member of `pg_read_all_data`, which is needed to include the audit trail in the backups; it cannot modify it. `tvde_admin` retains all privileges and can still disable or modify the audit mechanism.

MongoDB `audit_records` is not included in `tvdeAppRole`. `tvde_app` cannot read, insert, update or delete it. `tvde_support` can read it, because the built-in `read` role covers every collection of `tvde_operations`, and `tvde_backup` can read it through the built-in `backup` role. Neither account can modify it. `tvde_admin`/`root` can tamper with or delete the collection.

Docker Compose configures the `json-file` logging driver for both containers with `max-size = 10m` and `max-file = 3`. This limits each service's Docker log files to approximately 30 MiB, rotating the oldest file when the limit is reached. The database audit data themselves remain in their database volumes.

The local retention and access policy is:

- retain the most recent three rotated Docker log files per service (size-based retention; not an exact day-based guarantee);
- retain security and audit evidence until project submission;
- copy required incident evidence into `evidence/logging_auditing/part4_log_excerpt.txt` before raw logs rotate;
- commit only filtered and sanitized `.txt` excerpts, not entire raw `.log` files;
- remove large generated logs after documenting and reproducing the incident;
- restrict the host directory and evidence repository to project members.

No passwords or authentication tokens are stored in `logging_audit_events.json`, server log evidence or MongoDB audit details.

## 11.6 Logging Settings During Performance Measurements

Performance measurements should use documented settings. The query-tuning section used:

- PostgreSQL `log_min_duration_statement = -1`;
- PostgreSQL `log_statement = none`;
- PostgreSQL `logging_collector = off`;
- MongoDB profiler level 0 with `slowms = 100`.

Those values differ from the logging configuration of this section. Measurements are therefore not repeated with logging enabled; enabling logging would add I/O overhead and would not be the same workload or environment. The final configuration uses the auditing settings of this section: PostgreSQL `log_statement = ddl` and `log_min_duration_statement = 100`, set in `docker-compose.yml`, and MongoDB profiler level 1, set by `database/mongodb/07_logging_audit.js`. The query-tuning results of Section 9 are therefore valid for the tuned settings above and must be repeated with logging disabled before being compared with new measurements.

## 11.7 Logging Overhead and Limitations

DDL logging, a 100 ms slow-statement threshold and profiler level 1 record few events, so the overhead is low; full statement logging was avoided for this reason. Logs are local, without TLS, immutable storage or alerting. The MongoDB alternative captures login attempts, slow operations, one attributable instrumented modification and denied changes to the audit records. It does not capture every direct access path, so it is not presented as complete database auditing.

# 12. Backup and Recovery

<div class="keybox"><div class="keytitle">Key results</div><ul><li><code>pg_dump</code> and <code>mongodump</code> with a read-only backup account; SHA-256 checked before restore.</li><li>Restore into separate databases validated with 30/30 checks.</li><li>RTO met (1.8 s and 5.3 s); RPO not met by daily logical backups (up to 24 h).</li></ul></div>

Detailed documentation: `docs/iteration2/05_backup_and_recovery.md`. Script: `scripts/backup_restore.py`.

## 12.1 What Was Implemented Compared to Iteration 1

| Iteration 1 policy | Iteration 2 prototype | Status |
|-----------------------------------------------|----------------------------------------------|---------------------------|
| PostgreSQL logical backup with `pg_dump -Fc` | `pg_dump --format=custom` with the `tvde_backup` account | Implemented |
| MongoDB logical backup with `mongodump` | `mongodump --archive --gzip` with the `tvde_backup` account | Implemented |
| Restore with `pg_restore` / `mongorestore` into an isolated database | Restore into `tvde_restore_test` and `tvde_operations_restore_test` | Implemented |
| Validation by counts, constraints, indexes and queries | About 30 automatic checks (Section 12.4) | Implemented |
| Backups kept apart from the database volumes | Files copied out of the containers to `backups/` on the host | Implemented (same physical disk, see limitations) |
| Daily / weekly / monthly retention | `prune --keep N` keeps the last N backups; no scheduler | Partly (manual or cron) |
| PostgreSQL WAL archiving and PITR (target production) | Not implemented | Proposed only |
| MongoDB snapshots or continuous backup (target production) | Not implemented (no replica set in the prototype) | Proposed only |
| Encrypted, off-site backup storage | Not implemented | Proposed only |

The only change from the Iteration 1 plan is that MongoDB is backed up to a single compressed archive (`--archive --gzip`) instead of a folder (`--out`). One file is easier to copy, hash and restore with a different database name.

## 12.2 Backup Procedure

`python scripts/backup_restore.py backup | restore | validate | all | list | prune --keep 7`. The script calls `pg_dump`/`pg_restore` and `mongodump`/`mongorestore` inside the containers. The PostgreSQL password is passed in `PGPASSWORD` and the MongoDB password through a temporary config file with mode 600, so neither appears in process lists or shell history.

### 12.2.1 Scope, format, accounts and location

| | PostgreSQL | MongoDB |
|---------|---------------------------------------------------------|------------------------------------------------------|
| Tool | `pg_dump` 17 | `mongodump` (MongoDB Database Tools shipped with `mongo:8.0`) |
| Scope | Database `tvde`: schema, data, constraints, triggers, functions, indexes, privileges, `audit_records` | Database `tvde_operations`: all collections, indexes, JSON Schema validators, `audit_records` |
| Not included | Roles and passwords (cluster level; recreated by `security_setup.py`) | Users and roles; `system.profile` |
| Format | Custom archive, compressed (level 6) | BSON archive, gzip |
| Account | `tvde_backup` (`pg_read_all_data`, read-only sessions) | `tvde_backup` (built-in `backup` role) |
| Location | `backups/<backup_id>/tvde_postgres.dump` | `backups/<backup_id>/tvde_mongodb.archive.gz` |

The backup account can only read. A stolen backup password cannot change or delete data. Restores use `tvde_admin`, as decided in Section 10 (Security and Access Management).

Each backup folder has a `manifest.json` with:

- the backup id (UTC timestamp) and tool versions;
- size, duration and SHA-256 hash of each file;
- the number of entries in the PostgreSQL archive (`pg_restore --list`);
- row and document counts of the source just before the backup;
- the number of constraints, triggers, indexes and functions, and the MongoDB indexes and validators.

The hash is checked again before every restore, so a changed or damaged file is refused.

## 12.3 Consistency Between the Two Databases

There is no shared snapshot across PostgreSQL and MongoDB, and the project does not use distributed transactions. The two backups are taken one after the other. The order was chosen on purpose:

1. **MongoDB first, then PostgreSQL.** MongoDB documents point to PostgreSQL rows (`trip_id`, `driver_id`, `passenger_id`). The application never deletes PostgreSQL rows (see the permissions matrix), so every id saved in the MongoDB backup already exists when the PostgreSQL backup starts a moment later.
2. **Restore PostgreSQL first, then MongoDB.** This follows Section 5.2 of the policy: the business data is restored and checked before the operational data that depends on it.
3. **Cross-database check after restore.** The validation confirms that every `trip_id`, `driver_id` and `recipient_id` in the restored MongoDB copy exists in the restored PostgreSQL copy.

The gap between the two dumps is a few seconds. A trip created in that gap is in the PostgreSQL backup but its first events are not in the MongoDB backup. This is accepted: missing events are less harmful than events that point to a trip that does not exist. In the prototype the backups run without other writers, so the gap is empty.

## 12.4 Validation of the Restored Data

A successful backup alone does not prove anything. `validate` runs these checks and stops with exit code 1 if any fails:

| Area | PostgreSQL | MongoDB |
|-------------|-----------------------------------------------------|------------------------------------------------------|
| Counts | Rows per table equal the source counts at backup time | Documents per collection equal the source counts at backup time |
| Structure | Same number of constraints, triggers, indexes and functions | Same index names per collection; validators present |
| Integrity | No trip without passenger, driver or vehicle; no payment or rating without trip | Validator rejects an invalid notification (code 121) |
| Rules still active | A payment with `amount = -1` is rejected (`CHECK`) | – |
| Queries | Q1 revenue per month, Q2 top-rated drivers, Q3 payments per status: same result as the source | M-Q1 events per type, M-Q2 unread notifications, M-Q3 last driver locations: same result as the source |
| Cross-database | – | Every `trip_id`, `driver_id` and `recipient_id` exists in the restored PostgreSQL copy |

The query checks compare the restored copy with the live source. They are only valid when nothing writes to the source between the backup and the validation, which is the case in the test.

## 12.5 Results

The full output of the last run is in [`evidence/backup_recovery/backup_restore_results.md`](../../evidence/backup_recovery/backup_restore_results.md). Summary for the `recommended` profile:

Backup id `20261213T022730Z`, PostgreSQL 17.12 (`pg_dump` 17.12), MongoDB Database Tools 100.20.1. Overall validation result: **PASSED** (30 of 30 checks).

| DBMS | Records in backup | Backup size (MiB) | Backup (s) | Restore tool (s) | Restore total (s) |
|------------|-----------------------------------------:|-----------------:|-----------:|----------------:|-----------------:|
| PostgreSQL | 168,123 rows in 8 tables | 3.902 | 0.573 | 0.422 | 1.056 |
| MongoDB | 560,167 documents in 3 collections | 11.857 | 0.671 | 4.330 | 4.621 |

Validation of both restored databases took 0.72 s. `mongorestore` reported 560,167 documents restored and 0 failed. The PostgreSQL archive has 101 entries (`pg_restore --list`).

MongoDB is slower to restore than PostgreSQL even though the data is similar in size: it has more records (560k vs 168k) and rebuilds its indexes, including the `2dsphere` index, after loading the documents.

Environment: same machine and Docker setup as Section 9 (see `evidence/query_tuning/baseline/environment.json`). Warm cache. No other workload during the test. Logging settings as in Section 11.

## 12.6 Comparison with RTO and RPO

| DBMS | Target RTO | Target RPO | Prototype RTO | Prototype worst-case RPO |
|-----------|-----------:|-----------:|-------------------------------------------------|------------------------------------|
| PostgreSQL | 1 hour | 15 minutes | 1.8 s (restore 1.06 s + validation 0.72 s) | 24 hours (one dump per day) |
| MongoDB | 2 hours | 1 hour | 5.3 s (restore 4.62 s + validation 0.72 s) | 24 hours (one dump per day) |

**RTO.** The measured restore time is far below the target. This is expected with a dataset of tens of MiB. The measurement does not include work that a real incident needs: noticing the problem, deciding what to restore, and reconnecting the application. Those steps are timed in the recovery drill (Incident Response Plan, Section 13.6). With the `extended` profile or real production volumes the restore time grows roughly with the data size, and index builds become the slow part.

**RPO.** The prototype does **not** meet the RPO. With one logical backup per day, up to 24 hours of changes can be lost. Running `pg_dump` every 15 minutes is possible at this size, but it does not scale: each dump reads the whole database. As planned in Iteration 1, the RPO targets need:

- PostgreSQL: continuous WAL archiving plus a base backup, which allows point-in-time recovery (loss limited to the last archived WAL segment, normally under a minute);
- MongoDB: a replica set with oplog-based continuous backup or frequent snapshots.

The recovery drill shows this gap in practice: data written after the last backup cannot be recovered from it.

**Measurement limitations.**

- Times include `docker exec` and `docker cp` overhead.
- Only a small dataset and a warm cache were used.
- The backup and the database are on the same physical disk.
- Each value comes from a single run; `backup_history.csv` keeps every run so that more runs can be compared.

## 12.7 Limitations

- Backups are not encrypted and stay on the same machine. The target design stores them encrypted in separate object storage with deletion protection.
- No point-in-time recovery. The RPO targets are not met by the prototype (Section 12.6).
- PostgreSQL roles and MongoDB users are not in the backups. After a full rebuild, run `scripts/security_setup.py` before using the application accounts.
- The script assumes no writers during the backup. With an active application, `pg_dump` is still consistent on its own (it uses one snapshot), but MongoDB `mongodump` without `--oplog` is not a point-in-time copy. `--oplog` needs a replica set.
- The restore test uses the same PostgreSQL and MongoDB servers as the main databases, in separate databases. A full test of a lost server is covered by scenario S3 of the incident response plan.

# 13. Incident Response and Data Recovery Plan

<div class="keybox"><div class="keytitle">Key results</div><ul><li>Four scenarios with detection, containment, recovery, validation, communication and follow-up.</li><li>Controlled drill: 14,395 deleted payments recovered with identical count, total and hash (5/5 checks, 6.2 s).</li><li>The 3 events written after the backup were lost, as expected — this is the RPO gap.</li></ul></div>

Full plan: `docs/iteration2/06_incident_response_plan.md`. Drill script: `scripts/recovery_drill.py`.

## 13.1 Roles and Responsibilities

In the prototype the team plays every role. In production each role would be a named person with a deputy.

| Role | Who (team) | Main tasks |
|---------------------------|------------|---------------------------------------------------------------------------------|
| Incident lead / DBA on call | Element 5 | Opens the incident, sets severity, decides on restore, runs recovery, writes the report |
| Security lead | Element 3 | Account lockout, password rotation, privilege review |
| Audit and evidence | Element 4 | Collects and preserves logs and audit records, builds the timeline |
| Data owner | Element 1 | Confirms which data is affected and what "correct" looks like; checks integrity rules |
| Application and performance | Element 2 | Stops or reconnects the application, runs the representative queries after recovery |

## 13.2 Severity Levels

| Level | Meaning | Example | First response |
|------|----------------------------------------------------|------------------------------------------|--------------------|
| SEV1 | Business data lost or exposed, or platform down | Payments deleted; credentials leaked | Immediately |
| SEV2 | Partial loss or wrong data, platform still runs | Notifications corrupted | Within 1 hour |
| SEV3 | No data impact yet, risk found | Backup failed once; many failed logins | Next working day |

The recovery targets come from the Iteration 1 policy: PostgreSQL RTO 1 h / RPO 15 min, MongoDB RTO 2 h / RPO 1 h. The prototype meets the RTO but not the RPO (see Section 12.6).

## 13.3 Common Steps for Every Incident

1. **Detect.** Alert, failed check, or user report. Write down the time in UTC.
2. **Assess.** Which DBMS, which tables or collections, which period, which accounts. Set the severity.
3. **Contain.** Stop the damage from growing. Do not delete or overwrite evidence.
4. **Preserve evidence.** Save logs and audit records **before** any restore (commands in Section 13.3).
5. **Recover.** Restore into a separate database first, then copy back or switch over.
6. **Validate.** Counts, integrity checks, representative queries, cross-database references.
7. **Communicate.** Short updates at the start, after containment and at the end.
8. **Follow up.** Short blameless report within 5 working days, with actions and owners.

Evidence is collected with the commands in `06_incident_response_plan.md` (server logs, both audit trails, current privileges) into a folder outside Git, with a `SHA256SUMS` file.

## 13.4 Scenario S1 – Accidental Deletion or Corruption of Transactional Data (PostgreSQL)

**Example.** An administrator runs a clean-up script against the wrong database and deletes the last month of payments. A wrong `UPDATE` without `WHERE` has the same handling.

| Phase | Actions |
|---------|---------------------------------------------------------------------------------------------------------------|
| Detection | Audit trigger rows with `operation = 'DELETE'` on `payment` (the application account has no `DELETE`, so any `DELETE` is unusual); sudden drop in `SELECT count(*)`; failed nightly validation; user reports of missing receipts. |
| Assessment | Query `audit_records` for actor, session, time window and number of rows. Find the last backup taken **before** the first bad statement. List changes made after that backup, because the backup cannot bring them back. |
| Containment | Stop the job or session (`SELECT pg_terminate_backend(pid)` with the `session_id` from the audit record). Suspend writes on the affected table: `REVOKE INSERT, UPDATE ON payment FROM tvde_app_rw`. Do **not** restore over `tvde`. |
| Recovery | Restore the backup into a staging database (`restore_postgresql(..., "tvde_recovery")`). Copy only the missing rows back with `INSERT ... SELECT` keyed on `payment_id`. Re-apply the original grants from `08_security_roles.sql`. Changes after the backup are rebuilt from other sources (payment provider, MongoDB `trip_events`) or reported as lost. |
| Validation | Count, total amount and hash of the period equal the backup values; no payment without trip; Q3 "payments per status" gives the expected result; the application account can write again. |
| Communication | Internal: team channel at detection, containment and end. External (production): finance team, and the data protection officer if personal data was lost. |
| Follow-up | Run maintenance scripts with a read-only account by default; require `BEGIN` + check + `COMMIT`; add a row-count alarm; reduce the RPO with WAL archiving. |
| Responsible | Lead: Element 5. Evidence: Element 4. Data checks: Element 1. |
| Evidence | `audit_records` rows of the incident, PostgreSQL log lines with the session PID and `application_name`, backup id and manifest, validation output. |

This scenario is the one demonstrated in the controlled drill (Section 13.6).

## 13.5 Scenarios S2–S4 (summary)

The full phase-by-phase tables of S2, S3 and S4 (detection, assessment, containment, recovery, validation, communication, follow-up, responsibility and evidence) are in `06_incident_response_plan.md`. Summary:

| Scenario | Detection | Containment | Recovery and validation |
|---------------------------|-------------------------|------------------------------|--------------------------------------|
| **S2** Credential compromise (e.g. `tvde_app` password pushed to Git) | Secret scanning; bursts of failed logins in the logs | `ALTER ROLE ... NOLOGIN`, end sessions, empty MongoDB roles; rotate with `security_setup.py` | Re-enable; `security_tests.py` passes; old password refused; check audit for writes (then S1). GDPR notification within 72 h if data was read |
| **S3** Loss of a database volume or server | Container fails; `pg_isready` / `ping` fail | Stop the application; keep the broken volume | New server; restore PostgreSQL, run `security_setup.py`, restore MongoDB; `validate_data.py` |
| **S4** Corruption of MongoDB data (faulty bulk update) | Profiler shows a large `updateMany`; unread count drops | Roll back the release; remove `update` from the app role | Restore the collection into staging; write back by `_id` |

## 13.6 Controlled Data-Loss Drill

The S1 scenario (plus the related MongoDB data) was run end to end with `scripts/recovery_drill.py`. The drill never touches `tvde` or `tvde_operations`.

```bash
python scripts/backup_restore.py backup      # if no backup exists yet
python scripts/recovery_drill.py             # add --keep to inspect the drill databases
```

The script restores the latest backup into disposable databases, records a baseline (count, total and MD5 hash of the last month of payments), writes 3 trip events that are not in any backup, deletes the month of payments and its trip events as `tvde_admin`, detects the incident through the audit trigger, revokes writes, restores into staging databases, copies back only the missing data, validates and cleans up.

Results are in [`evidence/incident_response/recovery_drill_results.md`](../../evidence/incident_response/recovery_drill_results.md) (timeline, checks, audit summary). Server log lines of the drill are in `drill_postgresql_log.txt` and `drill_mongodb_log.txt` in the same folder. They were collected together with Element 4, so the audit trail can show both the deletion (`DELETE` by `tvde_admin`) and the recovery (`INSERT` by `tvde_admin`, `application_name = tvde_drill_recovery`).

Run `6cb84a97db66`, using backup `20261213T022730Z`. Result: **PASSED** (5 of 5 checks).

| Measure | Value |
|--------------------------------------------------|----------------------------------------------------------------------|
| Payments deleted / recovered | 14,395 / 14,395 (all payments created since 2026-10-01) |
| Trip events deleted / recovered | 86,373 / 86,370 |
| Payments of the period after recovery | Same count, total (372,848.43) and MD5 hash as before the incident |
| Detection → validated | 5.6 s |
| Incident → validated | 6.2 s |
| Post-backup trip events lost | 3 of 3 (expected: they were written after the backup) |

The audit trail recorded 14,395 `DELETE` rows by `tvde_admin` at 02:27:54 UTC and 14,395 `INSERT` rows by `tvde_admin` at 02:27:58 UTC (the recovery). The PostgreSQL server log also caught the `DELETE` as a slow statement (100 ms) with `app=tvde_drill_operator`, the client address and the parameter value. That links the audit record to the session.

**What the drill shows.** Recovery from a logical backup is quick and exact for data that was in the backup. Data written after the backup is lost, which is the RPO gap discussed in Section 12 (Backup and Recovery). The audit trigger gave the actor, the time window and the number of rows at once. In MongoDB, detection relied on counts, because Community Edition has no native audit of deletes.

**Limits of the drill.** It is scripted, so detection is immediate; in a real incident, detection and decision time would dominate. It runs on the same servers as the main databases, in separate databases.

# 14. Use of Generative AI

## 14.1 Iteration 1

Tool: ChatGPT (OpenAI).

The following table summarises the tasks supported by ChatGPT and how its outputs were reviewed by the team.

| Purpose | Project artefacts or tasks | Review and validation |
|------------------------------------------|----------------------------|--------------------------------------------------|
| Writing and language correction: spelling, grammar and word choice improvements. | Written project documentation. | The team reviewed the changes to ensure that the original technical meaning was preserved. |
| Brainstorming: discussing possible approaches and alternatives to support decision-making. | Project planning and technical decision-making tasks. | The team evaluated suggestions against the project requirements. The evaluation of alternatives and final technical decisions remained the team’s responsibility. |
| Diagram digitization: converting manually drawn diagrams into a digital format without changing their structure. | Digital versions of manually drawn project diagrams. | The team compared the digital diagrams with the original sketches to verify that their structure was preserved. |


The full prompt used for the diagram digitisation is kept in the extended documentation (`ADMBD-2026-27-group17-it2-extended.md`, Section 14.1).

## 14.2 Iteration 2

**[TO COMPLETE: add a row for any other GenAI tool used by a member during Iteration 2, and fill in the validation column.]**

| Tool | Purpose | Project artefacts or tasks | Review and validation by the team |
<<<<<<< HEAD
|---|---|---|---|
| Claude (Anthropic), through Claude Code in VS Code | Consolidation of the final report and review of it against the Iteration 2 requirements and the stored evidence | `docs/iteration2/ADMBD-2026-27-group17-it2.md`; `README.md` (execution commands); `instructions.md` (step 8) | **[TO COMPLETE: how the team checked the output, e.g. figures, dates and profiles compared with the files in `evidence/`]** |
| Claude (Anthropic), through Claude Code in VS Code | Code change: export of the MongoDB `audit_records` document in the logging evidence | `scripts/logging_audit.py` | **[TO COMPLETE: e.g. code reviewed and script re-run on the local environment]** |
=======
|--------------------|-----------------------------------------|-----------------|------------------------------------------|
| Claude (Anthropic) | Drafting support for the response to the Iteration 1 feedback: structure of Appendix B, sizing calculations from the measured values, search of public price and SLA pages, Graphviz sources of Figures B.1–B.3 | Appendix B; `docs/iteration2/diagrams/` | The team checked every derived number against the evidence files of Sections 8, 9 and 12, checked prices and SLAs against the cited sources, and adjusted the assumptions of the load scenarios |
| **[TO COMPLETE: other tools used by the team]** | | | |
>>>>>>> 6dd0e28025975b0f71f069aa631c586356931740

The responsibility statement of Section 14.1 also applies to Iteration 2: all submitted code, queries, configurations, measurements and documentation were reviewed by the team, and every member must be able to explain them.

# 15. Project Repository and Group Self-Evaluation

## 15.1 Project Identification

- **Course:** Database Administration (ADMBD)
- **Academic year:** 2026/2027
- **Group:** 17
- **Project:** Ride-Hailing Platform (TVDE)
- **Submission:** Iteration 2 — Implementation and Demonstration (final report covering Iterations 1 and 2)

## 15.2 Project Repository

**URL:** [https://github.com/LadyCiaradh/ADMBD-2026-27-group17](https://github.com/LadyCiaradh/ADMBD-2026-27-group17)

- **Tags:** `iteration1` identifies the version submitted for Iteration 1; `iteration2` identifies the version submitted with this report.
<<<<<<< HEAD
- **Submitted files:** `ADMBD-2026-27-group17-it2.zip` (repository archive downloaded from GitHub for the tag `iteration2`) and `ADMBD-2026-27-group17-it2.pdf` (this report, generated from the Markdown sources of the same tagged version).
- **Documentation sources:** Markdown files in `docs/iteration1/` (with diagrams in `docs/iteration1/diagrams/`) and `docs/iteration2/`.
- **Execution instructions:** `instructions.md` contains the deployment, seeding, testing, log inspection, backup and restore commands referred to in Sections 9, 10 and 12. The `README.md` lists the prerequisites, DBMS and dependency versions, the configuration (`.env` from `.env.example`), the approximate resource requirements and, in execution order, the commands to install, load data, run the tests, inspect the logs, and back up and restore, with references to the corresponding steps of `instructions.md`.
=======
- **Submitted files:** `ADMBD-2026-27-group17-it2.zip` (repository archive downloaded from GitHub for the tag `iteration2`) and `ADMBD-2026-27-group17-it2.pdf` (this report, generated from `docs/iteration2/ADMBD-2026-27-group17-it2.md` in the same tagged version).
- **Documentation sources:** Markdown files in `docs/iteration1/` and `docs/iteration2/` (one file per part, `01_*.md` to `06_*.md`). Diagrams are in `docs/iteration1/diagrams/` and `docs/iteration2/diagrams/`.
- **Execution instructions:** `README.md` lists the prerequisites, DBMS and dependency versions, the configuration (`.env` from `.env.example`), the execution order and the approximate resource requirements. `instructions.md` contains the full commands to deploy, seed, test, inspect logs and audit records, back up and restore.
>>>>>>> 6dd0e28025975b0f71f069aa631c586356931740
- **Not included in the repository:** generated datasets (reproducible with `scripts/seed_all.py`), backup files (`backups/`, `*.dump`), raw server logs (`*.log`) and the local `.env` file. Sanitised log excerpts and test results are committed under `evidence/`.

## 15.3 Group Self-Evaluation

<<<<<<< HEAD
**Iteration 1**

| Student number | Name | Main responsibility |
|---|---|---|
| 1221715 | Jorge Cruz | Database technology comparison and selection |
| 1131504 | Joana Soares | Database model specification |
| 1201806 | João Veríssimo | Deployment architecture analysis |
| 1250522 | João Fonseca | Backup and recovery policy specification |
| 1211622 | Rafael Fonseca | Scalability and elasticity planning |

**Iteration 2**

The incident response plan (Section 13.2) assigns roles to "Element 1" to "Element 5".

| Student number | Name | Element (Section 13.2) | Main responsibility in Iteration 2 |
|---|---|---|---|
| 1221715 | Jorge Cruz | Element 2 | Query testing and tuning |
| 1131504 | Joana Soares | Element 1 | Schema and seeding |
| 1201806 | João Veríssimo | Element 5 | Backup and recovery |
| 1250522 | João Fonseca | Element 3 | Security and access management |
| 1211622 | Rafael Fonseca | Element 4 | Logging and auditing |
=======
| Student number | Name | Rating — select one option from the scale | Tasks the student was responsible for |
|---|---|---|---|
| 1221715 | Jorge Cruz | **[TO COMPLETE]** | **[TO COMPLETE]** |
| 1131504 | Joana Soares | **[TO COMPLETE]** | **[TO COMPLETE]** |
| 1201806 | João Veríssimo | **[TO COMPLETE]** | Backup and recovery; incident response and data recovery plan (Element 5) **[TO CONFIRM]** |
| 1250522 | João Fonseca | **[TO COMPLETE]** | **[TO COMPLETE]** |
| 1211622 | Rafael Fonseca | **[TO COMPLETE]** | **[TO COMPLETE]** |
>>>>>>> 6dd0e28025975b0f71f069aa631c586356931740

Scale: "Did not work"; "Far below average"; "Slightly below average"; "Average"; "Slightly above average"; "Far above average"; "Did all the work". The ratings compare each member with the other members of the team: if one member is rated above average, at least one other must be rated below average. The roles "Element 1" to "Element 5" of the incident response plan (Section 13.1) correspond to the members as follows: **[TO COMPLETE]**.

<<<<<<< HEAD
Scale: "Did not work", "Far below average", "Slightly below average", "Average", "Slightly above average", "Far above average", "Did all the work". The ratings compare each member with the other members of the team; if some members are rated above average, others must be rated below average.

**Iteration 1 (as submitted)**

| Student number | Name | Rating |
|---|---|---|
| 1221715 | Jorge Cruz | Average |
| 1131504 | Joana Soares | Average |
| 1201806 | João Veríssimo | Average |
| 1250522 | João Fonseca | Average |
| 1211622 | Rafael Fonseca | Average |

**Iteration 2**

| Student number | Name | Rating |
|---|---|---|
| 1221715 | Jorge Cruz | Average |
| 1131504 | Joana Soares | Average |
| 1201806 | João Veríssimo | Average |
| 1250522 | João Fonseca | Average |
| 1211622 | Rafael Fonseca | Average |
=======
For reference, the Iteration 1 self-evaluation rated all members "Average", with the following areas: Jorge Cruz – database technologies; Joana Soares – database models; João Veríssimo – deployment architecture; João Fonseca – backup policy; Rafael Fonseca – scalability plan.
>>>>>>> 6dd0e28025975b0f71f069aa631c586356931740

# Appendix A. Improvements to the Iteration 1 Submission

This appendix lists how Iteration 2 extended or corrected the Iteration 1 components (Sections 1–6). Sections 1–6 are kept as submitted; the improvements are described here and in the referenced sections.

## A.1 Database Models (Section 3)

- **Integrity rules moved into the database.** Iteration 1 left several rules to the application ("reinforced through database constraints whenever appropriate", Section 1.5). They are now enforced by PostgreSQL (Section 8.2.1):
  - ratings only for completed trips (`validate_rating_trip()`);
  - only permitted status transitions (`validate_trip_status()`);
  - the driver must be authorised to use the vehicle at the assignment time (`validate_driver_vehicle()`);
  - no reassignment of an assigned trip and no changes to the participants of a completed trip (`protect_trip_participants()`);
  - `driver_id` and `vehicle_id` are either both set or both null; status, assignment and timestamps must be coherent (`chk_trip_status_timestamps`, `chk_trip_assignment_timestamp`).
- **Concurrent acceptance of the same trip (Section 2.1).** The "Trip #451" requirement is implemented by `assign_trip()`, a conditional update that assigns a trip only if it is still `REQUESTED` and unassigned and returns whether the assignment succeeded (Sections 8.2.1 and 9.2.1, operation W2).
- **MongoDB validation extended** beyond the required fields of Section 3.2: valid GeoJSON coordinates, and coherence between notification status, creation timestamp and read timestamp (Section 8.3.1).
- **Notifications** confirmed as a MongoDB collection (Section 2.2 listed them only as a possibility; Section 2.4 did not include them).

## A.2 Backup Policy (Section 5)

- The prototype strategy of Sections 5.2 and 5.2 was executed, restored into separate databases and validated with 30 automatic checks (Section 12.4).
- The recovery objectives of Section 5.2 are now compared with measured values: the prototype meets the RTO (1.8 s and 5.3 s of restore and validation) but not the RPO (up to 24 hours with daily logical backups). The gap was also demonstrated in the recovery drill (Sections 12.6 and 13.6).
- New decisions not present in Iteration 1: backup order across the two DBMSs (Section 12.3), SHA-256 integrity check of every backup file before restore, and a read-only backup account (Section 12.2).

## A.3 Scalability Plan (Section 6)

Section 6 planned workload measurements for Iteration 2. Section 9 provides them for the current data volume:

- effect of indexes on the main reads (PostgreSQL 13–83× less server execution time for P1 and P3; MongoDB 20–55× faster lookups);
- write overhead of indexes (+19% in PostgreSQL, +47–76% in MongoDB). This confirms that `driver_locations`, identified in Section 6 as the largest source of growth and writes, is also the most expensive collection to index;
- storage cost of indexes and evaluation of server settings, including the observation that parallel query and JIT bring no benefit at this size.

## A.4 Deployment Analysis and Scalability Plan (Sections 4 and 6) – Response to Feedback

The Iteration 1 feedback on Sections 4 and 6 is answered in **Appendix B**:

- the architecture diagram was redrawn as three separate figures: target cloud architecture, comparable on-premises architecture and implemented prototype (B.1);
- three explicit load scenarios replace the relative workload description, and the expected reads and writes per second are derived from them (B.2);
- data growth is estimated from the measured size per record, and its effect on memory and recovery time is shown (B.3);
- on-premises and cloud are compared for the same availability target and load, with cost estimates and availability figures (B.4);
- each scaling action now has a metric, a threshold, an order of application and a stated limitation (B.5).

## A.5 Deployment and Security Requirements (Section 4)

The security requirements of Section 4 were implemented in the prototype (least privilege, separate administrative and application accounts, no credentials in the repository, no public database access), except encrypted connections, which are documented as a limitation (Section 10.6).

## A.6 Iteration 1 Report Items

**[TO CONFIRM before submission]** The Iteration 1 report did not include the confirmation of teaching staff access or a reference to the `iteration1` tag (Section 7 of the Iteration 1 requirements). Both are now given in Section 15.2.

<<<<<<< HEAD
## A.6 Feedback Received on Iteration 1

O diagrama de arquitetura e a comparação entre as opções on-premises e cloud podem ser mais claros. A fundamentação da opção escolhida pode beneficiar de estimativas de custos e métricas para cenários comparáveis de disponibilidade e carga.

A relação entre as cargas previstas, o crescimento e as estratégias de escala pode ser mais concreta. Os limiares de atuação, as limitações e os compromissos de cada opção podem ser explicitados com maior clareza. A documentação da entrega pode tornar mais explícitos o endereço e o acesso ao repositório, a tag de entrega e a correspondência entre a documentação editável, o PDF e o ZIP. As contribuições e a declaração de utilização de IA também podem ficar mais claras.
=======
# Appendix B. Response to the Iteration 1 Feedback (Deployment and Scalability)

<div class="keybox"><div class="keytitle">Summary</div><ul><li>Three new diagrams: target cloud, comparable on-premises and implemented prototype.</li><li>For the same load and ≥ 99.9% availability, cloud costs about half of on-premises and has no initial investment.</li><li>Data growth of <code>driver_locations</code>, not write rate, is the first limit: a 7-day retention is the first scaling action.</li><li>Every scaling action now has a metric, a threshold and a stated limitation.</li></ul></div>

This appendix answers the two points of the Iteration 1 feedback. Sections 4 and 6 are kept as a summary of what was submitted; the content below is the revised reference design. Figures are generated from Graphviz sources in `docs/iteration2/diagrams/`.

## B.1 Deployment: Clearer Diagrams and On-Premises vs Cloud Comparison

*Feedback: the diagram and the comparison could be clearer; the choice should be supported by cost estimates and metrics for comparable availability and load.*

The single Iteration 1 diagram was replaced by three figures, each with one purpose. Sources: `docs/iteration2/diagrams/*.dot`.

![Figure B.1 – Target cloud architecture (Azure, West Europe; backups copied to North Europe)](diagrams/target-cloud-architecture-v2.png)

**Figure B.1 – Target.** Clients reach the platform only through Azure Front Door with a firewall. Stateless Django replicas run in Azure Container Apps across availability zones (2 to 10 replicas). Both databases sit in a private subnet without public addresses. PostgreSQL Flexible Server has a synchronous standby in another zone for automatic failover, and an optional asynchronous read replica for reports. The MongoDB data uses Azure DocumentDB (formerly Cosmos DB for MongoDB vCore) with high availability. Key Vault, Azure Monitor and managed point-in-time backups are shared services; backups are copied to the paired region.

![Figure B.2 – Comparable on-premises architecture](diagrams/onprem-equivalent-architecture.png)

**Figure B.2 – On-premises equivalent.** The same protection level built by the team: redundant load balancers, two application servers, PostgreSQL with a synchronous standby (Patroni), a three-node MongoDB replica set, monitoring, a backup server and an off-site copy.

![Figure B.3 – Prototype as implemented](diagrams/prototype-as-implemented.png)

**Figure B.3 – Implemented prototype** (Section 7.1).

**Comparison basis.** Both options serve the same load (scenario S2 in B.2: 3,000 drivers online at peak, 40,000 trips per day) with at least **99.9%** monthly availability, and both survive the loss of one server.

| Criterion | Cloud (Figure B.1) | On-premises (Figure B.2) |
|----------------------------|-----------------------------------------------|---------------------------------------------|
| Availability | Composite SLA ≈ **99.93%** (≈ 6 h/year): Container Apps 99.95% × PostgreSQL zone-redundant HA 99.99% × DocumentDB 99.99% (conservative) | No contractual SLA; depends on the team. One site is exposed to site-level power or network failure |
| Failures covered | Server, rack, availability zone | Server only; a second site doubles the hardware |
| Initial investment | None | ≈ 80,000 € (7 servers, network, backup server, rack) |
| Monthly infrastructure cost | ≈ 1,640–1,950 USD pay-as-you-go; ≈ 1,250–1,450 with 1-year reserved databases | ≈ 2,200 € (hardware over 5 years ≈ 1,330 + colocation ≈ 600 + support ≈ 250) |
| Administration effort (45 k€/year per admin) | ≈ 0.2 FTE ≈ 750 €/month | ≈ 0.5 FTE ≈ 1,900 €/month |
| **Total per month (order of magnitude)** | **≈ 2,000–2,700** | **≈ 4,100** |
| Time to add capacity | Minutes to hours | Weeks (purchase and installation) |
| Peaks (S3) | Application scales automatically; databases pre-scaled before known events | Hardware sized for the peak all year |
| Control and lock-in | EU region chosen; DocumentDB is MongoDB-compatible, not MongoDB | Full control, no lock-in |

**Cloud cost detail for S2 (USD/month, list prices end of 2026).** PostgreSQL D4ds_v5 (4 vCores, 16 GiB) with zone-redundant HA, billed twice, at about 0.106 USD per vCore-hour in West Europe: ≈ 620; storage 256 GiB × 2: ≈ 60; DocumentDB M40 with HA (2 × ≈ 201): ≈ 400, plus storage ≈ 60; Container Apps, 4 replicas of 1 vCPU / 2 GiB: ≈ 300; Front Door, Key Vault, monitoring and backup storage (assumption): ≈ 200. An optional read replica adds ≈ 310 when its threshold is reached. USD and EUR are treated as roughly equal.

**Decision.** For this load, the cloud option costs about half, needs no investment and also protects against a zone failure. On-premises hardware would be mostly idle: PostgreSQL grows only 2–12 GiB per year (B.2). On-premises would make sense with a large and stable load, an existing data centre and staff, or a legal requirement for hardware control. The decision should be reviewed if cloud spending exceeds about 8,000–10,000 USD per month with stable usage. **These figures are estimates** based on public prices and stated assumptions; they exclude taxes, data transfer and support plans.

## B.2 Scalability: Load, Growth and Thresholds

*Feedback: the link between expected load, growth and scaling should be more concrete; thresholds, limitations and trade-offs should be explicit.*

**Load scenarios.** Volumes are assumptions; ratios are measured (5.36 events and 1.84 notifications per trip, about 7 PostgreSQL writes per trip; GPS update every 5 s).

| | S1 Launch (Porto, year 1) | S2 Growth (national) | S3 Peak event (2–3 h) |
|---|---:|---:|---:|
| Drivers online at peak | 600 | 3,000 | 6,000 |
| Trips per day / peak hour | 8,000 / 960 | 40,000 / 4,800 | — / 12,000 |
| MongoDB GPS writes/s | 120 | 600 | 1,200 |
| MongoDB event + notification writes/s | 2 | 10 | 24 |
| PostgreSQL writes/s | 2 | 9 | 23 |
| PostgreSQL reads/s (active trip screens) | 80 | 400 | 1,000 |

**Write rate is not the first limit.** In the prototype one client inserted about 32,000 location documents per second with all indexes (Section 9.4.4). S3 needs about 4% of that.

**Growth is the first limit.** Measured size: ≈ 96 B per location document on disk (≈ 58 B of indexes) and ≈ 845 B per trip in PostgreSQL.

| | S1 | S2 |
|---|---:|---:|
| `driver_locations` per day | 3.2 M docs, 0.29 GiB | 15.6 M docs, 1.39 GiB |
| `driver_locations` per year without retention | ≈ 106 GiB | ≈ 509 GiB |
| Location indexes, 7-day / 30-day window | 1.2 / 5.2 GiB | 5.9 / 25 GiB |
| PostgreSQL per year | ≈ 2.3 GiB | ≈ 11.5 GiB |

Two consequences. (1) **Retention is the first scaling action for MongoDB**: with a 7-day TTL on `driver_locations`, the hot indexes fit in a 16 GiB node even at S2; older positions are archived monthly to object storage. (2) **Recovery time also depends on it**: at the measured restore rate (≈ 21 MiB/s), one year of S2 locations (≈ 820 GiB logical) would take about 11 h, far above the 2 h RTO; a 30-day window takes about 55 min. PostgreSQL restores in minutes even after years.

**Thresholds and actions** (sustained values, e.g. 30 min; cheaper steps first):

| Component | Metric → threshold | Action | Limitation / trade-off |
|--------|------------------------------------|------------------------------------|-----------------------------------------|
| Django | > 50 concurrent requests or CPU > 70% per replica | Add replica (automatic, 2–10) | More DB connections; above 80% of `max_connections`, use PgBouncer pooling |
| PostgreSQL | p95 of `assign_trip()` or payment > 50 ms | Check plans; add indexes | +19% insert cost per index set (measured) |
| PostgreSQL | CPU > 70% after indexing | Next tier (D2 → D4 → D8) | Short failover; cost doubles per step |
| PostgreSQL | Reports > 30% of primary CPU | Async read replica for history and reports | Replication lag (alert > 5 s); assignment and payment stay on the primary |
| PostgreSQL | `trip` > 50 M rows (≈ 3–4 years at S2) | Monthly range partitioning, archive old partitions | Keys must include the partition column |
| PostgreSQL | Storage > 80% | Grow storage | Cannot shrink |
| MongoDB | Always | TTL 7 days on locations | Old positions only in the archive |
| MongoDB | Hot index size > 50% of RAM, or CPU > 70% | Next tier (M30 → M40 → M50) | Cost doubles per step |
| MongoDB | Writes > 60% of load-tested capacity, or > 1 tier step needed | Shard `driver_locations` (hashed `driver_id`), later `trip_events` (hashed `trip_id`) | Hard to undo; M3 (nearby drivers) becomes a query to all shards |

**Elasticity.** Only the application tier scales automatically. Database tiers are changed in a planned way: one step up before known peaks (New Year's Eve, concerts) and back the next day. Sharding and partitioning are one-way decisions, used only when the cheaper steps no longer keep the metrics below their thresholds.

**Expected position.** S1: PostgreSQL D2ds_v5 + HA, DocumentDB M30 + HA, 2 replicas. S2: D4ds_v5 + HA, M40 + HA, 2–6 replicas. S3: both databases one tier up for the event, up to 10 replicas.

**What is measured and what is assumed.** Record sizes, index costs, write overhead and restore rates are measured. Scenarios, prices and thresholds are assumptions or design decisions. No concurrent load test was done, so the thresholds should be confirmed with one before production.

**Sources (accessed December 2026).** Azure PostgreSQL HA and SLA: <https://learn.microsoft.com/en-us/azure/postgresql/high-availability/concepts-high-availability>; Container Apps SLA: <https://www.azure.cn/en-us/support/sla/container-apps/v1_0/>; Container Apps billing: <https://learn.microsoft.com/azure/container-apps/billing>; DocumentDB pricing and HA: <https://azure.microsoft.com/pricing/details/document-db/>; DocumentDB compute guidance (70% CPU): <https://learn.microsoft.com/en-us/azure/cosmos-db/mongodb/vcore/compute-storage>; PostgreSQL vCore price in West Europe: <https://learn.microsoft.com/en-us/answers/questions/6098598/azure-database-for-postgresql-flexible-server-new>; storage and HA billing example: <https://datapace.ai/blog/azure-database-for-postgresql-pricing>; reserved vs on-demand: <https://www.bytebase.com/dbcost/azure-flexible-server-pricing/>; DocumentDB tier prices: <https://azurelessons.com/azure-documentdb-price/>; server list price (Dell R660xs, Ireland): <https://www.dell.com/en-ie/shop/servers-storage-and-networking/poweredge-r660xs-rack-server/spd/poweredge-r660xs/per660xs4a>.

>>>>>>> 6dd0e28025975b0f71f069aa631c586356931740
