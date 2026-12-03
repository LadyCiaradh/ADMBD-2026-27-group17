# Schema Implementation and Data Seeding

**ADMBD 2026/2027 – Group 17**

**Ride-Hailing Platform (TVDE) – Iteration 2**

## 1. Implementation Environment

The database implementation was developed using a containerized environment based on Docker Desktop and Docker Compose.

The prototype consists of two independent database management systems:

- PostgreSQL 17, responsible for authoritative transactional and relational data.
- MongoDB 8.0, responsible for operational and document-oriented data.

Both database services were configured with persistent Docker volumes and locally exposed network ports.

Database credentials are managed through environment variables stored in a local `.env` file. An `.env.example` file is provided to support reproducibility without exposing sensitive credentials.

The development environment includes Python, Visual Studio Code, Git, Faker, Psycopg, PyMongo and python-dotenv.

The project uses GitHub for version control, documentation and collaboration between group members.

## 2. PostgreSQL Schema Implementation

### 2.1 Final Relational Model

The PostgreSQL relational model was implemented according to the conceptual model defined during Iteration 1.

The database acts as the authoritative source for the core transactional entities of the TVDE platform.

The schema contains seven relational tables:

- passenger
- driver
- vehicle
- driver_vehicle
- trip
- payment
- rating

The schema implementation is available in:

`database/postgresql/01_schema.sql`

### 2.2 Tables and Relationships

The passenger table stores passenger profiles, contact information and account status.

The driver table stores driver profiles, contact information, driving licence details and authorization status.

The vehicle table stores vehicle registration information, manufacturer, model, manufacturing year and passenger capacity.

The driver_vehicle table implements the many-to-many relationship between drivers and vehicles, including the validity period of each association.

The trip table represents the central transactional entity of the platform and maintains the authoritative trip status, participants, geographic coordinates, timestamps and prices.

The payment table stores the payment information associated with completed trips in the generated dataset.

The rating table stores passenger and driver feedback associated with completed trips.

### 2.3 Primary and Foreign Keys

Each relational table contains a primary key based on a BIGINT identity column.

Seven foreign-key relationships were implemented to enforce referential integrity between the relational entities.

The implemented relationships include:

| Parent Entity | Child Entity | Cardinality |
|---|---|---|
| Passenger | Trip | 1:N |
| Driver | Trip | 1:N |
| Vehicle | Trip | 1:N |
| Driver | DriverVehicle | 1:N |
| Vehicle | DriverVehicle | 1:N |
| Trip | Payment | 1:0..1 |
| Trip | Rating | 1:0..2 |

The driver_vehicle associative table supports the many-to-many relationship between drivers and vehicles.

### 2.4 Integrity Constraints

The relational model implements multiple database integrity mechanisms:

- Primary-key constraints.
- Foreign-key constraints.
- NOT NULL constraints.
- UNIQUE constraints.
- Composite UNIQUE constraints.
- CHECK constraints.
- Default values.
- Geographic coordinate boundaries.
- Temporal consistency constraints.

These mechanisms restrict invalid data insertion and preserve the integrity of transactional records.

### 2.5 Triggers and Business Rules

Additional business rules were implemented in:

`database/postgresql/02_constraints.sql`

The implementation includes six PostgreSQL functions, six triggers and two additional CHECK constraints.

The implemented functions support:

- Automatic modification timestamp updates.
- Rating eligibility validation.
- Driver-vehicle authorization validation.
- Trip lifecycle transition validation.
- Protection of existing trip participants and ratings.
- Transactional trip assignment.

The assign_trip function performs an atomic conditional update to prevent repeated assignment of the same trip.

The proposed cancellation policy allows trip cancellation before the trip starts.

Direct reassignment of an already assigned trip is not permitted by the current prototype.

Historical completed trips may be inserted directly during synthetic data generation, while subsequent status updates must respect the defined lifecycle.

## 3. MongoDB Schema Implementation

### 3.1 Final Document Model

MongoDB was implemented as the operational database of the TVDE platform.

Three collections were created:

- driver_locations
- trip_events
- notifications

The collection schemas are implemented in:

`database/mongodb/01_collections.js`

Additional validation rules are implemented in:

`database/mongodb/02_validation.js`

### 3.2 Driver Locations

The driver_locations collection stores historical observations of driver locations and operational availability.

Each document contains a reference to a PostgreSQL driver identifier, a GeoJSON Point, an availability state and a timestamp.

The supported availability states are AVAILABLE, BUSY and OFFLINE.

Geographic coordinates are stored using the GeoJSON longitude-latitude convention.

### 3.3 Trip Events

The trip_events collection stores operational events derived from trips maintained in PostgreSQL.

Each event contains a trip identifier, event type and timestamp. Optional location information and flexible metadata are also supported.

Events are generated according to the authoritative trip state and available timestamps in PostgreSQL.

MongoDB does not replace PostgreSQL as the authoritative source of trip status.

### 3.4 Notifications

The notifications collection stores messages associated with passengers and drivers.

Each notification contains a recipient type, recipient identifier, notification type, message, status and creation timestamp.

An optional trip identifier and read timestamp are supported.

Notifications are generated using existing PostgreSQL trip participants.

### 3.5 Document Validation

MongoDB collection validation was implemented using JSON Schema and additional expression-based rules.

The implemented validation mechanisms include:

- Mandatory document attributes.
- BSON data type restrictions.
- Enumeration constraints.
- Geographic coordinate boundaries.
- GeoJSON structure validation.
- Notification status consistency.
- Temporal consistency between creation and read timestamps.

Strict validation and error-based rejection are used to prevent invalid document insertions and updates.

## 4. Cross-Database Data Integrity

The TVDE platform implements a polyglot persistence architecture in which PostgreSQL and MongoDB have distinct data ownership responsibilities.

MongoDB documents reference PostgreSQL entities through their identifiers.

The cross-database references include:

| MongoDB Reference | PostgreSQL Entity |
|---|---|
| driver_locations.driver_id | Driver |
| trip_events.trip_id | Trip |
| notifications.recipient_id | Passenger or Driver |
| notifications.related_trip_id | Trip |

Native foreign-key constraints cannot be established between the two independent database management systems.

Consequently, cross-database consistency is maintained during the data generation process and verified through application-level validation.

The validation script also checks that notification recipients correspond to the appropriate participants of their associated trips.

These mechanisms demonstrate consistency of the generated dataset but do not constitute distributed transactional guarantees.

## 5. Synthetic Data Generation

### 5.1 Data Generation Tools

Synthetic data generation was implemented using Python.

The following libraries were used:

- Faker for fictional personal information.
- Psycopg for PostgreSQL connectivity and batch insertion.
- PyMongo for MongoDB connectivity and document insertion.
- python-dotenv for environment configuration.

The data generation scripts are:

- scripts/seed_config.py
- scripts/seed_postgresql.py
- scripts/seed_mongodb.py
- scripts/seed_all.py

### 5.2 Reproducibility and Random Seed

The generation process uses a fixed random seed of 42 for PostgreSQL and a derived seed of 43 for MongoDB.

Faker is configured using the pt_PT locale.

A fixed reference date of November 1, 2026, at 00:00 UTC is used for synthetic temporal data generation.

These configurations improve reproducibility and reduce variations between equivalent dataset generation runs.

Reproducibility depends on maintaining equivalent library versions, configuration, generation code and initial database conditions.

Automatically generated database identifiers may differ between installations.

### 5.3 Dataset Volume

Three dataset profiles were implemented to support different testing requirements:

| Profile | PostgreSQL Trips | MongoDB Driver Locations |
|---|---:|---:|
| Minimum | 10,000 | 40,000 |
| Recommended | 50,000 | 200,000 |
| Extended | 250,000 | 1,000,000 |

The implemented dataset profile used for the current evaluation was:

[INSERT ACTUAL PROFILE]

The numbers of payments, ratings, trip events and notifications are derived from the generated trips.

This approach preserves consistency between the transactional and operational datasets.

### 5.4 Data Distribution

The generated dataset includes multiple trip lifecycle states, payment methods, payment statuses, passenger account states, geographic locations and rating values.

The proposed trip status distribution was adjusted according to the number of available drivers and vehicles.

This adjustment prevents simultaneous incompatible active trip assignments.

Completed historical trips for the same driver are generated on separate days.

Driver location availability is derived from trip assignment periods whenever applicable.

The geographic data represents synthetic urban observations and interpolated positions rather than actual road network trajectories.

The generated distributions are intended for academic database testing and do not represent empirical statistics from commercial TVDE services.

### 5.5 Seeding Execution Procedure

The relational database is populated before MongoDB because the operational documents depend on PostgreSQL identifiers.

The complete generation process can be executed using:

    python scripts/seed_all.py --profile minimum

Alternative dataset profiles may be selected using the corresponding command-line argument.

Both generation scripts check for existing data before beginning insertion to prevent accidental duplication.

PostgreSQL data insertion is executed within a database transaction.

MongoDB documents are inserted in batches. The standalone MongoDB configuration does not provide a single multidocument transaction covering the complete seeding process.

## 6. Data Validation

### 6.1 PostgreSQL Integrity Tests

Initial PostgreSQL integrity testing was performed to verify trip lifecycle transitions, driver-vehicle authorization, rating eligibility, duplicate rating prevention and transaction rollback.

The initial test results were:

- Tests executed: 10.
- Tests passed: 10.
- Tests failed: 0.

Additional negative tests were implemented to verify:

- Duplicate email rejection.
- Foreign-key violations.
- Invalid rating scores.
- Negative vehicle capacity.
- Duplicate payments.
- Ratings associated with non-completed trips.
- Negative trip prices.
- Inconsistent trip timestamps.

Additional negative test results:

[INSERT ACTUAL RESULTS FROM EVIDENCE 30]

### 6.2 MongoDB Validation Tests

Initial MongoDB integrity tests were performed to validate mandatory attributes, BSON data types, enumeration values, geographic boundaries and notification consistency.

The initial test results were:

- Tests executed: 15.
- Tests passed: 15.
- Tests failed: 0.

Additional negative tests were implemented for missing driver identifiers, invalid availability values, missing trip identifiers and missing notification recipients.

Additional negative test results:

[INSERT ACTUAL RESULTS FROM EVIDENCE 31]

### 6.3 Cross-Database Consistency Tests

Cross-database validation was implemented in:

`scripts/validate_data.py`

The validation process verifies:

- Existing PostgreSQL driver references.
- Existing PostgreSQL trip references.
- Valid notification recipients.
- Correct trip participants.
- Expected trip events.
- Event timestamp consistency.
- Missing and duplicate generated events.
- Notification timestamp consistency.
- Missing and duplicate generated notifications.

A negative cross-database test was implemented by inserting a structurally valid MongoDB document containing a non-existent PostgreSQL driver identifier.

The purpose of this test is to demonstrate that cross-database inconsistencies can be detected through application-level validation.

The temporary document is removed after test execution.

Validation results:

[INSERT ACTUAL RESULTS FROM EVIDENCE 32 AND 33]

## 7. Database Statistics

### 7.1 Record Counts

Database record counts were obtained directly from the PostgreSQL and MongoDB servers.

PostgreSQL counts were obtained using SQL COUNT queries.

MongoDB document counts were obtained using countDocuments operations.

The collected statistics were compared against the expected values of the selected dataset profile.

[INSERT ACTUAL RECORD COUNT TABLE]

### 7.2 Database and Collection Sizes

PostgreSQL storage measurements were collected using:

- pg_database_size.
- pg_table_size.
- pg_indexes_size.
- pg_total_relation_size.

MongoDB storage measurements include:

- Logical document size.
- Allocated collection storage.
- Index storage.
- Total allocated storage.

The automated statistics collection process is implemented in:

`scripts/database_stats.py`

The script generates TXT, CSV, JSON and Markdown evidence files.

All size measurements are presented in MiB.

[INSERT TABLE FROM 43_database_statistics.md]

These measurements establish a baseline for subsequent performance optimization, indexing, backup and recovery experiments.

## 8. Changes from Iteration 1

The implementation maintained the seven relational entities and three operational collections originally proposed.

The following implementation details were introduced or refined during Iteration 2:

- Physical PostgreSQL table definitions.
- Explicit primary and foreign keys.
- Additional temporal integrity constraints.
- Database triggers and transactional assignment logic.
- MongoDB JSON Schema validation.
- Geographic coordinate validation.
- Notification timestamp validation.
- Reproducible synthetic data generation.
- Dataset profiles for different workload volumes.
- Automated cross-database consistency validation.
- Automated database statistics collection.

The main database ownership responsibilities remain consistent with the architecture proposed during Iteration 1.

## 9. Limitations and Conclusions

The implemented prototype provides a relational and document-oriented persistence architecture for the TVDE platform.

The PostgreSQL schema supports the transactional entities and their integrity constraints, while MongoDB provides flexible storage for operational data.

The synthetic data generation process creates related transactional and operational records, supporting subsequent database administration experiments.

The current implementation has several limitations.

The MongoDB deployment is a standalone instance. Cross-database referential integrity is validated by application-level logic rather than native foreign keys or distributed transactions.

The generated geographic observations are synthetic and do not represent actual vehicle trajectories.

Trip cancellation and reassignment policies are simplified for the prototype.

The validation process should be executed against a stable dataset without concurrent modifications.

The repeated trip assignment test does not, by itself, demonstrate simultaneous assignment attempts from independent database sessions.

Further concurrency, performance, security, availability, backup and recovery experiments complement the schema and data generation implementation.

The resulting database environment provides the foundation for the remaining database administration activities of Iteration 2.