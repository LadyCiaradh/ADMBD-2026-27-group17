# Ride-Hailing Platform (TVDE)

## Final Report — Iterations 1 and 2

- **Course:** Database Administration (ADMBD), 2026/2027
- **Group:** 17
- **Repository:** [https://github.com/LadyCiaradh/ADMBD-2026-27-group17](https://github.com/LadyCiaradh/ADMBD-2026-27-group17)
- **Submitted version:** Git tag `iteration2`

| Student number | Name |
|---|---|
| 1221715 | Jorge Cruz |
| 1131504 | Joana Soares |
| 1201806 | João Veríssimo |
| 1250522 | João Fonseca |
| 1211622 | Rafael Fonseca |

## How This Report Is Organised

This report consolidates both iterations of the project.

- **Sections 1–6** contain the Iteration 1 specification and planning (submitted under the tag `iteration1`). They describe the **proposed** design. They are kept as submitted, so that the proposed design remains distinguishable from what was implemented.
- **Section 7** connects the two iterations: the environment actually used, which data and operations belong to each DBMS, the dataset profiles, the changes from Iteration 1 and a status table that separates implemented and tested features from proposed ones.
- **Sections 8–13** contain the Iteration 2 implementation, tests and evidence. They correspond to Parts 1–6 of the Iteration 2 requirements (Part *n* is Section *n* + 7).
- **Section 14** declares the use of Generative AI in both iterations.
- **Section 15** contains the repository information, member contributions and the group self-evaluation.
- **Appendix A** details the improvements to the Iteration 1 components made during Iteration 2.
- **Appendix B** answers the Iteration 1 feedback on deployment and scalability: new architecture diagrams, an on-premises vs cloud comparison for the same availability and load, cost estimates, load scenarios, data growth, and scaling thresholds.

## Requirements Traceability

| Requirement | Report section | Main artefacts in the repository |
|---|---|---|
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
| Changes from Iteration 1 and their justification | 7.4, 8.8, 10.10, 12.2 | — |
| Proposed vs implemented and tested features | 7.5 | — |
| Part 1 – Schema implementation and data seeding | 8 | `database/postgresql/01_schema.sql`, `02_constraints.sql`, `04_negative_tests.sql`; `database/mongodb/01_collections.js`, `02_validation.js`, `03_negative_tests.js`; `scripts/seed_config.py`, `seed_postgresql.py`, `seed_mongodb.py`, `seed_all.py`, `validate_data.py`, `database_stats.py`; `evidence/schema_and_seeding/` |
| Part 2 – Query testing and server tuning | 9 | `database/postgresql/05_operations.sql`, `06_indexes.sql`, `07_drop_indexes.sql`; `database/mongodb/04_operations.js`, `05_indexes.js`, `06_drop_indexes.js`; `scripts/benchmark.py`; `evidence/query_tuning/` |
| Part 3 – Security and access management | 10 | `database/postgresql/08_security_roles.sql`; `config/postgresql/pg_hba.conf`, `pg_ident.conf`; `scripts/security_setup.py`, `security_tests.py`; `.env.example`; `evidence/security/` |
| Part 4 – Logging and auditing | 11 | `docker-compose.yml`; `database/postgresql/09_logging_audit.sql`; `database/mongodb/07_logging_audit.js`; `scripts/logging_audit.py`; `evidence/logging_auditing/` |
| Part 5 – Backup and recovery | 12 | `scripts/backup_restore.py`; `evidence/backup_recovery/` |
| Part 6 – Incident response and data recovery plan | 13 | `scripts/recovery_drill.py`; `evidence/incident_response/` |
| Part 7 – README, execution instructions, repository, tag | 15.2 | `README.md`, `instructions.md` |
| Use of Generative AI | 14 | — |
| Member contributions and group self-evaluation | 15.3, 15.4 | — |
| Improvements to Iteration 1 | Appendix A | — |
| Response to Iteration 1 feedback (architecture diagram, on-premises vs cloud with costs and metrics, load–growth–scaling link, thresholds and trade-offs) | Appendix B | `docs/iteration2/diagrams/` (Figures B.1–B.3 and their Graphviz sources) |

# 1. Project Description and Requirements

## 1.1 Application Domain
This system is Ride-Hailing Platform which is designed for transportation of individual passenger, and it is based on the operational model of TVDE (Transport in an Uncharacterized Vehicle from an Electronic Platform) services.
The platform creates digital environment, which allows to connect passengers, who need transportation services, with drivers and their vehicles.

Passengers may request the trips with the specified pickup point and destination, while drivers may accept such requests.
The trip is going through its life cycle which includes request and assignment of a driver, passenger pickup, execution of the trip, its end and payment. Within this process, the platform should deal with transactional information and information generated continuously during the service.

Therefore, this system contains both stable information with high structure (passenger accounts, drivers, vehicles, trips and payments) and dynamic information (availability of drivers, geolocation of passengers, events generated during the trip).
The application will be developed with Django framework as a main application framework. Polyglot persistence approach will be used in order to develop the database architecture. It means that various database technologies may be used depending on the type of the data.

## 1.2 Motivation
A ride-hailing service is a pertinent case study with respect to the administration of databases because it involves the concomitant management of transactional, spatial and high frequency data.

The core processes of business operations, which include user registration, vehicle registration, creation of trips, allocation of drivers, payment registration and rating submissions, entail consistency and data integrity. However, at the same time, the system should process volatile data including the availability and location of drivers and events during the course of a trip.
The coexistence of these different aspects of the data make it a particularly appropriate setting to examine a polyglot persistence architecture that uses relational and non-relational databases as per the needs.

The system also allows one to examine the issue of indexing, concurrent access, transactions, scalability, database growth, backups and recovery, availability and scaling.

For all these reasons, the domain of ride-hailing services offers enough complexity to examine database design and administration issues without being too complex for implementation in a prototype.

## 1.3 System Scope
The project concentrates on database and backend systems which are necessary to implement the primary life cycle for ride hailing system.

The prototype will cover:
- passenger management;
- driver management;
- vehicle management;
- driver availability;
- trip requests;
- driver assignment;
- trip lifecycle management;
- driver location information;
- payments;
- passenger and driver ratings;
- notifications;
- trip history;
- administrative operations.

Real payment gateway interface, route optimization, dynamic pricing algorithm, identity verification services, mobile applications and maps provided by third-party applications do not belong to the first iteration of the prototype.
If required, they can be implemented in simulated form to have corresponding database operations performed and tested.

## 1.4 Main Actors
### Passenger
The passenger can:

- manage their account and profile;
- request a trip;
- define pickup and destination locations;
- cancel a trip when permitted;
- follow the current state of a trip;
- consult previous trips;
- consult payment information;
- rate a driver after a completed trip;
- receive notifications related to the requested service.

### Driver
The driver can:

- manage their profile;
- associate or use an authorized vehicle;
- change their availability status;
- update their current location;
- receive trip requests;
- accept or reject eligible requests;
- update the state of an assigned trip;
- consult completed trips;
- rate passengers;
- receive operational notifications.

### Administrator
The administrator can:

- manage passenger and driver accounts;
- manage registered vehicles;
- activate or suspend accounts when required;
- inspect trips and their current states;
- inspect payment records;
- access operational information required for platform management;
- investigate inconsistent or failed operations.

### Support Operator
The operator can:

- search for users and trips;
- inspect the lifecycle and relevant events of a trip;
- inspect payment status;
- consult relevant operational records;
- register or follow incidents associated with a trip.

## 1.5 Use Cases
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

### Trip Lifecycle

A trip is expected to progress through a controlled set of states:

`REQUESTED → DRIVER_ASSIGNED → DRIVER_ARRIVING → IN_PROGRESS → COMPLETED`

A trip may transition to `CANCELLED` from an eligible state according to the business rules of the platform.

The trip state is considered critical business data. Invalid state transitions must therefore be prevented by the application and, whenever appropriate, reinforced through database constraints or transactional operations.

## 1.6 Functional Requirements

| ID | Requirement |
|---|---|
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

## 1.7 Data Requirements
The platform must manage data with different consistency, persistence, access and scalability characteristics.

### Core Transactional Data
The system must persist structured information concerning:
- passengers;
- drivers;
- vehicles;
- driver–vehicle associations;
- trips;
- trip participants;
- trip status;
- pickup and destination information;
- trip timestamps;
- prices;
- payments;
- ratings.

This information represents the core business state of the platform.
Relationships between these records must remain consistent and the system must preserve referential integrity.

### Operational Data
The platform needs to handle operation data that will be produced at a much higher rate than the majority of transactional business information.

This includes:

- driver location updates;
- driver availability information;
- trip lifecycle events;
- notification data;
- operational metadata associated with active trips.

This data can be created frequently and may not necessarily need the same relational model that transactional information does.

### Identifiers
Every single business organization has to have unique identifier numbers. The identifier should be able to remain constant regardless of changing parameters like name, email, and car license plate.

The connection between two transactional entities has to be captured using unique identifiers.

## 1.8 Typical Database Operations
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

The expected operations are shown to have two very distinct load profiles.

Transaction operations have fewer writes than location or event information but need strong consistency assurances. Creating a trip, associating a driver with it, concluding a trip and recording payment for the same are some examples of operations which would cause changes in the business state of the platform through partial or inconsistent update of information.

Operations will consist of many more writes. In particular, active drivers can send location information again and again whereas active trips can send operational events continuously.

Read load is also expected to be important. Active trips and available drivers need to be fetched frequently. Current trip information and historical information needs to be made available frequently to users.

## 1.9 Expected Workloads

### Normal Operation
For the platform to work under standard circumstances, it should consist of many more registered users than simultaneous users.

The database is made up of profile reading, trip request, active trip update, location update and notification queries.

### High Demand
In times when there is high demand for transportation, the number of passengers making requests and drivers posting their location may significantly grow.

This produces simultaneous growth in:

- trip creation operations;
- searches for available drivers;
- driver assignment operations;
- location writes;
- active trip reads;
- trip event writes;
- notifications.

The database design should be prepared to account for the non-constant load and allow scaling of the parts of the system affected by it.

## 1.10 Initial Data Classification - SQL vs NoSQL
| Data | Initial classification | Main reason |
|---|---|---|
| Passenger | Relational | Structured/core business data |
| Driver | Relational | Structured/core business data |
| Vehicle | Relational | Integrity and relationships |
| Trip | Relational | Transactional consistency |
| Payment | Relational | Transactional consistency |
| Rating | Relational | Relationship with completed trip |
| Driver location | NoSQL candidate | Frequent updates/geospatial data |
| Trip events | NoSQL candidate | High write volume/flexible event structure |
| Notifications | NoSQL candidate | Flexible operational data |

# 2. Selection of Database Technologies

## 2.1 Database Requirements Derived from the Application
The requirements and workloads established for the Ride-Hailing Platform indicate the presence of two distinct groups of data having different properties with regard to persistence and access.

The first group is made up of business data associated with the functionality of the platform including data about passengers, drivers, vehicles, rides, payments and ratings. These objects have clearly defined relationships and demand data integrity, consistency and transactions.
The operations performed on this data must not result in an incomplete or inconsistent database state.

The other group of data includes the operational data being created as the system is running. The driver locations and ride events can be created very often and the structure can change as new event types and operational data become necessary. This kind of workloads is likely to demand write frequencies that far exceed the write frequencies typical of most business data.

This is why the project is using a polyglot persistence approach as opposed to forcing everything into one single storage approach. A relational DBMS will handle the transactional core of the application and a non-relational DBMS will handle some operational data.

## 2.2 Relational DBMS — PostgreSQL
PostgreSQL was selected as the relational DBMS responsible for the
transactional core of the Ride-Hailing Platform.

### 2.2.1 Role in the System
PostgreSQL will primarily manage structured business entities and their
relationships, including:

- passengers;
- drivers;
- vehicles;
- driver–vehicle associations;
- trips;
- payments;
- ratings;
- administrative business data.

These entities represent the authoritative business state of the platform
and require strong integrity guarantees.

### 2.2.2 Justification
PostgreSQL was chosen due to the relational structure of the basic data stored on the platform. A trip, for example, relates to the passenger, to the driver and the vehicle and might later relate to the payment and ratings. Keeping the relations intact is the core requirement of the system.

The relational structure helps maintain these relations via primary keys, foreign keys, unique and other integrity constraints.

The transactional support is especially critical when dealing with operations that affect multiple records related to each other. For example, accepting the trip request requires the system to check the current status of the trip, choose the driver and vehicle and update the status of the trip as one consistent operation.

In the same manner, the trip completion and recording the result data cannot leave the system in the inconsistent state even in case of failed operation.

PostgreSQL offers SQL functionality necessary to deal with the expected queries on the structured data, including joins, filters, aggregation and history queries. The examples can be fetching all the completed trips of the passenger, listing all the trips done by the driver within some period or analysing payments data.

These characteristics make a relational DBMS appropriate as the authoritative data store for the transactional component of the platform.

#### A concrete example: accepting a trip

Suppose:
Trip #451
status = REQUESTED

Driver A and Driver B receive the request at approximately the same time.
Both press Accept.

We cannot end up with:
Trip 451
Driver A -> ACCEPTED
Driver B -> ACCEPTED

A representative consistency requirement occurs when multiple drivers attempt to accept the same trip request. The platform must guarantee that a trip is not simultaneously assigned to multiple drivers. The operation therefore requires appropriate transactional and concurrency-control mechanisms.

This type of operation reinforces the decision to maintain trip assignment and the corresponding business state in the relational database.

### 2.2.3 Integration with Django
In implementing the application backend, we will use Django framework.
Consequently, the relational domain model will be modeled using Django models and migrations whereas PostgreSQL will take care of persistence and database integrity.

The ORM (Object-Relational Mapping) provided by Django framework will help us handle typical application level operations over the relational data model. Nevertheless, the management of the following database administration tasks will be done explicitly: indexes, constraints, users, privileges, backup and recovery, as well as performance analysis.

## 2.3 Non-Relational DBMS - MongoDB
MongoDB was selected as the non-relational DBMS for selected operational data generated by the platform.

### 2.3.1 Role in the System
The initial MongoDB scope includes:

- driver location updates;
- trip events;
- selected operational metadata;
- potentially notifications whose structure and lifecycle are independent from the transactional core.

MongoDB will not replace PostgreSQL as the authoritative source for core business entities such as trips or payments.

### 2.3.2 Justification
MongoDB was chosen because some of the data in the Ride-Hailing Platform is operational data which does not need to be structured in the same way as the transactional business data.

Driver location data are recorded repeatedly as long as the driver remains active. In the same way, multiple events are produced during the life cycle of a trip, and these events can be different types containing different metadata.

The document data model makes it possible for each of these documents to contain specific details about the operation without all the potential events having to be structured identically in a table.

For example, a driver-location document could contain the driver id, the geographic coordinates, availability details and a time stamp, and the trip-event document could contain the trip id, the event type, a time stamp and event-specific details.

This also allows high volume operation write operations to be separated from the relational workload which deals with trips, payments and other vital business data.

MongoDB complements PostgreSQL but does not replace it: each database technology is given the data and workload suitable to their model.

### 2.3.3 Data Ownership
The implementation of several databases creates the opportunity for the duplication of data across databases. In order to eliminate inconsistencies, there will be an official source for every category of business data.

PostgreSQL will be the official source for passengers, drivers, vehicles, trips, payments and ratings.

MongoDB data can include identifiers of these objects like `driver_id` and `trip_id`, but should not duplicate the mutable business data.

In case duplication will be done in future iterations for performance purposes, it must be clearly described.

## 2.4 Polyglot Persistence Strategy
This leads to an architecture that takes up the polyglot persistence strategy, whereby PostgreSQL and MongoDB each take a different role.

While PostgreSQL maintains the authoritative transactional state for the application, MongoDB maintains certain operational data, which is different from relational data.

The initial responsibility boundary is:

| Information | DBMS | Main Reason |
|---|---|---|
| Passengers | PostgreSQL | Structured business data |
| Drivers | PostgreSQL | Integrity and relationships |
| Vehicles | PostgreSQL | Integrity and relationships |
| Driver–Vehicle association | PostgreSQL | Referential integrity |
| Trips | PostgreSQL | Transactional consistency |
| Payments | PostgreSQL | Transactional consistency |
| Ratings | PostgreSQL | Relationship with completed trips |
| Driver location data | MongoDB | Frequent operational updates and geospatial data |
| Trip events | MongoDB | Event-oriented and potentially heterogeneous documents |
| Operational metadata | MongoDB | Flexible document structure |

The segregation is made considering the attributes of data and workload instead of merely splitting up the tables into multiple databases.

## 2.5 Alternatives Considered

### 2.5.1 MySQL
An alternative relational DBMS that was considered was MySQL. This is a mature relational DBMS that supports transactions, integrity constraints, indexing, and framework applications. Therefore, MySQL would have been able to provide all the necessary relational services of the proposed platform.

PostgreSQL was chosen for this project because it provides the relational functionality required by the proposed data model. In addition, some members of the team already had experience with this technology, which was a practical reason for choosing it over other suitable alternatives, such as MySQL. This familiarity is expected to reduce the learning effort required and facilitate database configuration, development and future maintenance.

This choice of database management system does not mean that MySQL could not be suitable for this project; on the contrary, PostgreSQL was found suitable for the architecture designed by the team.

### 2.5.2 Redis
Redis was taken into consideration for fast temporary data such as authentication sessions, caching or temporary information about the availability of drivers for some other short-lived application state.

Due to its key-value and in-memory structure along with expiration functions, Redis seems to be more suitable for data which needs to be accessed very quickly and doesn’t have to be persistent.

The project team has opted not to use Redis among the major databases for the initial architectural design, since PostgreSQL and MongoDB meet all the mandatory conditions of relational and non-relational databases accordingly, leaving the development scope manageable.

Redis can be considered as a further step if there is a need for it proven by the testing process.

### 2.5.3 Neo4j
Graph databases have been considered since they are well suited for domains where the access pattern involves more of relationships and traversal of graphs.

The use of a graph database could be justified for advanced routing analysis and/or road network relationships. But the calculation of routes and full road network modeling are not within the scope of the prototype at this point in time.

The key relationships of passengers, drivers, vehicles, trips, and payments are well captured using the relational model, but location and event data are better captured using the document model chosen.

It is for the above reasons that using a graph DBMS would involve unnecessary complexity in deployment and administration at the present.
Neo4j has thus not been considered.

## 2.6 Technology Selection Summary
Based on the requirements that have been determined for the Ride-Hailing Platform, the team decided to use PostgreSQL and MongoDB as the main databases.

PostgreSQL will provide the transactional part of the system and will hold the official state of passengers, drivers, vehicles, trips, payments and ratings.

MongoDB will provide an additional database to store selected operational information starting with driver location changes and trip events.

This will enable each database to handle a workload that matches its data model without fragmenting the core information of the application in an unnecessary manner.

MySQL was also considered as an alternative relational DBMS, while Redis and Neo4j were also considered for selected non-relational workloads.
These solutions are technically relevant, yet not necessarily required.

The architecture chosen for Iteration 1 is thus:

- **Application framework:** Django
- **Relational DBMS:** PostgreSQL
- **Non-relational DBMS:** MongoDB

# 3. Database Models Specification

## 3.1 Data Distribution Overview
Ride-Hailing Platform makes use of the polyglot persistence approach in the implementation of its data storage layer which consists of PostgreSQL and MongoDB. Each of these DBMSs manages different data depending on its consistency needs and workload.
 
PostgreSQL handles the authoritative transactional state of the platform.
It handles structured business entities with complex relationships.

MongoDB manages selected operational data created by the platform as it executes its tasks. These can be created at high frequencies and can have variable structures depending on the operational events.

The initial distribution is the following:

| Data | Database | Model |
|---|---|---|
| Passenger | PostgreSQL | Relational |
| Driver | PostgreSQL | Relational |
| Vehicle | PostgreSQL | Relational |
| Driver–Vehicle association | PostgreSQL | Relational |
| Trip | PostgreSQL | Relational |
| Payment | PostgreSQL | Relational |
| Rating | PostgreSQL | Relational |
| Driver location | MongoDB | Document |
| Trip events | MongoDB | Document |
| Notifications | MongoDB | Document |

PostgreSQL is deemed as the source of truth in regards to the business status of a trip. Although MongoDB can make use of PostgreSQL objects using their IDs, the operational document does not take precedence over the relational business document.

## 3.2 PostgreSQL Relational Model

The following diagram presents the initial relational model for the transactional component of the Ride-Hailing Platform.

![PostgreSQL Relational Model](../iteration1/diagrams/relational-model.png)

The diagram represents the main entities, identifiers, relationships and cardinalities of the PostgreSQL model.

### 3.2.1 Conceptual Model

We propose these seven relational entities:

Passenger
Driver
Vehicle
DriverVehicle
Trip
Payment
Rating

The conceptual relationships are:

```text
Passenger ───────────────< Trip >────────────── Driver
                             │                    │
                             │                    │
                             │                 DriverVehicle
                             │                    │
                             │                  Vehicle
                             │
                             ├──────── Payment
                             │
                             └────────< Rating

```


#### 3.2.1.1 Proposed ER relationships

```text
PASSENGER 1 ───────── N TRIP

DRIVER    1 ───────── N TRIP

DRIVER    1 ───────── N DRIVER_VEHICLE
                           N
                           │
                           1
                        VEHICLE

VEHICLE   1 ───────── N TRIP

TRIP      1 ─────── 0..1 PAYMENT

TRIP      1 ─────── 0..2 RATING
```


### 3.2.2 Passenger

The `Passenger` entity represents a customer who can request trips through the platform.

| Attribute | Description |
|---|---|
| passenger_id | Unique passenger identifier |
| first_name | Passenger's first name |
| last_name | Passenger's last name |
| email | Unique email address |
| phone_number | Unique contact number |
| status | Current account status |
| created_at | Account creation timestamp |
| updated_at | Timestamp of the last relevant account update |

`passenger_id` is the primary key.

Both `email` and `phone_number` must be unique.

The `status` attribute represents the operational state of the passenger account and will be restricted to values defined by the application, such as `ACTIVE`, `SUSPENDED` or `INACTIVE`.

### 3.2.3 Driver

The `Driver` entity represents a driver registered and authorized to perform trips through the platform.

Its main attributes are:

| Attribute | Description |
|---|---|
| driver_id | Unique driver identifier |
| first_name | Driver's first name |
| last_name | Driver's last name |
| email | Unique email address |
| phone_number | Unique contact number |
| license_number | Unique driving licence identifier |
| license_expiry_date | Expiration date of the driving licence |
| status | Driver account/authorization status |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

`driver_id` is the primary key.

The driver's licence number, email address and phone number must be unique.

### 3.2.4 Vehicle

The `Vehicle` entity stores information about vehicles authorized for use on the platform.

| Attribute | Description |
|---|---|
| vehicle_id | Unique vehicle identifier |
| registration_number | Unique vehicle registration number |
| make | Vehicle manufacturer |
| model | Vehicle model |
| manufacture_year | Year of manufacture |
| capacity | Maximum passenger capacity |
| status | Operational/authorization status |
| created_at | Registration timestamp |

The registration number must uniquely identify a vehicle.

The vehicle capacity must be greater than zero.

### 3.2.5 DriverVehicle

The relationship between drivers and vehicles is modelled through the `DriverVehicle` associative entity.

A driver may be authorized to use different vehicles over time, while a vehicle may also be associated with different drivers.

| Attribute | Description |
|---|---|
| driver_vehicle_id | Unique association identifier |
| driver_id | Driver reference |
| vehicle_id | Vehicle reference |
| valid_from | Beginning of the association |
| valid_until | End of the association, if applicable |
| active | Indicates whether the association is currently active |

`driver_id` is a foreign key referencing `Driver`.

`vehicle_id` is a foreign key referencing `Vehicle`.

### 3.2.6 Trip

`Trip` is the central transactional entity of the platform. It represents a transportation request from its creation until completion or cancellation.

| Attribute | Description |
|---|---|
| trip_id | Unique trip identifier |
| passenger_id | Passenger requesting the trip |
| driver_id | Assigned driver, if one has been assigned |
| vehicle_id | Vehicle used for the trip |
| pickup_latitude | Pickup latitude |
| pickup_longitude | Pickup longitude |
| destination_latitude | Destination latitude |
| destination_longitude | Destination longitude |
| requested_at | Time at which the trip was requested |
| accepted_at | Time at which a driver accepted the trip |
| started_at | Actual trip start |
| completed_at | Actual trip completion |
| cancelled_at | Cancellation timestamp |
| status | Current authoritative trip state |
| estimated_price | Price estimated when requesting the trip |
| final_price | Final amount after completion |

`trip_id` is the primary key.

`passenger_id` is a mandatory foreign key referencing `Passenger`.

`driver_id` and `vehicle_id` may initially be null because a trip exists before a driver accepts it. Once the trip reaches a state requiring an assigned driver, the application and database transaction logic must maintain a valid driver/vehicle assignment.

The initial set of allowed trip states is:

- `REQUESTED`
- `DRIVER_ASSIGNED`
- `DRIVER_ARRIVING`
- `IN_PROGRESS`
- `COMPLETED`
- `CANCELLED`

Only valid transitions between these states should be permitted.

### 3.2.7 Payment

The `Payment` entity represents the payment record associated with a trip.

| Attribute | Description |
|---|---|
| payment_id | Unique payment identifier |
| trip_id | Associated trip |
| amount | Amount to be paid |
| method | Payment method category |
| status | Current payment state |
| provider_reference | External/simulated payment reference |
| created_at | Payment creation timestamp |
| paid_at | Timestamp of successful payment |

Each payment belongs to exactly one trip.

For the initial prototype, each trip may have at most one payment record.
Therefore, `trip_id` must be unique in the `Payment` table.

Sensitive payment-card information will not be stored by the platform.

### 3.2.8 Rating

A `Rating` represents feedback submitted after a trip.

| Attribute | Description |
|---|---|
| rating_id | Unique rating identifier |
| trip_id | Trip being evaluated |
| rater_type | Indicates whether the author is the passenger or driver |
| score | Numerical rating |
| comment | Optional textual feedback |
| created_at | Rating creation timestamp |

A rating can only be associated with a completed trip.

The initial score range is from 1 to 5.

For each trip, a passenger may submit at most one driver rating and a driver may submit at most one passenger rating. This can be represented through a unique constraint over `(trip_id, rater_type)`.

### 3.2.9 Relationships

| Entity A | Cardinality | Entity B | Meaning |
|---|---:|---|---|
| Passenger | 1:N | Trip | Passenger may request multiple trips |
| Driver | 1:N | Trip | Driver may perform multiple trips |
| Vehicle | 1:N | Trip | Vehicle may be used in multiple trips |
| Driver | N:M | Vehicle | Implemented through DriverVehicle |
| Trip | 1:0..1 | Payment | Trip may have one payment |
| Trip | 1:0..2 | Rating | Passenger and driver may each rate the other |

These relationships are based on the life cycle of the service, rather than the current state of affairs. `DriverVehicle`, for instance, ensures that the relationship between drivers and vehicles is maintained, rather than holding just one permanent vehicle in `Driver`.

### 3.2.10 Integrity Constraints

**Entity integrity**

Every entity has a primary key.

**Referential integrity**

Trip.passenger_id → Passenger.passenger_id
Trip.driver_id → Driver.driver_id
Trip.vehicle_id → Vehicle.vehicle_id

DriverVehicle.driver_id → Driver.driver_id
DriverVehicle.vehicle_id → Vehicle.vehicle_id

Payment.trip_id → Trip.trip_id
Rating.trip_id → Trip.trip_id

**Uniqueness**

Passenger.email UNIQUE
Passenger.phone_number UNIQUE

Driver.email UNIQUE
Driver.phone_number UNIQUE
Driver.license_number UNIQUE

Vehicle.registration_number UNIQUE

Payment.trip_id UNIQUE

Rating(trip_id, rater_type) UNIQUE

**Domain constraints**

Vehicle.capacity > 0

Rating.score BETWEEN 1 AND 5

Trip.estimated_price >= 0
Trip.final_price >= 0

Payment.amount > 0

**Geographic constraints**

At minimum:
-90 <= latitude <= 90
-180 <= longitude <= 180

**Temporal constraints**

For a completed trip we expect logically:
requested_at
    <= accepted_at
    <= started_at
    <= completed_at

## 3.3 MongoDB Document Model

The following diagram provides a conceptual representation of the main MongoDB collections.

![MongoDB Document Model](../iteration1/diagrams/mongodb-model.png)

The diagram is intended to represent the structure of the MongoDB documents rather than a relational schema. References to PostgreSQL identifiers are logical application-level references and do not represent foreign-key constraints.

### 3.3.1 Driver Locations

The `driver_locations` collection stores operational observations of driver location and availability.

Example document:

```json
{
  "_id": "...",
  "driver_id": 82,
  "location": {
    "type": "Point",
    "coordinates": [-8.629105, 41.157944]
  },
  "availability": "AVAILABLE",
  "timestamp": "2026-10-01T18:32:10Z"
}
```

### 3.3.2 Trip Events

The `trip_events` collection represents operational events generated during the lifecycle of a trip.

Common fields include:

- `_id`;
- `trip_id`;
- `event_type`;
- `timestamp`;
- optional `location`;
- `metadata`.

The content of the `metadata` field may vary depending on the type of the event. It helps create new operational types of events without having the need for each event to have the same attributes.

The collection is not responsible for determining the authoritative state of the trip. It stays in the `Trip.status` field in PostgreSQL. However, the collection can help track the operation history of the trip.

### 3.3.3 Notifications

The `notifications` collection stores messages generated by the platform for passengers and drivers.

A notification contains:

- a recipient;
- notification type;
- message;
- optional related trip;
- notification status;
- creation timestamp;
- optional read timestamp.

The recipient is represented through its type and corresponding PostgreSQL identifier.

### 3.3.4 Document Relationships and References

Documents within the MongoDB database can hold identifiers of entities that exist in the PostgreSQL database. These references are logical application-level references and not foreign-key references.

For instance:

`driver_locations.driver_id`

refers to:

`PostgreSQL.Driver.driver_id`

as well as:

`trip_events.trip_id`

refers to:

`PostgreSQL.Trip.trip_id`.

Thus, the referential integrity cannot be maintained directly between the two DBMSs. The application must make sure that the documents created within MongoDB are valid for entities in PostgreSQL.

This compromise is made since MongoDB is an operational database, whereas PostgreSQL serves as the source-of-truth for business entities.

### 3.3.5 Document Validation and Constraints
For driver_locations:
driver_id      required
location       required
timestamp      required

location.type = "Point"

availability ∈
AVAILABLE
BUSY
OFFLINE

For trip_events:
trip_id       required
event_type    required
timestamp     required

For notifications:
recipient     required
type          required
message       required
status        required
created_at    required

Whereas MongoDB offers a highly flexible document model, in the current project, however, collection validation criteria will be put in place for those fields which would be mandatory in order to interpret the operational data correctly.

Primarily, flexibility will be offered only to fields like `metadata` relating to the event.

## 3.4 Cross-Database Data Ownership

| Data | PostgreSQL | MongoDB | Authority |
|---|:---:|:---:|---|
| Passenger profile | ✓ | | PostgreSQL |
| Driver profile | ✓ | | PostgreSQL |
| Vehicle | ✓ | | PostgreSQL |
| Driver/vehicle authorization | ✓ | | PostgreSQL |
| Trip | ✓ | | PostgreSQL |
| Current authoritative trip status | ✓ | | PostgreSQL |
| Payment | ✓ | | PostgreSQL |
| Rating | ✓ | | PostgreSQL |
| Driver location observations | | ✓ | MongoDB |
| Driver operational availability | | ✓ | MongoDB |
| Trip event history | | ✓ | MongoDB |
| Notifications | | ✓ | MongoDB |
| Authentication | Django/PostgreSQL | | Django/PostgreSQL |

There is only one database for every type of information.

It was purposely decided not to create two independent authoritative copies of the same business object in both databases. In case MongoDB documents have to refer to a PostgreSQL entity for operational information, then the duplicate copy of the entity will not be created.

It helps to avoid synchronization issues and makes the responsibility of every database clear.

**Driver availability**
In Section 1 we said driver availability could be operational data.
So:
Driver.status

and:
driver_locations.availability

are not the same thing.

A difference is made between `Driver.status` and driver operational availability.

The `Driver.status` property in PostgreSQL shows whether the driver is authorized to perform operations within the application. Some examples of possible values include `ACTIVE`, `SUSPENDED` or `INACTIVE`.

Driver operational availability is an indication of whether the driver is available to handle trip requests. This information is maintained along with operational driver information in MongoDB.

**Coordinates in Trip vs MongoDB**

If locations are MongoDB, why does Trip contain pickup/destination coordinates in PostgreSQL?

Pickup and destination coordinates contained within `Trip` are part of the business representation of the requested service and should stay tied to the official trip record.

On the other hand, records in `driver_locations` are operational observations that keep changing over time.

This means that storing origin/destination locations of the trips in PostgreSQL is not duplicating the purpose of the operational locations collection.

## 3.5 Database Model Summary
Initially defined database model splits the transactional and operational tasks of the Ride-Hailing Platform.

PostgreSQL stores the structured model of the business represented by Passenger, Driver, Vehicle, DriverVehicle, Trip, Payment and Rating entities. Relational model defines explicit identifiers, relationships and integrity constraints for the authoritative state of the platform.

MongoDB stores the operational collections `driver_locations`, `trip_events` and `notifications`. Collections are created for data whose access, writing frequency or document schema is different from the transactional core.

References between the databases are created using stable identifiers.
PostgreSQL is still authoritative for the existence and business state of passengers, drivers, vehicles and trips, MongoDB stores the operational information related to the entities.

Proposed models are only initial specifications that can be further optimized when implementing the solution in the second iteration of the project.

# 4. Deployment and Architecture Analysis

## 4.1 Architecture Overview
The suggested Ride-Hailing Platform is designed based on the multi-tier architecture where the client applications are connected to the backend implemented in Django to perform the business logic and connect to the persistence layer.

The persistence layer is designed based on the polyglot persistence approach described in the previous sections, and consists of the following two database technologies:

- PostgreSQL, used to store transactional and business data;
- MongoDB, used to store selected operational data, such as driver location information, events and notifications related to trips.

The application layer is the only component that directly works with both databases.
Client applications do not have direct connections to the databases.

The following two deployment scenarios are discussed within this section:

1. The **prototype deployment**, intended for the development, testing and academic validation;
2. The **target deployment**, reflecting the architecture that is more suitable for the Ride-Hailing Platform.

## 4.2 Initial Application and Database Architecture
The figure below illustrates the application and database components of the platform.

![TVDE Deployment Architecture](../iteration1/diagrams/deployment-architecture.png)

Client applications interact only with the backend application, Django.
Databases are thus not directly accessible to any passenger, driver or administrative client applications.

Django is in charge of enforcing the business logic discussed above and accessing the databases, PostgreSQL and MongoDB.

## 4.3 Prototype Deployment
The proposed prototype deployment is illustrated below.
![Prototype Deployment Architecture](../iteration1/diagrams/prototype-deployment.png)

For the purpose of development and academic validation, it is intended that the prototype will operate in a local environment.

Both application and database layers can be containerized using Docker Compose, into:

- one Django application layer service;
- one PostgreSQL database layer service;
- one MongoDB database layer service.

This way it will provide reproducible development environment that is still simple enough for implementation, testing and demonstration.

It is not the intention of the local prototype to mimic the availability and scalability features of the suggested architecture of the production environment. It should rather provide an environment for implementation and evaluation of database models, queries, indexes, backups, recovery and workload behavior.

## 4.4 Deployment Alternatives

| Criterion | On-Premises | Cloud |
|---|---|---|
| Infrastructure ownership | Organization | Cloud provider |
| Hardware control | High | Lower/abstracted |
| Initial provisioning | Requires infrastructure preparation | Resources can be provisioned on demand |
| Capacity expansion | Organization-managed | Easier resource expansion |
| Maintenance | Organization | Partially/provider managed |
| Database patching | Organization | Can be provider managed |
| Backup | Organization responsible | Managed services can assist/automate |
| High availability | Must be designed/operated internally | Managed HA options commonly available |
| Scalability | Depends on available infrastructure | Resources can generally be scaled more dynamically |
| Cost model | Infrastructure acquisition/operation | Consumption/subscription based |
| Data locality/control | High | Depends on provider/configuration |
| Operational complexity | Higher internal responsibility | Some responsibilities transferred to provider |

None of the two deployment strategies is better than the other.
The right decision will depend on the workload, as well as on some technical and organizational needs like cost, security, performance and availability.

Cloud deployment does not mean less security or higher costs, whereas on-premises deployment does not necessarily mean more security or performance. This is the reason why this decision should be taken in regard to the particular Ride-Hailing Platform.

### 4.4.1 On-Premises Deployment
The on-premise implementation will enable the organization to gain full control over the database server, network settings, OS and DB configurations.

Such a strategy may prove beneficial when full control over the infrastructure, data locality or compatibility with the organizational systems is needed.

Consequently, the On-Premises Deployment for the Ride-Hailing Platform could offer:

- full control over PostgreSQL and MongoDB infrastructure;
- full control over network and security settings;
- organization-based data locality;
- significant infrastructure customization capabilities;
- independence from any cloud service provider.

Nevertheless, the organization will have to ensure the appropriate infrastructure and enough capacity to guarantee the database availability, replication, monitoring, backups and recoveries.

### 4.4.2 Cloud Deployment
The cloud deployment will transfer the part of the responsibility of managing the infrastructure to the cloud provider and enable the provision of computing and database resources based on demand.

This approach would be quite beneficial for the Ride-Hailing Platform as its workload will not necessarily remain stable. The number of active drivers and location updates/trip requests might change significantly over time.

The cloud deployment may help with the following:

- application instance deployment;
- managed database services;
- scaling of resources;
- monitoring;
- backup system;
- replication and high availability setup;
- infrastructure growth without having to buy new physical servers.

Such benefits will not reduce the responsibility of the team for designing the database, configuring the security settings, setting the backup policy, monitoring and analysis of performance.

## 4.5 Selected Deployment Approach

For the production deployment of the Ride-Hailing Platform, the team proposes a cloud-based architecture using Microsoft Azure and its managed cloud services.

The main motivation for selecting a cloud-based approach is the variability of the platform workload, which may be unevenly distributed over time and across different locations. A Ride-Hailing Platform can experience significant fluctuations in the number of passengers and drivers, ride requests, and real-time location updates depending on the time of day and demand.

The proposed deployment is illustrated below.
![Deployment](../iteration1/diagrams/deployment.png)

To address these requirements, the proposed architecture uses Azure Container Apps to deploy the Django application and managed Azure database services for the data layer. PostgreSQL will be provided through Azure Database for PostgreSQL, while the MongoDB component will be deployed using Azure Cosmos DB for MongoDB. This approach separates the application and database layers and allows each component to be managed and scaled according to its individual workload.

Azure Container Apps provides a suitable environment for running the containerized Django application without requiring the team to manage the underlying virtual machine infrastructure directly. The application layer can therefore be scaled by increasing the number of application instances when workload increases, which is particularly relevant for a platform where demand may vary significantly throughout the day.

The use of managed database services also reduces the operational overhead associated with maintaining database infrastructure. Azure Database for PostgreSQL and Azure Cosmos DB provide capabilities such as automated backups, monitoring, scalability and high-availability configurations. These capabilities are particularly relevant for a ride-hailing application, where prolonged downtime could prevent passengers from requesting rides, drivers from receiving requests, and the platform from processing real-time location updates.

The proposed Azure architecture can therefore be represented by three main layers: the Django application deployed through Azure Container Apps, the PostgreSQL relational database hosted through Azure Database for PostgreSQL, and the MongoDB database hosted through Azure Cosmos DB for MongoDB. Additional Azure services, such as Azure Monitor and Application Insights, can be used to monitor application performance, resource utilization and system health.

This approach does not imply that an on-premises architecture would be technically unsuitable. Organizations with specific requirements concerning infrastructure control, data locality, regulatory compliance or existing hardware investments may reasonably choose an on-premises or hybrid deployment model. However, considering the expected variability of the Ride-Hailing Platform workload and the requirements of the current project, Microsoft Azure provides a suitable environment for achieving scalability, availability, monitoring and operational flexibility while providing a foundation for future growth.

## 4.6 Availability and Infrastructure Requirements

### 4.6.1 Application Layer
A Ride-Hailing Platform Production should not rely on a single instance of its application.

Consequently, the design will include consideration for a number of Django application instances that run behind the load balancer or reverse proxy.
Requests could be routed among the running application instances so that failure of any single instance does not affect it.

As much as possible, the application instances should be stateless such that requests can be processed by different application instances without necessitating client affinity to a particular application server.

### 4.6.2 PostgreSQL Availability and Replication
PostgreSQL contains the definitive transactional state of the system.
Its availability is thus essential for operations like creating a trip, assigning the driver, completing the trip, and registering payment.

Thus, the required architecture should ensure that there is no single PostgreSQL server holding the definitive transactional state.

For this, a primary-replica architecture is thus recommended, where the primary database is responsible for the definitive transactional load and the replicas hold copies of the database.

Replication could be useful in ensuring the availability of the system and can also be used for certain read transactions. However, the replication is not a substitute for backup because the replication of errors or undesired database updates could also be done.

The precise replication and failover strategy will be decided on implementation.

### 4.6.3 MongoDB Availability and Replication
Operational information such as driver location tracking, event and notification tracking would be stored in the MongoDB database.

In case of a production environment, the MongoDB database architecture would require replication in order to decrease the dependency on a single database.

Replication will be used in the target deployment as a result of that. The presence of several copies of operational data will allow fault tolerance and recovery from the failure of a particular node.

A single instance of the MongoDB would be enough for a prototype due to its limited purposes.

### 4.6.4 Data Distribution
The prototype does not necessarily need the database to be distributed in multiple geographic sites.

Nevertheless, the desired target system must support database distribution if there is a need to distribute due to scaling to handle much bigger workloads or more geographic regions.

PostgreSQL first requires handling of transaction consistency and replication and not necessarily data partitioning on different database nodes.

If the number of location observations and trip events is very high, it could be a concern for MongoDB and thus the sharding becomes an important consideration.

Sharding, thus, becomes a scalability issue in the future and not for the initial prototype.

### 4.6.5 Network and Security Requirements
Database systems should never be accessible to external public client applications.

Connections to PostgreSQL and MongoDB at an application level must be only made by the Django application layer.

The following security requirements should therefore be implemented in the target infrastructure:

- any communication between the client and the application must be done via encrypted HTTPS connections;
- PostgreSQL and MongoDB must accept connections only from authorized application or administrative modules;
- no credentials should be present in plain text within the source code;
- no secrets and environment configuration data should be committed to the Git repository;
- limited administrative access to databases;
- principle of least privilege should be followed when creating both application and administrative database accounts;
- encrypted communication channels should be used for database connections, where applicable.

### 4.6.6 Infrastructure Summary
The prototype is deliberately based on a less complicated infrastructure than the intended architecture. The difference ensures that the team can implement and test the necessary database administration principles without the need for a production-level cloud-based environment.

The architecture does retain an upgrade route from the prototype to a more robust system by means of application replication, database replication, monitoring, backup infrastructure, and database distribution where appropriate.

| Component | Prototype | Target architecture |
|---|---|---|
| Django | Single local/container instance | Multiple instances |
| PostgreSQL | Single instance | Primary + replica(s) |
| MongoDB | Single instance | Replica set |
| Load balancing | Not required | Required |
| Deployment | Local/Docker | Cloud |
| Database network | Local/private Docker network | Private network |
| Public DB access | No | No |
| TLS/HTTPS | Development-dependent | Required |
| Monitoring | Basic | Centralized |
| Backup | Implemented/tested | Automated + external storage |
| Horizontal DB distribution | Not initially | Consider according to workload |
| Geographic distribution | No | Future requirement if service expands |

## 4.7 Architecture Analysis Summary
Ride-Hailing Platform will be initially developed as a local prototyping project using Django, PostgreSQL, and MongoDB technologies, while containerization will be considered in order to ensure reproducibility and separation of components.

For a production-like project, cloud-based deployment is proposed by the team. The reason behind this decision is associated mostly with the dynamic workload of the system and the need for scalability, availability, monitoring, and database replication capabilities.

PostgreSQL will be used to store the authoritative transactional data, while MongoDB is going to contain some operational workloads. Both databases will be separated from the public clients and will be accessible only via Django layer.

The architecture considers a multiple number of application instances, PostgreSQL replication, MongoDB replica set, backup and
monitoring services. However, horizontal data distribution will not be used in the initial prototype of the application but can be added based on workload measurement results.

Therefore, this architecture can be considered as an initial plan for deployment that can be improved during the implementation process and tested against the real workloads of Iteration 2.

# 5. Backup Policy Specification

## 5.1 Backup Objectives
Data in the Ride-Hailing Platform are stored with varying levels of business criticality and recovery needs.

PostgreSQL holds the definitive transactional state of the platform, including passengers, drivers, vehicles, trips, payments and ratings. 
Corruption of this data would have a direct impact on the business state of the platform.

MongoDB, on the other hand, holds operational information like locations of drivers, trip events and notifications. While these data are important for the operation of the platform, monitoring and incident analysis, their needs for recovery are different from those of the transactional database.

In this context, the backup policy defines separate backup and recovery processes for PostgreSQL and MongoDB based on the nature and criticality of the data stored in these DBMSs.

Objectives of the policy include:

- protection of the platform from accidental data loss or corruption;
- provision of recovery after database or infrastructure failures;
- maintenance of multiple recovery points;
- making sure an infrastructure failure does not destroy production and backup copies of data;
- setting recovery objectives which can be measured;
- periodic verification of restoration capabilities.

The overall backup and recovery strategy is represented below.

![Backup and Recovery Strategy](../iteration1/diagrams/backup-recovery-strategy.png)

## 5.2 Data Criticality
The backup strategy is based on the role assigned to each database in the data model.

| Data | DBMS | Criticality | Recovery Priority |
|---|---|---|---|
| Passengers | PostgreSQL | High | High |
| Drivers | PostgreSQL | High | High |
| Vehicles | PostgreSQL | High | High |
| Trips | PostgreSQL | Critical | Critical |
| Payments | PostgreSQL | Critical | Critical |
| Ratings | PostgreSQL | Medium | Medium |
| Driver location observations | MongoDB | Medium | Lower |
| Trip events | MongoDB | High | High |
| Notifications | MongoDB | Medium | Medium |

Priority to recover PostgreSQL is the highest as it holds the authoritative state of the business of the application.

MongoDB data is also significant; however, the trip event history is more crucial than the recent location observations that can be lost without major consequences.

## 5.3 PostgreSQL Backup Strategy

### 5.3.1 Prototype Strategy
PostgreSQL backups, done logically with `pg_dump`, will be used for the prototype.

Logical backups are well suited for our prototype as they are easily created, stored, viewed, and restored in an isolated development environment.

The proposed command for backup is the PostgreSQL custom archive format:

```bash
pg_dump -Fc -d tvde -f tvde_backup.dump
```
### 5.3.2 Target Production Strategy
The production deployment will require a stricter recovery goal compared to the prototype.

Pure periodic logical backups could cause the loss of all transactions executed since the last backup operation. The situation is critical for trips and payments.

Consequently, the proposed PostgreSQL approach includes periodic backups as well as continuous archiving of the PostgreSQL Write-Ahead Log (WAL).

By using WAL archiving, it becomes possible to use the Point-in-Time Recovery (PITR), which allows you to recover the database to a selected point between the full/base backups.

The recovery concept includes the following steps:

1. restoration of the corresponding PostgreSQL base backup;
2. fetching of the WAL records created after the base backup;
3. replaying the WAL till the required recovery point.

The approach is expected to minimize the risk of losing transactional data compared to the only usage of the periodic logical dumps.

PostgreSQL replication is not seen as a substitute for backup.

A replica provides increased availability in case of failures of some infrastructure nodes, but accidental data deletion, incorrect changes, or application-level corruption can also affect the replica.

Therefore, the system architecture views replication and backup as two complementary approaches: replication is meant to provide increased availability, and backup (PITR) is meant to provide data recovery.

### 5.3.3 PostgreSQL Retention
The initial target retention policy for PostgreSQL is:

| Backup | Frequency | Retention |
|---|---|---|
| Daily | Once per day | 7 days |
| Weekly | Once per week | 4 weeks |
| Monthly | Once per month | 6 months |

WALs archived as per the specified recovery window are to be stored in a manner consistent with the relevant base backup.

Retention periods can be modified based on storage consumption analysis and business/ regulatory needs.

## 5.4 MongoDB Backup Strategy

### 5.4.1 Prototype Strategy
For the prototype design, `mongodump` will be used for taking logical backups of the MongoDB database.

Backup would contain the following operational collections from the data model:

- `driver_locations`;
- `trip_events`;
- `notifications`.

An example backup operation would be:

```bash
mongodump --db tvde_operations --out ./backup/
```
### 5.4.2 Target Production Strategy
Regarding the targeted deployment on the cloud, the MongoDB backups should be performed using the snapshot or continuous backups provided by the chosen production environment.

The plan has to allow recovery through historical backups that are independent of the MongoDB replica set.

In the case of PostgreSQL, replication is not a backup. Replication of MongoDB allows for redundancy and availability; however, any logical errors and unintended modifications to the data may propagate to replica set members.

Historical backups should thus be stored separately from the MongoDB replica set.

### 5.4.3 MongoDB Retention
The initial MongoDB retention policy is:

| Backup | Frequency | Retention |
|---|---|---|
| Daily | Once per day | 7 days |
| Weekly | Once per week | 4 weeks |
| Monthly | Once per month | 6 months |

There may be the need for a particular data retention policy for the operational data collected, especially concerning large volumes of driver locations.

It is important to review the retention period after determining the rate of increase of the data in iteration 2.

## 5.5 Backup Storage and Security
The backups should never reside only on the same storage device or instance as the database.

In the case of the local prototype, the backup files will be first created in the development environment, but when used for recovery testing, they will need to be kept separate from the database containers and their persistent volumes.

For the production deployment, the backups should be stored in a separate backup or object storage.

The storage for the backups should have the following features:

- restricted access;
- encryption support if applicable;
- integrity;
- enough storage space for the retention period set;
- monitoring of failed backup actions;
- anti-deletion measures if possible.

The credentials for the databases should never be hard-coded into the backup scripts residing in the Git repo.

Backup and recovery scripts will be versioned in the project repository, but generated backup archives will not be committed to Git.

## 5.6 Backup Schedule and Retention Policy
| Database | Mechanism | Frequency | Retention | Purpose |
|---|---|---|---|---|
| PostgreSQL | Logical `pg_dump` | Daily | 7 days | Short-term recovery |
| PostgreSQL | Logical/base backup | Weekly | 4 weeks | Medium-term recovery |
| PostgreSQL | Backup | Monthly | 6 months | Historical recovery |
| PostgreSQL | WAL archive | Continuous (target) | According to PITR window | Point-in-time recovery |
| MongoDB | `mongodump` / snapshot | Daily | 7 days | Short-term recovery |
| MongoDB | Snapshot/backup | Weekly | 4 weeks | Medium-term recovery |
| MongoDB | Snapshot/backup | Monthly | 6 months | Historical recovery |

Exact time for backup execution must try to stay away from high activity periods within the database if possible.

It is very important to keep track of the results of backups. The successful execution of the scheduled backup cannot be based on only starting the process; its result must also be verified.

## 5.7 Recovery Strategy

### 5.7.1 PostgreSQL Recovery
The recovery process on a PostgreSQL database would normally involve:

1. determining the type and timing of the crash;
2. stopping any further writing if necessary;
3. determining the most suitable backup;
4. preparing a clean instance of PostgreSQL;
5. restoring the chosen backup;
6. if it is the production approach, applying the archived
   WALs up to the correct recovery point;
7. checking the integrity of the database and critical files;
8. connecting the application only after checking;
9. watching for anomalies in the restored system.

Recovery testing of the prototype system will involve mostly `pg_restore` on a stand-alone PostgreSQL database.

### 5.7.2 MongoDB Recovery
Recovery of the MongoDB database shall proceed through the following steps:

1. identify which collections need recovery and when;
2. identify a proper MongoDB backup or snapshot;
3. create an isolated MongoDB database instance where applicable;
4. recover the data using mongorestore or the recovery facilities available in the target environment;
5. validate by counting documents, verifying some sample data and indexes;
6. validate logical relationships to PostgreSQL entities where applicable;
7. reconnect the application after validation is completed.

The prototype implementation shall be recovered via `mongorestore`.

### 5.7.3 Complete Platform Recovery
In the event that both databases are required to be recovered, then PostgreSQL should always be recovered and validated prior to MongoDB, because PostgreSQL stores the authoritative business entities that are used by MongoDB documents.

The recovery process should therefore involve the following steps:

1. provisioning the infrastructure; 
2. recovery of PostgreSQL; 
3. validation of the core business entities and transactional consistency; 
4. recovery of MongoDB; 
5. validation of operational data and cross-database references; 
6. start or re-establish connection for the Django application; 
7. perform application-level validation tests; 
8. establish client connectivity.

The specific sequence will depend on the incident scenario.

## 5.8 Recovery Objectives

### 5.8.1 Recovery Point Objective (RPO)
Recovery Point Objective specifies the maximum time period of data loss after a system failure.

The proposed target objectives are:

| Database | Target RPO |
|---|---:|
| PostgreSQL | 15 minutes |
| MongoDB | 1 hour |

PostgreSQL gets the more stringent RPO since it holds the true state of trips and payments.

PostgreSQL RPO assumes an enterprise backup strategy that supports point in time recovery.
Simpler prototype backup strategy does not satisfy this requirement at first.

MongoDB is assigned less strict RPO since some portion of its workloads such as location observation is less critical to the business.

### 5.8.2 Recovery Time Objective (RTO)
The Recovery Time Objective determines the time target for restoration of the affected database service after an incident.

The proposed targets are:

| Database | Target RTO |
|---|---:|
| PostgreSQL | 1 hour |
| MongoDB | 2 hours |

The restoration of PostgreSQL is prioritized higher since the application is not able to complete its main functions without data from the authoritative business source.

These values represent goals at the initial design stage. In the next iteration (Iteration 2), it will be necessary to test how much time it takes to restore the prototype.

## 5.9 Backup Validation and Recovery Testing
Backup creation alone does not prove the ability to recover the system, and for this reason, the project will include recovery testing in Iteration 2.

The planned validation will cover the following aspects:

- verification of successful generation of scheduled backup files;
- verification of backup file size and expected metadata;
- restoration of PostgreSQL in an isolated test database;
- restoration of MongoDB in an isolated test database;
- verification of representative records after restoration;
- verification of PostgreSQL constraints and relationships;
- verification of MongoDB collections and indexes;
- execution of selected queries of the application after recovery;
- timing of the restore process;
- documenting the recovery test results.

Recovery testing must be carried out in a way that avoids overwriting the active development database whenever possible.

## 5.10 Backup Policy Summary

This difference is represented in the backup policy for PostgreSQL and MongoDB.

PostgreSQL gets the highest recovery requirements because it contains the master transactional state of the Ride-Hailing Platform. The prototype will use `pg_dump` and `pg_restore`, while in target production there will be taken into account also WAL archiving and Point-in-Time Recovery.

The MongoDB backups will be started with `mongodump` and `mongorestore`.
In the target architecture, separate snapshots or continuous backups may be used without connection to the MongoDB replica set.

Both databases have the multilayered approach to backups including daily, weekly and monthly recovery points. Copies of backup data should be kept separate from live database environment and the access to backup data should be limited.

Initial target recovery goals include RPO equal to 15 minutes and RTO equal to 1 hour for PostgreSQL and RPO equal to 1 hour and RTO equal to 2 hours for MongoDB.

These are only design targets and not guarantees yet. During Iteration 2, recovery tests will be conducted to measure actual recovery properties of the prototype.

# 6. Scalability and Elasticity Plan

## 6.1 Scalability Objectives
The Ride-Hailing Platform will be expected to handle a load that will vary greatly depending on the number of active passengers, drivers and trips at any moment of time.

Unlike systems dealing with stable workloads, there could be times when a ride-hailing platform would need to handle a peak of activity when many passengers are asking for rides, and simultaneously many drivers keep on updating their location and status.

Thus, the scalability approach should take into account both the amount of data stored, and the amount of reads/writes.

Main goals are:

- the possibility to serve more and more passengers, drivers and trips;
- handling the periods of high activity of requests;
- handling the constant updates of drivers' locations;
- keeping good performance in case of growing amount of historical data;
- not spending resources to expand the infrastructure at times of low load;
- preserving the necessary transactional consistency of the business data;
- allowing the evolution of the architecture according to the actual load, not complicating things unnecessarily at the beginning.

PostgreSQL and MongoDB will have different roles in the architecture and thus different approaches to scalability.

The conceptual scalability strategy for the platform is illustrated below.

![Scalability Strategy](../iteration1/diagrams/scalability-strategy.png)

## 6.2 Anticipated Workload and Data Growth
This platform will create a combination of transaction and operational load.

The load will not be evenly distributed among PostgreSQL and MongoDB as the roles of the two databases are different.

The authoritative business transactions will be done by PostgreSQL, whereas operational information will be done by MongoDB with a substantially higher frequency.

Below is a summary of the anticipated load characteristics.

| Operation | DBMS | Type | Expected Relative Frequency |
|---|---|---|---|
| Passenger/driver authentication and profile access | PostgreSQL | Read | High |
| Trip creation | PostgreSQL | Write | High |
| Driver assignment | PostgreSQL | Read/Write | High / Critical |
| Trip status changes | PostgreSQL | Write | High |
| Payment registration | PostgreSQL | Write | Medium / Critical |
| Trip history | PostgreSQL | Read | High |
| Driver location updates | MongoDB | Write | Very High |
| Nearby/available driver lookup | MongoDB | Read | Very High |
| Trip event creation | MongoDB | Write | Very High |
| Notification creation | MongoDB | Write | High |
| Notification retrieval | MongoDB | Read | High |

### 6.2.1 Read Workload
PostgreSQL read activities will involve retrieving profile details, trip history, vehicle and driver information, administrative reporting, and accessing completed trips data.

Most of these read operations might be increasingly costly based on the increase in the number of trips especially historical reporting and administrative reporting.

MongoDB will have frequent operational reads especially where the application is required to retrieve recent driver availability and locations.

This requires that the scale out strategy considers indexing, query optimization and read activity distribution among database replicas if necessary.

### 6.2.2 Write Workload
Write operations have certain features in each of the database systems.

Writes related to the operations in the business are received by the PostgreSQL database. For instance, these include the creation of trips, assignment of drivers, changes in trip states, payments and ratings.

Even if there is a frequency of these operations, they should be carried out with consistency as contradictory and duplicate update can lead to the invalid business state.

Writes related to the operations in the application are received by the MongoDB database. An example can be driver location updates, as they can be made several times while working on the platform.

Trip events and notifications can also provide constant operational data.

Therefore, MongoDB is expected to receive a higher number of writes.

### 6.2.3 Data Growth
Furthermore, the two databases show a difference in data growth trends.

Growth in the PostgreSQL database is mainly dependent on:

- the number of registered users;
- the number of registered cars;
- the number of trips;
- the number of payments;
- ratings.

Growth in the MongoDB database is mainly dependent on:

- location of the driver;
- events of a trip;
- notifications.

The `driver_locations` collection has become the biggest potential source of data growth, since more than one location of the same driver can be captured during one trip or availability time.

Trip and payment data in the PostgreSQL database are rare but more business-relevant compared to others.

Thus, growth in data is going to be tracked separately for each database and collection/table.

## 6.3 Application-Layer Scalability
The database scalability approach is complemented by the application architecture provided in Section 4.

The intended deployment allows several instances of the Django application to work under a load balancer or reverse proxy.

As far as possible, the application instances should be kept stateless so that requests can be balanced across instances without
relying on a particular application server.

This would allow the application layer to scale out independent of the database layer.

However, the addition of application instances might lead to more database connections. This would mean that the usage of database
connections needs to be watched to avoid unnecessary strain on PostgreSQL/MongoDB due to application scaling.

## 6.4 PostgreSQL Scalability Strategy
The authoritative transactional status of the system is recorded by PostgreSQL.
Thus, the scaling process is focused on transactional consistency and controlled scaling instead of distribution of write requests right away.

### 6.4.1 Vertical Scaling

Firstly, the scaling solution for PostgreSQL is vertical scaling.

When it turns out that resources are saturated from the workload point of view, the database can be provided with extra resources in form of:

- CPU;
- memory;
- storage space;
- storage I/O speed.

Vertical scaling ensures that database architecture will remain relatively simple without introducing data distribution.

Prior to upgrading resources, performance of the database needs to be assessed using query optimization and indexing.

Nevertheless, vertical scaling has limitations. Notwithstanding the fact that the database can always be scaled up, this approach has limits.

### 6.4.2 Read Scaling and Replication
The proposed architecture already takes into account PostgreSQL replication of primary/replica nature for availability purposes.

In cases where the application allows, read replicas could be used for distributing some read workloads.

The architecture concept is then as follows:

- PostgreSQL primary: writes and transactions requiring consistency;
- PostgreSQL replica: selected read transactions where replication lag is acceptable.

Some of the candidates for read replicas could be reporting or historic queries that do not require up-to-date transactional state.

Queries like driver allocation, payments or trip state check, however, need to stay at the authoritative transactional database.

Read replicas would reduce the read load from the primary, but at the same time, it creates additional complexity, including possible lag of replicas.

### 6.4.3 Data Partitioning
In case the individual tables within PostgreSQL get larger, table partitioning might be taken into consideration before implementing database sharding at an application level.

The `Trip` table may be a possible candidate for future partitioning due to accumulation of trips records constantly and the natural association of most historical queries with time periods.

For instance, a possible range partitioning might be based on trip dates.

However, partitioning may make the management of the data easier and may positively affect some queries and maintenance operations depending on the partitioning strategy.

Nevertheless, partitioning adds complexity both to schema and operations and should be only applied after measuring the gain from such an approach.

### 6.4.4 PostgreSQL Scaling Approach
In fact, the first PostgreSQL approach does not provide for horizontal scaling of transactional write operations across multiple database nodes.

It would make transaction coordination and consistency management more complicated and complicate application logic as well.

The scaling sequence should be the following:

1. optimize queries, indexes and schema;
2. scale vertically the PostgreSQL instance when required;
3. utilize replicas for proper read load;
4. assess table partitioning at higher volumes of data;
5. assess more sophisticated horizontal scaling when the previous methods appear to be insufficient.

This careful sequence is determined by the fact that PostgreSQL acts as the authoritative transactional database of the platform.

## 6.5 MongoDB Scalability Strategy
MongoDB deals with operational loads that have write rates and data growth that might be much greater than those of transactional load.

This way, the scaling approach needs to include both vertical and horizontal options.

### 6.5.1 Vertical Scaling

Similar to PostgreSQL, the MongoDB setup could first be scaled vertically through increased CPU power, memory, storage capacity, or performance.

Proper indexes and queries would need to be identified beforehand, too.

Vertical scaling is a straightforward option for prototyping and small loads, but it will ultimately become constrained by the resources of a single node.

### 6.5.2 Replica Sets
In the targeted system design, there will be a MongoDB replica set in place to not depend on just one database server.

Replication mainly enhances availability and redundancy.

In cases depending on consistency needs and application setup, certain read queries could be fulfilled by replica-set nodes.

But replication does not share the entire dataset across nodes; instead, each replica holds a copy of the replicated data.

Hence, replication does not address the problem of unbounded storage needs or write scalability.

As explained in Section 5, neither should replication be taken to be an alternative to backup.

### 6.5.3 Horizontal Scaling through Sharding
Should the operational collections of MongoDB exceed the capacity and/or throughput that a single replica set is able to efficiently serve, then sharding may be implemented.

Because sharding splits the documents into several shards, this gives the means to horizontally scale both the storage and the workload.

The `driver_locations` collection is most likely to be sharded in the future due to the high amount of writes expected from many active drivers.

Another possible option to be sharded is `trip_events` collection, should the amount of events increase significantly.

A good choice of a shard key is an important aspect in the design.
A bad shard key may lead to unbalanced data and/or workload distribution and make horizontal scaling less effective.

For this reason, the project does not specify the exact shard key until the representative workload measurements are performed.

Properties that could be considered in a future implementation include driver ids, trip ids, timestamps or some compound keys depending on the queries used predominantly.

Sharding may thus be treated as a target scalability solution but not a requirement for the initial prototype.

### 6.5.4 MongoDB Scaling Approach
The MongoDB scaling strategy that I would recommend would be:

1. optimizing documents, queries, and indexes;
2. scaling up the MongoDB platform vertically where applicable;
3. creating a replica set for reliability and backup purposes;
4. using proper retention strategies for operational data;
5. monitoring collection size, write rate, and query performance; and
6. implementing sharding when the workload becomes too large for a single replica set.

This way you do not make your database unnecessarily complicated until it is required by the workload.

## 6.6 Elasticity in the Target Architecture
Scalability and elasticity are similar and yet different concepts.

Scalability means the ability of the system to deal with growing workload by expanding resources.

Elasticity means the ability to adapt those resources according to demand changes.

Cloud-oriented target architecture, discussed in section 4, is expected to demonstrate higher level of elasticity compared to the local prototype.

Django application layer seems to be the most obvious choice for horizontal scalability, as new application instances could be added or removed depending on the demand.

More attention needs to be paid to the question of database elasticity, since databases store stateful data and any changes in database topology could have implications for replication, consistency and performance.

In the case of PostgreSQL resource scaling is likely to be less radical, and vertical scaling and read replicas would be used depending on demand.

As for MongoDB, the new capacity might be acquired using replica-set resources or shards eventually.

Therefore, the project does not assume automatic or uniform resource scaling of all components.

## 6.7 Technical Considerations and Trade-offs

| Strategy | Advantages | Trade-offs |
|---|---|---|
| Query/index optimization | Can improve performance without additional infrastructure | Requires workload analysis; excessive indexes increase write/storage cost |
| Vertical DB scaling | Simple architecture; no data distribution | Finite capacity; larger instances may cost more |
| PostgreSQL read replicas | Reduces selected read load on primary; improves redundancy | Replication lag; additional infrastructure; not appropriate for all consistency-sensitive reads |
| PostgreSQL partitioning | Improves manageability of large tables; may benefit suitable queries | More complex schema/maintenance; benefit depends on workload |
| MongoDB replica set | Availability and redundancy | Replicates rather than divides dataset; does not by itself solve storage/write scaling |
| MongoDB sharding | Horizontal storage and workload distribution | Greater operational complexity; shard-key choice is critical |
| Django horizontal scaling | Application capacity can follow demand | More DB connections and infrastructure coordination |
| Cloud elasticity | Resources can be adjusted to workload | Cost can vary; requires monitoring and scaling policies |

Any scaling solution is useless without taking into account its impact on other parts of the system.

For instance, the use of indexing might make reading faster, however, it would increase storage usage and add more overhead to writes.

In a similar fashion, setting up PostgreSQL read replicas would decrease the number of reads to the primary server, although replication lag means that all queries cannot be sent to the replicas.

Sharding in MongoDB provides better scalability, however, it adds distributed system complexity and requires the selection of a good shard key to ensure appropriate data and workload distribution.

Thus, the proposed approach emphasizes the necessity to start with a less distributed solution and then scale incrementally, using bottlenecks measurement.

## 6.8 Scalability Validation in Iteration 2
The scalability choices discussed in the above section are design plans as opposed to actual production requirements.

In Iteration 2, the prototype will be used to gather workload and performance metrics that will help to confirm or fine tune the above mentioned scalability decisions.

The expected results of the evaluations include:

- Table size in PostgreSQL database and data growth;
- Collection size in MongoDB database and data growth;
- Representative query response time;
- Write throughput of operational workloads in MongoDB;
- Effectiveness of indexes in queries;
- Database CPU and Memory usage when possible;
- Number of database connections;
- Behavior of the system under increasing synthetic load;
- Bottlenecks of the system under increased synthetic load.

Synthetic data sets may be created to emulate growth but not to claim that these amounts of data reflect real production loads.

These results will be used to compare the assumptions made in Iteration 1 and see whether vertical scaling, replication, partitioning or sharding makes sense in our case.

## 6.9 Scalability and Elasticity Summary
The Ride-Hailing Platform requires distinct strategies for scaling transactional and operational workloads.

PostgreSQL hosts the definitive transactional state; therefore, the priority is placed on consistency and carefully planned scaling.
The first step of the recommended strategy involves query and index optimization, then vertical scaling, using replicas for appropriate read workloads and partitioning, when appropriate. Distribution of transactional writes horizontally is not recommended at the initial stage due to extra complexity of consistent scaling.

MongoDB, according to expectations, will see more write operations and data growth especially in terms of driver location tracking and trip events. Its initial scaling strategy includes optimization and vertical scaling as well as replica sets for availability and sharding for horizontal storage and workload distribution in the future.

Django layer can be scaled horizontally using the load balancer as described in Section 4, while the databases will be scaled more
conservatively due to persistence and consistency requirements.

The general scaling strategy is incremental: optimize, measure the actual workload, scale up if needed, and use distributed database strategies only after other scaling methods are not applicable anymore.

Iteration 2 will provide workload measurements and scalability testing to verify these assumptions.

# 7. Iteration 2 — Implemented Solution Overview

Sections 1–6 describe the solution proposed in Iteration 1. This section summarises what was actually built in Iteration 2, how it differs from the proposal and why. Sections 8–13 give the details and the evidence.

## 7.1 Implemented Environment and Differences from the Proposed Architecture

The prototype runs locally with Docker Compose. As allowed by the project requirements, no complete application or graphical interface was built: Python scripts act as the application client for seeding, representative operations, tests, backups and the recovery drill.

| Component | Proposed in Iteration 1 (Section 4) | Implemented in Iteration 2 | Justification |
|---|---|---|---|
| Application layer | Django backend (REST API), several instances behind a load balancer, deployed on Azure Container Apps | No Django application. Python scripts (psycopg 3, PyMongo) connect to both DBMSs with the application account `tvde_app` and the other database accounts | The requirements accept scripts as the means of demonstrating database operations. Django remains the target application layer; its role is played by the scripts that use the application account (Section 10.3) |
| Relational DBMS | Azure Database for PostgreSQL, primary and replica(s) | PostgreSQL 17.12, single instance, container `tvde_postgres`, database `tvde` | Local, reproducible environment; replication and high availability are optional in Iteration 2 |
| Non-relational DBMS | Azure Cosmos DB for MongoDB, replica set, sharding considered | MongoDB 8.0 Community Edition, standalone, WiredTiger, container `tvde_mongodb`, database `tvde_operations` | Same reasons. Consequences of the standalone Community deployment: no multi-document transactions across the seeding batches (Section 8.5.5), no native auditing (Section 11.3), no oplog-based backup (Section 12.10) |
| Deployment | Cloud (Microsoft Azure) | Windows 11 laptop, Docker Desktop with WSL 2, named volumes `postgres_data` and `mongo_data` (hardware in Section 9.2.1) | The cloud deployment remains the justified target (Section 4.5); the requirements allow local or container deployment |
| Network exposure | Private network, no public database access, TLS required | Ports published only on `127.0.0.1`; Docker bridge network; no TLS | Section 10.7 and 10.8 |
| Backup | Logical dumps, WAL archiving and PITR for PostgreSQL; snapshots or continuous backup for MongoDB; separate encrypted storage | `pg_dump --format=custom` and `mongodump --archive --gzip`, restored and validated in separate databases; files kept on the host disk | Section 12.2 |
| Logging and monitoring | Azure Monitor and Application Insights | Native server logs (Docker `json-file` driver with rotation), PostgreSQL audit trigger, MongoDB profiler and instrumented audit collection | Section 11 |
| Scalability | Vertical scaling, read replicas, partitioning, sharding (plan) | Not implemented (optional in Iteration 2). Section 9 provides the measured baseline: index effects, write overhead, storage cost and server settings | The revised plan in Appendix B (load scenarios, growth estimates and thresholds) replaces Section 6 as the design reference |

**Versions.** The Compose file uses the image tags `postgres:17` and `mongo:8.0`, which are not pinned to a patch version. The stored evidence was generated with PostgreSQL 17.12 and MongoDB 8.0.38 (Sections 8 and 9) and MongoDB 8.0.40 (Section 10).

## 7.2 Data and Operations per DBMS and Cross-Database Identification

| DBMS | Data | Main operations |
|---|---|---|
| PostgreSQL (`tvde`) | `passenger`, `driver`, `vehicle`, `driver_vehicle`, `trip`, `payment`, `rating`; audit table `audit_records` | Trip creation, atomic driver assignment (`assign_trip()`), status changes, trip completion with payment registration, trip history, revenue and rating reports |
| MongoDB (`tvde_operations`) | `driver_locations`, `trip_events`, `notifications`; audit collection `audit_records` | Driver location updates, search for available drivers nearby, last known location, trip event timelines, notification inbox, operational analytics |

PostgreSQL is the authoritative source for passengers, drivers, vehicles, trips, payments and ratings, as decided in Section 3.4.

**Identification of related data.** MongoDB documents refer to PostgreSQL rows through their `BIGINT` primary keys: `driver_locations.driver_id`, `trip_events.trip_id`, `notifications.recipient_type` with `recipient_id`, and the optional `notifications.related_trip_id` (Section 8.4).

**Duplicated data.** No mutable business entity is stored in both DBMSs. The only derived data are the timestamps of `trip_events`, which are generated from the lifecycle timestamps of the corresponding PostgreSQL trip. PostgreSQL remains authoritative for these values. Their consistency is checked by `scripts/validate_data.py` (event type and timestamp checks, Section 8.6.3).

**Consistency mechanisms and limitations.** References are created from existing PostgreSQL keys, verified afterwards by `validate_data.py`, and preserved in backups by the backup and restore order (Section 12.4). No distributed transactions are used, so a failure between the two DBMSs can leave PostgreSQL committed and MongoDB incomplete (Section 8.9.1).

## 7.3 Dataset Profiles Used in Each Section

Three reproducible dataset profiles are available (Section 8.5.3). Each set of results was produced with the following profile:

| Section | Dataset profile | Trips | Driver locations |
|---|---|---:|---:|
| 8 – Schema and seeding (counts, sizes, integrity tests) | `minimum` | 10,000 | 40,000 |
| 9 – Query testing and tuning | `recommended` | 50,000 | 200,000 |
| 10 – Security and access management | `recommended` | 50,000 | 200,000 |
| 11 – Logging and auditing | `recommended` | 50,000 | 200,000 |
| 12 – Backup and recovery (backup `20261213T022730Z`) | `recommended` | 50,000 | 200,000 |
| 13 – Recovery drill (same backup) | `recommended` | 50,000 | 200,000 |

## 7.4 Changes from Iteration 1

| Area | Iteration 1 proposal | Iteration 2 implementation | Justification | Details |
|---|---|---|---|---|
| Application layer | Django backend | Python scripts; Django not implemented | A complete application is not required; the scripts exercise the same database operations | 7.1 |
| Enforcement of business rules | Application logic, reinforced by the database "whenever appropriate" | CHECK constraints, six trigger functions and the conditional-update function `assign_trip()` in PostgreSQL | Rules such as "rating only for completed trips" and valid status transitions cannot be expressed with row-level CHECK constraints alone | 8.2.5 |
| Trip cancellation | Allowed "from an eligible state" (not defined) | Allowed from `REQUESTED`, `DRIVER_ASSIGNED` and `DRIVER_ARRIVING`; `COMPLETED` and `CANCELLED` are terminal; no direct reassignment | Simple rule that can be enforced by a trigger | 8.2.5 |
| Notifications | "Potentially" in MongoDB (Section 2.3.1) | Implemented as a MongoDB collection with JSON Schema and expression-based validation | Flexible, high-volume operational data, independent of the transactional core | 8.3.4 |
| MongoDB validation | Required fields | `validationLevel: "strict"`, `validationAction: "error"`, geographic bounds and read/creation timestamp coherence; `event_type` is not enumerated | Keeps the event model extensible; event semantics are checked by `validate_data.py` | 8.3.5 |
| Indexing | Planned for Iteration 2 | 5 PostgreSQL indexes (2 partial) and 4 MongoDB indexes (including a compound `2dsphere` index) | Chosen from measured query plans | 9.4 |
| Database accounts | Least privilege, separate administrative and application accounts | Accounts `tvde_admin`, `tvde_app`, `tvde_support`, `tvde_backup`; NOLOGIN owner `tvde_owner`; replacement `pg_hba.conf` | Dedicated backup account and owner role were added; the image's local `trust` rules were found during implementation | 10.3, 10.10 |
| Audit storage | Not part of the data model | `audit_records` table (trigger on `payment`) and `audit_records` collection (instrumented client) | Required audit trail; MongoDB Community has no native auditing | 11 |
| MongoDB backup format | `mongodump --out` (folder) | `mongodump --archive --gzip` (single file) | One file is easier to copy, hash and restore under another database name | 12.2 |
| Backup order across DBMSs | Restore PostgreSQL before MongoDB | Backup MongoDB first, then PostgreSQL; restore PostgreSQL first, then MongoDB | Every identifier in the MongoDB backup exists in the later PostgreSQL backup | 12.4 |
| Backup retention | Daily, weekly and monthly copies | `prune --keep 7` (seven most recent backups); no scheduler | Simplified prototype; weekly and monthly copies remain proposed | 12.9 |
| Synthetic data distribution | — | Active-trip proportion reduced from 6% to 3% in the `minimum` profile | Number of active trips limited by the available driver–vehicle pairs | 8.5.4 |

## 7.5 Proposed vs Implemented and Tested Features

| Feature | Status | Evidence |
|---|---|---|
| Relational model with keys, constraints and triggers | Implemented and tested (18/18 tests) | 8.2, 8.6.1 |
| Document model with validators | Implemented and tested (19/19 tests) | 8.3, 8.6.2 |
| Cross-database reference validation | Implemented and tested at application level (24/24 and 27/27 checks) | 8.6.3 |
| Atomic trip assignment (`assign_trip()`) | Implemented and tested in a single session; concurrent sessions not tested | 8.2.5, 8.9.1 |
| Representative operations, indexing and server settings | Implemented and measured | 9 |
| Least-privilege accounts and permissions matrix | Implemented and tested (46/46 tests) | 10 |
| Encrypted database connections (TLS) | Proposed only | 10.8 |
| Diagnostic logging and audit trail | Implemented; MongoDB audit limited to instrumented paths | 11 |
| Logical backup, isolated restore and validation | Implemented and tested (30/30 checks) | 12 |
| WAL archiving and PITR (PostgreSQL); continuous backup (MongoDB) | Proposed only | 5.3.2, 5.4.2, 12.8 |
| Encrypted, separate backup storage | Proposed only | 5.5, 12.10 |
| Daily/weekly/monthly retention | Partly implemented (daily retention by count) | 12.9 |
| Incident response plan (4 scenarios) and controlled data-loss drill | Implemented; drill passed (5/5 checks) | 13 |
| Replication, high availability, partitioning, sharding, autoscaling | Proposed only (optional in Iteration 2) | 4.6, 6 |
| Cloud deployment on Microsoft Azure | Proposed only | 4.5 |
| Django application | Proposed only | 2.2.3, 4 |

# 8. Schema Implementation and Data Seeding

## 8.1 Implementation Environment

The goal of this phase is to create a working database environment by implementing the database models that were conceived in the first iteration and loading it with synthetic data in order to conduct database administration experiments.

In this prototype, polyglot persistence has been implemented using PostgreSQL, which acts as the definitive source of transactional and relational data, and MongoDB, which is the database that keeps operational and document-oriented data. The databases have been implemented using Docker containers.

| Component | Technology or configuration |
|---|---|
| Containerization | Docker Desktop |
| Container orchestration | Docker Compose |
| Relational DBMS | PostgreSQL 17.12 |
| Document-oriented DBMS | MongoDB 8.0.38 |
| PostgreSQL container | `tvde_postgres` |
| MongoDB container | `tvde_mongodb` |
| PostgreSQL database | `tvde` |
| MongoDB database | `tvde_operations` |
| PostgreSQL host endpoint | `127.0.0.1:5432` |
| MongoDB host endpoint | `127.0.0.1:27017` |
| Persistent storage | Docker named volumes: `postgres_data`, `mongo_data` |
| Data generation | Python, Faker, Psycopg, PyMongo, python-dotenv |
| Development and version control | Visual Studio Code, Git and GitHub |

The DBMS versions mentioned above are those returned by the containers running when collecting the evidence. The Compose file utilizes the images tagged as `postgres:17` and `mongo:8.0`; these could become different patched versions in subsequent deployments.

Containerization enables the group members to set up their own environments individually, without needing any VM or manual setup of the database servers. Named volumes allow persistence of the database data even if the container is restarted, while loopback-connected host ports restrict access from any outside host.

The credentials for the database are handled using environment variables in the `.env` file on the local machine. The `.env.example` file kept under version control acts as a template for the configurations but doesn’t reveal the credentials.


```mermaid
flowchart TB
    PY["Python seeding and validation scripts"]
    subgraph DC["Local Docker Compose environment"]
        PG["PostgreSQL 17<br/>tvde · 7 relational tables"]
        MG["MongoDB 8.0<br/>tvde_operations · 3 collections"]
        PV[("postgres_data")]
        MV[("mongo_data")]
        PG --- PV
        MG --- MV
    end
    PY -->|"Psycopg · localhost:5432"| PG
    PY -->|"PyMongo · localhost:27017"| MG
```

*Figure — Containerized implementation architecture for the TVDE platform.*

**Implementation and evidence:** [docker-compose.yml](../../docker-compose.yml), [requirements.txt](../../requirements.txt), [container status](../../evidence/schema_and_seeding/01_containers.txt), [persistent volumes](../../evidence/schema_and_seeding/03_volumes.txt), [PostgreSQL version](../../evidence/schema_and_seeding/05_postgresql_version.txt), [MongoDB version](../../evidence/schema_and_seeding/06_mongodb_version.txt).

## 8.2 PostgreSQL Schema Implementation

### 8.2.1 Final Relational Model

The relational schema of PostgreSQL contains all the seven entities created during Iteration 1 and forms the definitive data model that holds the essential transactional data for the TVDE system. Relational persistence was chosen for these entities since their relationships, identity constraints, and business rules need to be updated transactionally.

Physical schema exists in [01_schema.sql](../../database/postgresql/01_schema.sql). The schema that has been created is found in [08_postgresql_schema.sql](../../evidence/schema_and_seeding/08_postgresql_schema.sql).

### 8.2.2 Tables and Relationships

| Table | Responsibility |
|---|---|
| `passenger` | Passenger profiles, contact information and account status. |
| `driver` | Driver profiles, contact information, driving licence details and status. |
| `vehicle` | Registration, manufacturer, model, manufacturing year, passenger capacity and status. |
| `driver_vehicle` | Driver-vehicle associations, authorization validity periods and active status. |
| `trip` | Central transactional entity containing participants, coordinates, lifecycle timestamps, status and prices. |
| `payment` | Payment amount, method, status, provider reference and timestamps. |
| `rating` | Passenger and driver feedback, scores and optional comments associated with completed trips. |

The many-to-many association table named “driver_vehicle” is used for maintaining the association between drivers and vehicles along with the validity period of that association. The synthetic data contains one association for each pair of driver and vehicle; however, multiple associations can be maintained.

### 8.2.3 Primary and Foreign Keys

All tables use primary keys defined by the `BIGINT GENERATED BY DEFAULT AS IDENTITY`. The `BIGINT` type allows automatic identifier creation and expansion of the database in the future. Seven foreign keys establish referential integrity between tables.

| Parent entity | Child entity | Cardinality from parent to child | Parent references per child |
|---|---|---|---|
| Passenger | Trip | 1:0..N | 1 |
| Driver | Trip | 1:0..N | 0..1 |
| Vehicle | Trip | 1:0..N | 0..1 |
| Driver | DriverVehicle | 1:0..N | 1 |
| Vehicle | DriverVehicle | 1:0..N | 1 |
| Trip | Payment | 1:0..1 | 1 |
| Trip | Rating | 1:0..2 | 1 |

The trip can exist initially without any association for a particular driver and vehicle. Another restriction is that both fields should either be populated together or be null. The unique constraint on `payment.trip_id` ensures that only one entry is made for a particular trip in terms of payment, whereas `rating(trip_id, rater_type)` allows for one rating per participant type.

```mermaid
erDiagram
    PASSENGER ||--o{ TRIP : requests
    DRIVER o|--o{ TRIP : serves
    VEHICLE o|--o{ TRIP : uses
    DRIVER ||--o{ DRIVER_VEHICLE : authorized
    VEHICLE ||--o{ DRIVER_VEHICLE : linked
    TRIP ||--o| PAYMENT : has
    TRIP ||--o{ RATING : receives
```

*Figure — Relational entity relationships. A maximum of two ratings per trip is enforced by the composite unique constraint and the two permitted rater types.*

### 8.2.4 Integrity Constraints

Physical constraints involve both declarative constraints and other procedural constraints. The declarative constraints impose structural constraints in PostgreSQL itself, irrespective of the application using the database.

| Integrity mechanism | Implementation example | Purpose |
|---|---|---|
| Primary key | `trip.trip_id` | Uniquely identifies each trip. |
| Foreign key | `trip.passenger_id` | Prevents trips associated with non-existent passengers. |
| NOT NULL | `trip.requested_at` | Ensures mandatory attributes are present. |
| UNIQUE | `passenger.email`, `vehicle.registration_number` | Prevents duplicate email addresses and registrations. |
| Composite UNIQUE | `rating(trip_id, rater_type)` | Prevents multiple ratings by the same participant type for a trip. |
| CHECK | `rating.score BETWEEN 1 AND 5` | Restricts ratings to the permitted range. |
| CHECK | Positive vehicle capacity and non-negative trip prices | Prevents physically or financially invalid values. |
| Geographic bounds | Latitude between -90 and 90; longitude between -180 and 180 | Prevents out-of-range coordinates. |
| Temporal constraints | `completed_at >= started_at` | Enforces chronological consistency when the corresponding timestamps exist. |
| Default values | Account status and creation timestamps | Provides consistent initial values. |

TIMESTAMPTZ is selected for temporal attributes to help interpret timestamps uniformly between the two systems. DECIMAL data types are used for monetary values to prevent binary floating point approximation issues.

### 8.2.5 Triggers and Business Rules

The business rules that cannot be fully enforced using row-level CHECK constraints and foreign key constraints are enforced using [02_constraints.sql](../../database/postgresql/02_constraints.sql), which defines six functions, six triggers and two more CHECK constraints.

| Function | Mechanism and responsibility |
|---|---|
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

## 8.3 MongoDB Schema Implementation

### 8.3.1 Final Document Model

Operational data having different record generation frequencies and heterogeneous meta-data are stored in MongoDB. The document-oriented approach used by MongoDB makes the evolution of operational structures independent of the relational schema used by PostgreSQL without transferring ownership of the trip status to MongoDB.

| Collection | Responsibility | PostgreSQL references |
|---|---|---|
| `driver_locations` | Historical driver locations and availability observations. | `driver_id` |
| `trip_events` | Operational events associated with the trip lifecycle. | `trip_id` |
| `notifications` | Passenger and driver notifications. | `recipient_id`, optional `related_trip_id` |

The collections and their validators are implemented in [01_collections.js](../../database/mongodb/01_collections.js) and [02_validation.js](../../database/mongodb/02_validation.js).

### 8.3.2 Driver Locations

Every document includes the driver identifier, GeoJSON Point, availability status, and timestamp. The available availability statuses are AVAILABLE, BUSY, and OFFLINE. The coordinates in GeoJSON are longitude and latitude, which is different from the usual order of latitude and longitude in geographic representation.

Structure of an illustrative document (synthetic example):

```javascript
{
    driver_id: NumberLong("12"),
    location: {
        type: "Point",
        coordinates: [-8.629105, 41.157944]
    },
    availability: "AVAILABLE",
    timestamp: ISODate("2026-10-26T08:00:00Z")
}
```

The validator requires exactly two numeric coordinates, with longitude between -180 and 180 and latitude between -90 and 90.

### 8.3.3 Trip Events

Each trip event is identified by the following information – trip id, event type, and event timestamp. Location data and metadata are optional and flexible. Events are created based on authoritative trips with their timestamps in PostgreSQL.

Seven event types that are created include – TRIP_REQUESTED, DRIVER_ASSIGNED, DRIVER_ARRIVING, TRIP_STARTED, TRIP_COMPLETED, TRIP_CANCELLED and PAYMENT_REGISTERED.

The local MongoDB document validator only validates the type `event_type` of each event as string but does not limit its values in any way. The generation of events of these types and their consistent timestamps is guaranteed by application level validation logic.

### 8.3.4 Notifications

Notifications include a recipient type, recipient ID, notification type, message, status, and creation time stamp. There may be a related trip ID and a read time stamp.

Recipient types include only PASSENGER or DRIVER, and notification statuses UNREAD or READ. An unread notification cannot have a read time stamp, but a read notification must have a proper read time stamp which should not be less than its creation time stamp.

Notification recipients will be created from PostgreSQL trip participant records.

### 8.3.5 Document Validation

MongoDB uses JSON Schema validation for document structure and BSON data types, combined with expression-based validation for additional geographic and temporal rules.

| Collection | Structural validation | Additional expression-based rules |
|---|---|---|
| `driver_locations` | Mandatory attributes, numeric identifier, GeoJSON Point, enumerated availability and BSON date. | Valid longitude and latitude limits. |
| `trip_events` | Mandatory trip identifier, string event type and timestamp; optional location and metadata. | A supplied non-null location must be a valid geographic Point. |
| `notifications` | Mandatory recipient, message, type, status and creation timestamp; enumerated recipient and status values. | Coherence between status, creation timestamp and read timestamp. |

The collections use `validationLevel: "strict"` and `validationAction: "error"`. Invalid ordinary inserts and updates are rejected. Local validators cannot establish references to entities in PostgreSQL.

**Evidence:** [created collections](../../evidence/schema_and_seeding/14_mongodb_collections.txt), [driver location validator](../../evidence/schema_and_seeding/15_mongodb_driver_locations_validator.txt), [trip event validator](../../evidence/schema_and_seeding/16_mongodb_trip_events_validator.txt), [notification validator](../../evidence/schema_and_seeding/17_mongodb_notifications_validator.txt).

## 8.4 Cross-Database Data Integrity

PostgreSQL and MongoDB have different data ownership concerns. The documents in MongoDB refer to relational data using PostgreSQL IDs rather than replicating the transactional data.

| MongoDB reference | PostgreSQL target |
|---|---|
| `driver_locations.driver_id` | `driver.driver_id` |
| `trip_events.trip_id` | `trip.trip_id` |
| `notifications.recipient_id` | `passenger.passenger_id` or `driver.driver_id`, depending on recipient type |
| `notifications.related_trip_id` | `trip.trip_id`, when supplied |

Native foreign keys cannot be set up among these separate databases. Cross-database integrity is hence achieved during creation through checking existing relational keys and later validating through [validate_data.py](../../scripts/validate_data.py). This script further checks whether the notification recipients belong to the respective trip participants.

### 8.4.1 Representative Cross-Database Example

Trip 433 was selected from the generated dataset to illustrate the relationship between the transactional payment record in PostgreSQL and operational events in MongoDB.

| PostgreSQL payment attribute | Recorded value |
|---|---|
| Trip identifier | 433 |
| Payment identifier | 361 |
| Amount | EUR 44.10 |
| Method | CARD |
| Status | PAID |
| Created at (UTC) | 2026-10-26 09:04:00 |
| Paid at (UTC) | 2026-10-26 09:05:18 |

The corresponding MongoDB events are:

| Trip identifier | Event type | Timestamp (UTC, 2026-10-26) |
|---:|---|---|
| 433 | TRIP_REQUESTED | 08:05:00 |
| 433 | DRIVER_ASSIGNED | 08:08:00 |
| 433 | DRIVER_ARRIVING | 08:12:30 |
| 433 | TRIP_STARTED | 08:17:00 |
| 433 | TRIP_COMPLETED | 09:04:00 |
| 433 | PAYMENT_REGISTERED | 09:04:00 |

However, the timestamp for the payment registration event is the same as that for the relational payment record creation and not that of the payment event. All six operations share the same trip ID, indicating the relationship between PostgreSQL transaction records and MongoDB operational records.

The example shows consistency in the generated records but does not mean consistent synchronization or transactions.

**Evidence:** [27_cross_database_trip_example.txt](../../evidence/schema_and_seeding/27_cross_database_trip_example.txt).

## 8.5 Synthetic Data Generation

### 8.5.1 Data Generation Tools

Synthetic data has been created through the use of Python. This data creation purposely generates connected entities instead of independently generated random data, allowing integrity, performance, and database administration testing to utilize these connections.

| Library | Responsibility |
|---|---|
| Faker | Fictional personal information using the Portuguese locale. |
| Psycopg | PostgreSQL connections and batch insertion. |
| PyMongo | MongoDB connections and batch document insertion. |
| python-dotenv | Environment-based configuration. |

| Script | Responsibility |
|---|---|
| [seed_config.py](../../scripts/seed_config.py) | Shared connection settings, random seeds, reference date, geographic areas and dataset profiles. |
| [seed_postgresql.py](../../scripts/seed_postgresql.py) | Generates relational records in dependency order. |
| [seed_mongodb.py](../../scripts/seed_mongodb.py) | Generates operational documents using existing PostgreSQL identifiers and trip data. |
| [seed_all.py](../../scripts/seed_all.py) | Coordinates PostgreSQL and MongoDB seeding. |

### 8.5.2 Reproducibility and Random Seed

A fixed seed value of 42 is used for PostgreSQL and a calculated seed value of 43 is used for MongoDB. Faker is setup to use the `pt_PT` locale and a fixed date value of 2026-11-01T00:00 UTC. Batch size used is 1,000 records.

This decreases variability of generation runs which are alike. Reproducibility is dependent upon like versions of the libraries, configurations, generation code and initial state of databases. Generated IDs from database sequences and MongoDB ObjectIDs, storage sizes and runtimes do not have to be alike between installations.

### 8.5.3 Dataset Volume

Three dataset profiles support different testing requirements.

| Profile | Passengers | Drivers | Vehicles | PostgreSQL trips | MongoDB driver locations |
|---|---:|---:|---:|---:|---:|
| Minimum | 2,000 | 300 | 300 | 10,000 | 40,000 |
| Recommended | 10,000 | 1,000 | 1,000 | 50,000 | 200,000 |
| Extended | 50,000 | 5,000 | 5,000 | 250,000 | 1,000,000 |

Profile Minimum has been chosen for the deployment and validation of the system’s integrity. This statement is supported by the number of entities created, such as 10,000 trips and 40,000 driver location objects, which meet the minimum number of entities needed.

Overall, the created data set contains **33,575 PostgreSQL records and 111,650 MongoDB documents**. The numbers of payments, ratings, events, and notifications have been calculated based on the created trips and not predefined.

### 8.5.4 Data Distribution

#### Trip lifecycle states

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

#### Payments and ratings

The dataset consists of 8,300 transaction entries, each transaction corresponding to a completed journey in the synthetic dataset, including CARD, CASH, MBWAY, and PAYPAL payment methods and PENDING, PAID, FAILED, and REFUNDED states.

The feedback generation process is probabilistic in nature and thus generates an unequal number of ratings for each completed journey.

| Rating score | Actual ratings |
|---:|---:|
| 1 | 228 |
| 2 | 376 |
| 3 | 1,201 |
| 4 | 3,698 |
| 5 | 6,872 |
| **Total** | **12,375** |

#### Geographic and temporal distribution

Synthetic geographical coordinates were produced near six urban Portuguese cities namely Porto, Lisbon, Braga, Aveiro, Coimbra and Faro. Historical request data are allocated to different days and hours with higher probabilities for generation during mornings and evenings.

Driver positions are connected to driver IDs and if applicable, to the period of trip assignment. The availability profile is:

| Availability | Documents |
|---|---:|
| BUSY | 25,706 |
| AVAILABLE | 12,146 |
| OFFLINE | 2,148 |
| **Total** | **40,000** |

Geographic observations and interpolated positions are synthetic, not actual road-network trajectories.

#### Operational events and notifications

Operational events are derived from the state and timestamps of the corresponding PostgreSQL trips.

| Event type | Actual documents |
|---|---:|
| TRIP_REQUESTED | 10,000 |
| DRIVER_ASSIGNED | 8,600 |
| DRIVER_ARRIVING | 8,500 |
| TRIP_STARTED | 8,450 |
| TRIP_COMPLETED | 8,300 |
| PAYMENT_REGISTERED | 8,300 |
| TRIP_CANCELLED | 1,200 |
| **Total** | **53,350** |

Every trip that is generated has a request event. The trips that are completed also have the other generated life cycle events and the payment registration event, whereas the rest of the trips only have the relevant events.

The generated notifications consist of 14,378 READ and 3,922 UNREAD documents, totaling 18,300 notifications.

All the distributions are intended for database testing purposes and not empirical statistics of any commercial TVDE services.

**Evidence:** [trip distribution](../../evidence/schema_and_seeding/20_postgresql_trip_distribution.txt), [payment distribution](../../evidence/schema_and_seeding/21_postgresql_payment_distribution.txt), [rating distribution](../../evidence/schema_and_seeding/22_postgresql_rating_distribution.txt), [event distribution](../../evidence/schema_and_seeding/24_mongodb_event_distribution.txt), [availability distribution](../../evidence/schema_and_seeding/25_mongodb_availability_distribution.txt), [notification distribution](../../evidence/schema_and_seeding/26_mongodb_notification_distribution.txt).

### 8.5.5 Seeding Execution Procedure

After setting up the containers, the local environment, the Python dependencies, and the PostgreSQL and MongoDB schema and validation scripts, the entire generation process can be done from the root of the repository:

```bash
python scripts/seed_all.py --profile minimum
python scripts/validate_data.py
```

```mermaid
flowchart TD
    A["Initialize empty schemas and validators"] --> B["Seed PostgreSQL"]
    B --> C["Read existing relational identifiers and trips"]
    C --> D["Seed MongoDB operational documents"]
    D --> E["Validate data and cross-database references"]
    E --> F["Collect database statistics"]
```

*Figure — Data generation and verification workflow.*

PostgreSQL should have been seeded before MongoDB as the operation requires relational identifiers to be present. Both scripts verify the presence of data to avoid duplicating any existing records.

PostgreSQL seeding operations are atomic whereas MongoDB seeds records in batches, however the standalone deployment does not allow for transactions that would cover all the operations of seeding. Failure of MongoDB seeding after PostgreSQL seeding completion would make it necessary to either recover or initialize the environment in order to reseed.

The `recommended` and `extended` profiles may be chosen via the same command line argument.

## 8.6 Data Validation

The verification phase consisted of the use of both positive and negative integrity tests together with post-seeding verification of the generated data set. Positive tests demonstrate that valid transactions are accepted, whereas negative tests demonstrate that invalid transactions are rejected or identified.

### 8.6.1 PostgreSQL Integrity Tests

Integrity testing at first checked rating eligibility, transition, authorization, valid and repeat trip assignments, duplicates, protection of old ratings, and transaction rollback. All ten tests were successful.

The second set of negative tests is located in [04_negative_tests.sql](../../database/postgresql/04_negative_tests.sql). The result was:

| ID (additional suite) | Test | Expected rejection mechanism | Recorded SQLSTATE | Result |
|---|---|---|---|---|
| T01 | Duplicate passenger email | UNIQUE constraint | 23505 | PASS |
| T02 | Non-existent passenger | Foreign key | 23503 | PASS |
| T03 | Rating score above maximum | CHECK constraint | 23514 | PASS |
| T04 | Negative vehicle capacity | CHECK constraint | 23514 | PASS |
| T05 | Duplicate trip payment | UNIQUE constraint | 23505 | PASS |
| T06 | Rating a non-completed trip | Trigger exception | P0001 | PASS |
| T07 | Negative trip price | CHECK constraint | 23514 | PASS |
| T08 | Invalid trip timestamps | CHECK constraint | 23514 | PASS |

| Test suite | Executed | Passed | Failed |
|---|---:|---:|---:|
| Initial integrity tests | 10 | 10 | 0 |
| Additional negative tests | 8 | 8 | 0 |
| **Total test executions** | **18** | **18** | **0** |

These test transactions were rolled back so that the temporary modifications would not be retained. Extra test results show the expected SQLSTATE values for the violations.

There were also zero cases of invalid ratings, inconsistent payments, unauthorized assignments, and overlapping trips found after seeding SQL. There were no drivers assigned multiple trips.

**Evidence:** [13_integrity_tests.txt](../../evidence/schema_and_seeding/13_integrity_tests.txt), [28_postgresql_data_validation.txt](../../evidence/schema_and_seeding/28_postgresql_data_validation.txt), [30_postgresql_negative_tests.txt](../../evidence/schema_and_seeding/30_postgresql_negative_tests.txt).

### 8.6.2 MongoDB Validation Tests

Mandatory fields validation, BSON data type validation, enumerated values, geographic constraints, and notification status consistency have been verified by the integrity tests of MongoDB. All fifteen initial tests have passed.

The extended negative test suite is implemented in [03_negative_tests.js](../../database/mongodb/03_negative_tests.js).

| ID (additional suite) | Test | Recorded error code | Result |
|---|---|---:|---|
| T09 | Missing driver identifier | 121 | PASS |
| T10 | Invalid availability | 121 | PASS |
| T11 | Missing trip identifier | 121 | PASS |
| T12 | Missing notification recipient | 121 | PASS |

All four invalid document insertions were rejected with error code 121 (Document failed validation). Temporary documents associated with the initial tests were removed through targeted delete operations.

| Test suite | Executed | Passed | Failed |
|---|---:|---:|---:|
| Initial validation tests | 15 | 15 | 0 |
| Additional negative tests | 4 | 4 | 0 |
| **Total test executions** | **19** | **19** | **0** |

Post-seeding validation also found zero documents violating the installed validators in each of the three collections.

**Evidence:** [18_mongodb_integrity_tests.txt](../../evidence/schema_and_seeding/18_mongodb_integrity_tests.txt), [29_mongodb_data_validation.txt](../../evidence/schema_and_seeding/29_mongodb_data_validation.txt), [31_mongodb_negative_tests.txt](../../evidence/schema_and_seeding/31_mongodb_negative_tests.txt).

### 8.6.3 Cross-Database Consistency Tests

Validation script [validate_data.py](../../scripts/validate_data.py) checks both databases. It checks the data set size constraints, the business rules of the database, presence of drivers and trips, notification receivers and their associated trips, type of event and timestamp for events, timestamp for notifications, and missing and duplicate events and notifications.

| Validation category | Recorded result in standard execution |
|---|---|
| PostgreSQL business-rule checks | PASS; no violations reported |
| Minimum dataset volumes | PASS |
| Cross-database reference checks | PASS; no invalid references reported |
| Event consistency | PASS; no missing, unexpected, duplicate or timestamp-inconsistent generated events reported |
| Notification consistency | PASS; no invalid, missing, unexpected, duplicate or timestamp-inconsistent generated notifications reported |

Normal validation is executed using:

```bash
python scripts/validate_data.py
```

The negative cross-database test is executed using:

```bash
python scripts/validate_data.py --negative-test
```

For test T13, a structurally correct location document for MongoDB driver that contained an invalid PostgreSQL driver ID number 302 was intentionally inserted. It was accepted by MongoDB because all the local validation rules were satisfied. Afterward, the application-level validator found only one invalid driver location reference. The temporary document was deleted, and the final check revealed no other invalid driver locations.

| Validation execution | Checks executed | Passed | Failed | Overall result |
|---|---:|---:|---:|---|
| Standard dataset validation | 24 | 24 | 0 | PASS |
| Validation including T13 and cleanup | 27 | 27 | 0 | PASS |

The two automated executions share common validations and cannot be summed up as separate test cases. The temporary fail encountered in T13 refers to the expected validation for the inconsistency that was intentionally introduced into the database.

These findings indicate consistency in the test dataset and the ability of the validator to validate the orphan reference that was intentionally introduced. These do not prove native cross-database referential integrity and consistency in concurrent processing.

**Evidence:** [32_cross_database_validation.txt](../../evidence/schema_and_seeding/32_cross_database_validation.txt), [33_cross_database_negative_test.txt](../../evidence/schema_and_seeding/33_cross_database_negative_test.txt).

## 8.7 Database Statistics

### 8.7.1 Record Counts

The counts of records were determined directly from the PostgreSQL and MongoDB servers using SQL COUNT statements and MongoDB countDocuments operations. The expected counts given below represent the minimum profile as per the seeding configuration and statistics script.

| DBMS | Table/collection | Expected records (minimum) | Actual records |
|---|---|---:|---:|
| PostgreSQL | passenger | 2,000 | 2,000 |
| PostgreSQL | driver | 300 | 300 |
| PostgreSQL | vehicle | 300 | 300 |
| PostgreSQL | driver_vehicle | 300 | 300 |
| PostgreSQL | trip | 10,000 | 10,000 |
| PostgreSQL | payment | 8,300 | 8,300 |
| PostgreSQL | rating | approximately 12,450 | 12,375 |
| **PostgreSQL total** | | **approximately 33,650** | **33,575** |
| MongoDB | driver_locations | 40,000 | 40,000 |
| MongoDB | trip_events | 53,350 | 53,350 |
| MongoDB | notifications | 18,300 | 18,300 |
| **MongoDB total** | | **111,650** | **111,650** |

The expected number of ratings is simply an approximation of 1.5 ratings per trip taken. The observed difference in 75 ratings is in line with the probability distribution involved in collecting feedback.

Both sets of figures meet the minimum set of data criteria. The results from the distributions and the validations prove that the data created is correlated and not random.

**Evidence:** [19_postgresql_dataset_counts.txt](../../evidence/schema_and_seeding/19_postgresql_dataset_counts.txt), [23_mongodb_dataset_counts.txt](../../evidence/schema_and_seeding/23_mongodb_dataset_counts.txt).

### 8.7.2 Database and Collection Sizes

Storage measures for PostgreSQL were obtained by pg_database_size, pg_table_size, pg_indexes_size, and pg_total_relation_size. Storage measures for MongoDB include logical document size, collection storage space, index storage space, and total storage space allocated.

Database level measurements that were recorded on 2026-12-03 00:25:14 UTC were:

| DBMS | Storage metric | Recorded size (MiB) |
|---|---|---:|
| PostgreSQL | Total database size | 13.459 |
| MongoDB | Logical document data | 19.285 |
| MongoDB | Allocated collection storage | 4.676 |
| MongoDB | Index storage | 1.492 |
| MongoDB | Total allocated storage | 6.168 |

| DBMS | Table/collection | Actual records | Logical MiB | Storage MiB | Index MiB | Total MiB |
|---|---|---:|---:|---:|---:|---:|
| PostgreSQL | passenger | 2,000 | N/A | 0.273 | 0.312 | 0.586 |
| PostgreSQL | driver | 300 | N/A | 0.078 | 0.117 | 0.195 |
| PostgreSQL | vehicle | 300 | N/A | 0.055 | 0.047 | 0.102 |
| PostgreSQL | driver_vehicle | 300 | N/A | 0.047 | 0.016 | 0.062 |
| PostgreSQL | trip | 10,000 | N/A | 1.570 | 0.234 | 1.805 |
| PostgreSQL | payment | 8,300 | N/A | 0.828 | 0.391 | 1.219 |
| PostgreSQL | rating | 12,375 | N/A | 1.039 | 0.727 | 1.766 |
| MongoDB | driver_locations | 40,000 | 5.939 | 1.770 | 0.777 | 2.547 |
| MongoDB | trip_events | 53,350 | 9.541 | 2.074 | 0.523 | 2.598 |
| MongoDB | notifications | 18,300 | 3.805 | 0.832 | 0.191 | 1.023 |

All numbers are in MiB (1 MiB = 1,048,576 bytes). Independent rounding of individual components does not result in exact sums. PostgreSQL total size of all relations in a database is not simply a sum of seven table sizes presented here and includes database-level objects. In relational tables, `trip` and `rating` are the two largest tables by total relation size.

Within the NoSQL collections, `trip_events` and `driver_locations` are the two collections which take up the largest space. These values represent a base value for further indexing, performance and backups/restore experiments. It does not prove anything about which particular database is storage-efficient since they store information differently and have different data storage mechanism.

**Measure note:** The statistics output above was recorded with the label `recommended`, but its record counts correspond to the `minimum` profile. Section 8.7.1 uses the expected values of the `minimum` profile, and the numbers above are the values recorded at the time, not regenerated. To repeat this evidence with the correct profile label, run:

```bash
python scripts/database_stats.py --profile minimum
```

The statistical script will provide exports in CSV, JSON, and Markdown formats. The output from the console of the script can be saved in the TXT format. New measurements must be added along with the measurement date.

**Implementation and evidence:** [database_stats.py](../../scripts/database_stats.py), [40_database_statistics.txt](../../evidence/schema_and_seeding/40_database_statistics.txt), [41_database_statistics.json](../../evidence/schema_and_seeding/41_database_statistics.json), [42_database_statistics.csv](../../evidence/schema_and_seeding/42_database_statistics.csv), [43_database_statistics.md](../../evidence/schema_and_seeding/43_database_statistics.md).

## 8.8 Changes from Iteration 1

The execution kept all the seven relationships, three operational sets and database ownership roles suggested in Iteration 1. Iteration 2 converted the model into actual database schemes, generator programs and ensured the mechanisms of integrity.

| Aspect | Iteration 1 | Iteration 2 |
|---|---|---|
| Relational model | Conceptual and logical design | Physical implementation of seven tables |
| MongoDB model | Proposed document structures | Three collections with structural and expression-based validators |
| Referential integrity | Defined entity relationships | Explicit PostgreSQL primary keys, foreign keys and uniqueness constraints |
| Business rules | Conceptual integrity requirements | CHECK constraints, triggers and transactional assignment function |
| Trip lifecycle | Defined status transitions | Controlled status updates, temporal consistency and simplified cancellation policy |
| Cross-database integrity | Application-level responsibility | Generation from existing SQL references and automated consistency checks |
| Data generation | Proposed testing dataset | Reproducible generation with three workload profiles and adjusted state distributions |
| Data validation | Planned validation mechanisms | Executed positive and negative integrity tests |
| Storage analysis | Design stage | Recorded database, table, collection and index measurements |
| Deployment | Proposed prototyping environment | Operational Docker Compose environment with persistent volumes |

The physical model incorporates implementation-dependent considerations such as cancellation prior to the beginning of the trip, absence of direct reassignments, temporal reference point for data creation, and capacity-constrained assignment of active trips.

## 8.9 Limitations and Conclusions

### 8.9.1 Limitations

The current prototype meets the conditions of the validated scheme and dataset; nonetheless, the following shortcomings must be kept in mind when scaling the system:

- **Cross-database atomicity:** MongoDB works on its own. There is no native foreign keys enforcement or distributed transaction mechanism for cross-database references. There will be a situation where the failure in seeding MongoDB might lead to committed data in PostgreSQL with only partial MongoDB collections.
- **Concurrency:** Atomic function to make a trip assignment doesn’t allow to make duplicate assignment of the trip using this function. This is not a guarantee of making sure that a single driver or a single vehicle is not assigned to two separate active trips simultaneously. It does not assure atomicity of the assignment operation; dataset checks provide record consistency, not atomicity. Independent sessions are required to test this case.
- **Authorization update:** Driver-Vehicle authorization is done while writing relevant trip data. Further alterations in driver-vehicle association might affect validity of such operations.
- **Business rules:** Cancellation and assignment constraints are easier. Payment entry is limited to trips already generated by the generation process, but there is no such cross-table business rule enforced by a dedicated payment trigger in the schema. MongoDB event type validator ensures that field is of correct BSON data type, and semantics of events are validated separately by Python validator.
- **Synthetic realism:** Geolocation data points used are artificial and do not reflect any real world route or commercial ride hailing service data points.
- **Validation scope:** It is important to validate on top of stable data. Repeatable-read transaction from PostgreSQL is not a single snapshot for PostgreSQL and MongoDB.
- **Reproducibility and measurement:** Sizes of data points in bytes and identifying fields can be different depending on particular installation. LARGER dataset profiles exist too, but do not constitute validated minimum profile yet.

More experiments on concurrency, performance, security, availability, auditing, backup and restore follow this implementation and are part of database administration tasks that come next.

### 8.9.2 Conclusion

Schema implementation and data seeding resulted in the development of an operational Polyglot Persistence system suitable for the proposed TVDE solution.

Implemented solution is based on seven PostgreSQL tables and three MongoDB collections that store 33,575 relational records and 111,650 operational documents respectively. The minimum size requirements have been met by means of generation of 10,000 trips and 40,000 driver locations documents.

All integrity tests conducted against the created PostgreSQL and MongoDB datasets yielded the anticipated result: 18 PostgreSQL test suites and 19 MongoDB tests succeeded. Automated dataset validation checked 24 assertions and all of them were successfully fulfilled. Test suite which contained intentionally introduced invalid cross-database references was also successful with 27 of all checks fulfilled, including detection, removal and finally checking of that reference itself.

Those observations prove the adequateness of the created integrity controls for the mentioned cases as well as consistency of the created datasets. In combination with storage baseline and reproducible dataset generation, created DBMS serves as a basis for further database administration tasks during Iteration 2.

# 9. Query Testing and Server Tuning

## 9.1 Scope and Artefacts

This section documents the representative operations implemented for each DBMS, the performance analysis of selected queries before and after indexing, and the evaluation of server configuration settings.

| Artefact | Purpose |
|---|---|
| `database/postgresql/05_operations.sql` | 7 PostgreSQL operations with correctness checks (writes rolled back) |
| `database/mongodb/04_operations.js` | 8 MongoDB operations with correctness checks (writes reverted) |
| `database/postgresql/06_indexes.sql` | 5 PostgreSQL secondary indexes (final schema) |
| `database/postgresql/07_drop_indexes.sql` | Removes them to reproduce the baseline |
| `database/mongodb/05_indexes.js` | 4 MongoDB secondary indexes (final schema) |
| `database/mongodb/06_drop_indexes.js` | Removes them to reproduce the baseline |
| `scripts/benchmark.py` | Measurement tool (phases `baseline`, `sizes`, `indexed`, `settings`, `--report`) |
| `evidence/query_tuning/` | Results (JSON), query plans, environment and `comparison.md` |

Execution instructions are in `instructions.md`, steps 9 and 13.

## 9.2 Test Environment and Measurement Procedure

### 9.2.1 Environment

| Component | Value |
|---|---|
| Host CPU | AMD Ryzen 7 5700U (8 cores / 16 threads, laptop, variable boost clock) |
| Host memory | 15.3 GiB |
| Storage | SK hynix BC711 512 GB NVMe SSD |
| Host OS | Windows 11 (10.0.26200) |
| Container runtime | Docker Desktop 29.10.1, WSL 2 kernel 6.6.87.2; 16 vCPUs and 7.4 GiB available to containers |
| PostgreSQL | 17.12 (`postgres:17` image), default configuration |
| MongoDB | 8.0.38 (`mongo:8.0` image), standalone, WiredTiger |
| Client | Python 3.14.3, psycopg 3.3.9, PyMongo 4.20.2, on the host, connecting to `127.0.0.1` |

### 9.2.2 Dataset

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

The whole dataset fits in memory in both DBMSs (PostgreSQL `shared_buffers` = 128 MB, MongoDB WiredTiger cache = 3,287 MiB). This shapes several results in Section 9.6.

### 9.2.3 Procedure

- **Workload.** Each query is executed with a fixed list of 10 parameter sets, drawn from the data with seed 42 (`random.Random(42 + salt)`). The same list is used before and after every change, so every comparison runs the same workload.
- **Runs.** 3 warm-up runs, then 10 measured runs of the full parameter list. The reported value is the time per execution. We report the median, interquartile range (IQR), min/max and standard deviation (all in `results.json`).
- **Cache state.** All tests use a **warm cache**, since the warm-up runs load the data into memory. A true cold-cache test is not reliable on Docker Desktop: the operating system cache inside the WSL 2 virtual machine is shared and cannot be flushed per container without privileged access. This is a stated limitation.
- **Client-side time** (Python `time.perf_counter`) includes the network round trip and result transfer. It is the main metric because it is available for both DBMSs.
- **Server-side time (PostgreSQL).** `EXPLAIN (ANALYZE, BUFFERS, SETTINGS)` gives execution and planning time plus buffers accessed. `EXPLAIN ANALYZE` adds timing overhead to every plan node, so for aggregation-heavy plans (P4) it can exceed the client time. psycopg automatic prepared statements were disabled (`prepare_threshold = None`), so each execution is planned with its actual parameters, like `EXPLAIN`.
- **Server-side diagnostics (MongoDB).** `explain("executionStats")` gives the winning plan, keys examined and documents examined. `executionTimeMillis` has whole-millisecond resolution, so it is only used for the slow queries.
- **Writes and repeatability.** Write workloads run inside a transaction that is rolled back (PostgreSQL) or are deleted afterwards (MongoDB). PostgreSQL runs `VACUUM trip` (not timed) after each batch, so every run starts from the same physical state. Record counts were checked to be unchanged after every phase.
- **Logging settings during measurements.** Default logging was in place: PostgreSQL `log_min_duration_statement = -1`, `log_statement = none`, `logging_collector = off`; MongoDB profiler level 0 (`slowms` 100). The auditing and logging configuration of Section 11 was not active.
- **Server settings** were changed one at a time, with indexes present. Changes were made per session (PostgreSQL `SET`) or at runtime (MongoDB `setParameter`), and the original values were restored automatically.

### 9.2.4 Measurement noise

The host is a laptop CPU with dynamic frequency scaling, running inside a virtual machine. The same unchanged query (P4: same plan, no index involved) measured a median of 40.1 ms in the baseline phase, 50.6 ms in the indexed phase and 38.4 ms in the settings phase. **Differences of up to about 25% between separate phases are therefore within environmental noise.** Only larger effects, or effects measured in the same session one after another (the settings experiments), and confirmed by plan or I/O changes, are treated as real.

## 9.3 Representative Operations

All operations are implemented in `05_operations.sql` / `04_operations.js`. Each script prints a `PASS`/`FAIL` line per operation. The last validation run gave **7/7 PASS (PostgreSQL)** and **8/8 PASS (MongoDB)**, with record counts unchanged afterwards.

### 9.3.1 PostgreSQL

| # | Operation | Type | Application purpose | Parameters | Expected result | Correctness check |
|---|---|---|---|---|---|---|
| P1 | Passenger trip history | Read (range + sort + limit) | "My trips" screen | `passenger_id` | ≤ 20 trips, newest first | Count = min(20, trips of passenger); no newer trip omitted |
| P2 | Weekly driver revenue ranking | **Non-trivial read** (join trip–payment, aggregation, date range) | Operations dashboard | `[week_start, week_end)` | Top 10 drivers by paid revenue | Revenue recomputed per driver with correlated subqueries; no driver outside the top 10 earns more |
| P3 | Pending requests in an area | Read (range + sort) | Dispatcher queue | latitude/longitude box (±0.02°) | ≤ 20 REQUESTED trips, oldest first | All rows match the filter; count = min(20, matches); no older match skipped |
| P4 | Top-rated drivers | **Non-trivial read** (3-table join, GROUP BY, HAVING) | Driver quality report | `min_ratings` (20) | 10 drivers with highest average passenger score | Average and count recomputed independently per driver |
| W1 | Create trip request | Write (INSERT) | Passenger requests a ride | passenger, coordinates, price | New trip in REQUESTED, no driver | Row exists with expected status |
| W2 | Assign driver (`assign_trip()`) | Write (conditional UPDATE) | Driver accepts the request | trip, driver, authorized vehicle | First call TRUE, second call FALSE | Status DRIVER_ASSIGNED; repeated assignment rejected |
| W3 | Complete trip and register payment | Write (UPDATE + INSERT, one transaction) | End of the ride | trip, final price, method | Trip COMPLETED, one PAID payment | Payment amount equals final price; exactly one payment |

W2 and W3 exercise the business rules of `02_constraints.sql`: the driver–vehicle authorization trigger, the status transition trigger (REQUESTED → DRIVER_ASSIGNED → DRIVER_ARRIVING → IN_PROGRESS → COMPLETED), and the timestamp CHECK constraints.

### 9.3.2 MongoDB

| # | Operation | Type | Application purpose | Parameters | Expected result | Correctness check |
|---|---|---|---|---|---|---|
| M1 | Trip event timeline | Read (equality + sort) | Trip detail / support view | `trip_id` | All events, chronological | Count = `countDocuments`; timestamps ascending |
| M2 | Unread notification inbox | Read (equality + sort + limit) | App notification list | `recipient_type`, `recipient_id` | ≤ 20 UNREAD, newest first | Count = min(20, unread); descending order; nothing newer omitted |
| M3 | Available drivers nearby | **Non-trivial read** (geospatial `$geoWithin` + time range) | Driver matching | point, reference time | AVAILABLE positions within 1 km in the last 30 min | Recomputed without the geo operator: time-window query plus distance filter in JavaScript |
| M4 | Average pickup time by hour | **Non-trivial read** (aggregation: `$match`, `$group`, `$arrayToObject`, `$dateDiff`) | Operations analytics | month interval | One row per hour: trips, average minutes | Total trips equals the intersection of `distinct()` trip_ids per event type |
| M5 | Last known driver location | Read (equality + sort + limit 1) | Show assigned driver on map | `driver_id` | Most recent location | Timestamp equals `$max` from an aggregation |
| W1 | Record driver location | Write (insertOne) | Periodic GPS update | location document | Accepted by validator | Document readable by `_id` |
| W2 | Mark inbox as read | Write (updateMany) | User opens notifications | recipient | All UNREAD → READ with `read_at` | No UNREAD left; modified count = previous unread count |
| W3 | Append trip event | Write (insertOne) | Trip state change | event document | Event in the timeline | Timeline count increases by one |

## 9.4 Index Design

### 9.4.1 PostgreSQL (`06_indexes.sql`)

The original schema only had primary keys and UNIQUE constraints. PostgreSQL does not index foreign-key columns automatically.

| Index | Definition | Supports | Justification |
|---|---|---|---|
| `idx_trip_passenger_requested` | `trip (passenger_id, requested_at DESC)` | P1, FK `trip.passenger_id` | Equality + sort column in index order |
| `idx_trip_driver_requested` | `trip (driver_id, requested_at DESC)` | Driver history, FK `trip.driver_id` | Avoids full scans on driver lookups and FK checks |
| `idx_trip_completed_at` | `trip (completed_at) WHERE status = 'COMPLETED'` | P2 | **Partial index**: reporting queries always filter `COMPLETED` |
| `idx_trip_requested_queue` | `trip (requested_at) WHERE status = 'REQUESTED'` | P3 | **Partial index** on the ~2% of trips still waiting (1,000 rows) |
| `idx_driver_vehicle_lookup` | `driver_vehicle (driver_id, vehicle_id, valid_from)` | W2 | Used by trigger `trg_validate_driver_vehicle` on every assignment |

After creation, `ANALYZE` refreshes the planner statistics. In production these indexes would be built with `CREATE INDEX CONCURRENTLY` so that writes are not blocked.

### 9.4.2 MongoDB (`05_indexes.js`)

| Index | Key | Supports | Justification |
|---|---|---|---|
| `idx_trip_timeline` | `{trip_id: 1, timestamp: 1}` | M1, W3, cross-DB checks | Equality + sort |
| `idx_recipient_inbox` | `{recipient_type: 1, recipient_id: 1, status: 1, created_at: -1}` | M2, W2 | ESR rule: Equality fields, then Sort field |
| `idx_driver_latest` | `{driver_id: 1, timestamp: -1}` | M5, cross-DB checks | Equality + sort + limit 1 |
| `idx_available_time_location` | `{availability: 1, timestamp: 1, location: "2dsphere"}` | M3 | Equality → Range → Geo; also enables `$near` |

The M3 index was chosen by comparing three designs (`evidence/query_tuning/m3_index_design_comparison.txt`):

| Candidate | Keys examined | Docs examined | ms / execution |
|---|---:|---:|---:|
| A `{location: "2dsphere", availability, timestamp}` (geo first) | 8,864 | 1 | 21.6 |
| **B `{availability, timestamp, location: "2dsphere"}`** | **7** | **1** | **3.2** |
| C `{timestamp: 1}` only | 12.5 | 12.5 | 3.2 |

A 1 km radius around a city centre still contains thousands of historical observations, so a geo-first index is not selective. B narrows by availability and time first. C has similar latency at this data volume, but it fetches every document in the time window and filters afterwards, so its cost grows with fleet density. B examines only the matching documents.

## 9.5 Results Before and After Indexing

Full results: `evidence/query_tuning/comparison.md`. Plans: `evidence/query_tuning/baseline/plans/` and `evidence/query_tuning/indexed/plans/`.

### 9.5.1 PostgreSQL

| Query | Baseline ms (IQR) | Indexed ms (IQR) | Speed-up (client) | Server execution ms | Buffers | Plan change |
|---|---:|---:|---:|---|---|---|
| **P1** | 7.31 (0.64) | 2.51 (0.07) | 2.9× | 6.116 → **0.074** (83×) | 982 → 6 | Seq Scan → Bitmap Index Scan `idx_trip_passenger_requested` |
| **P2** | 16.06 (0.93) | 11.16 (0.46) | 1.4× | 15.34 → 10.29 | 1,496 → 1,698 | Seq Scan on trip → Index Scan `idx_trip_completed_at` |
| **P3** | 15.54 (1.21) | 3.89 (0.09) | 4.0× | 13.13 → **1.03** (13×) | 982 → 633 | Seq Scan → Bitmap Index Scan `idx_trip_requested_queue` |
| P4 (control) | 40.13 (1.75) | 50.62 (2.16) | — | 47.28 → 49.73 | 1,648 → 1,648 | Unchanged (hash joins over full tables) |

Interpretation:

- **P1.** The server work fell from scanning all 982 pages of `trip` to 6 pages. The client time only fell 2.9× because about **2.4 ms per call is network round trip** through Docker Desktop's port forwarding, which no index can remove. The planner chose a bitmap scan plus a small sort instead of an ordered index scan, which is cheaper for about 5 rows per passenger.
- **P2.** This is the moderate case. A week holds about 7% of completed trips, so the index replaces the scan, but the nested loop into `payment` still reads about 1,700 pages (random access). Buffers *increase* while time decreases: fewer rows are processed, even though more individual pages are touched.
- **P3.** The partial index holds only the 1,000 REQUESTED trips (16 KiB), so the dispatch queue no longer depends on the 50,000-row table size.
- **P4** reads every passenger rating and joins all trips. No selective predicate exists, so a sequential scan with hash joins is the correct plan and **indexes do not help**. The 26% difference is the between-phase noise described in Section 9.2.4, with an identical plan and buffer count.

### 9.5.2 MongoDB

| Query | Baseline ms (IQR) | Indexed ms (IQR) | Speed-up | Docs examined | Keys examined | Plan change |
|---|---:|---:|---:|---|---:|---|
| **M1** | 154.92 (12.32) | 2.82 (0.17) | **54.9×** | 268,167 → 6 | 6 | COLLSCAN + SORT → IXSCAN, no sort |
| **M2** | 56.96 (2.28) | 2.81 (0.16) | **20.3×** | 92,000 → 4 | 4 | COLLSCAN + SORT → IXSCAN + LIMIT |
| **M3** | 128.11 (4.03) | 2.95 (0.19) | **43.5×** | 200,000 → 1 | 7 | COLLSCAN → IXSCAN (2dsphere compound) |
| M4 (control) | 291.93 (10.97) | 330.88 (11.25) | — | 268,167 → 268,167 | 0 | Unchanged |
| **M5** | 108.68 (4.22) | 2.65 (0.08) | **41.0×** | 200,000 → 1 | 1 | COLLSCAN + SORT → IXSCAN + LIMIT 1 |

Interpretation:

- Every selective query moved from reading the whole collection to examining exactly the documents returned (keys examined ≈ documents returned). The in-memory `SORT` stage disappeared because the index provides the order.
- Indexed latencies converge to about **2.7–3 ms**, which is the client round-trip floor of this environment (Section 9.6.2 shows the same floor for single inserts). Server time is below `executionTimeMillis` resolution (0 ms).
- **M4** matches two event types over a month (about 10% of the collection) and then groups by trip. An index on `{event_type, timestamp}` could reduce the documents read, but the `$group` over about 30,000 events would still dominate. We chose not to add a fifth index whose write cost applies to every event insert. The 13% difference is within between-phase noise.

### 9.5.3 Storage Cost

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

### 9.5.4 Effect on Write Operations

| Workload | Baseline ms | Indexed ms | Overhead |
|---|---:|---:|---:|
| PostgreSQL: INSERT 5,000 trip requests (rolled back) | 80.9 | 96.5 | **+19%** |
| MongoDB: insert_many 5,000 driver_locations | 89.0 | 156.8 | **+76%** |
| MongoDB: insert_many 5,000 notifications | 76.9 | 112.9 | **+47%** |

- PostgreSQL maintains 3 of the 4 trip indexes for each new request: passenger, driver (NULL keys are indexed too) and the REQUESTED queue. The partial `idx_trip_completed_at` is skipped because the inserted rows are not COMPLETED, which is a further benefit of partial indexes.
- `driver_locations` has the highest write volume of the platform (periodic GPS updates) and now carries two indexes, including a 2dsphere index. Computing geospatial index keys is the main cost. This trade-off is acceptable: matching (M3) and driver tracking (M5) became 40× faster. For a production fleet, the alternatives would be a TTL or capped collection for recent positions, or keeping only the latest position per driver in a separate collection.

## 9.6 Server Configuration Settings

All settings were measured in the same session, one after another, with indexes present (`evidence/query_tuning/settings/`).

### 9.6.1 PostgreSQL

| Setting | Original | Tested | Workload | Median ms (IQR) | Observation |
|---|---|---|---|---:|---|
| `work_mem` | 4MB | 64kB | P4 | 67.10 (2.20) | Hash join split into **32 batches** (spilled to disk): **+75%** |
| | | 4MB | P4 | 38.39 (1.87) | 1 batch, in memory |
| | | 32MB | P4 | 38.28 (10.45) | No change: peak hash memory is 2.2 MB, already below 4MB |
| `random_page_cost` | 4 | 4 | P2, 30-day windows | 12.60 (0.80) | Hash join + Seq Scan on payment |
| | | 1.1 | P2, 30-day windows | 10.39 (1.72) | Planner switches to **nested loop with index scans**: −18% |
| `max_parallel_workers_per_gather` | 2 | 0 / 2 / 4 | P4 | 43.14 / 40.11 / 39.80 | **No parallel plan in any case**: tables are below `min_parallel_table_scan_size` (8MB; trip = 7.7 MiB); differences are noise |
| `jit` | on (`jit_above_cost` 100000) | on (default) | P4 | 38.47 (1.21) | JIT not triggered (plan cost below threshold) |
| | | on, `jit_above_cost` = 0 | P4 | 50.09 (15.48) | JIT compiled 27 functions in **19 ms**: **+30%** |
| | | off | P4 | 40.55 (4.69) | Same as default |

Conclusions:

- **`work_mem`**: the default is sufficient for this dataset. Too small a value causes disk spills and a 75% slowdown, while a larger value gives nothing because the hash tables already fit. Since `work_mem` applies to each sort/hash operation in each connection, raising it globally is risky. The recommendation is to raise it only for a reporting role or session when the data grows.
- **`random_page_cost`**: the default (4) models spinning disks. On the NVMe SSD, 1.1 led the planner to prefer index access and gave a consistent 18% improvement. **Recommended change** for SSD storage.
- **`max_parallel_workers_per_gather`**: **no effect.** The planner does not consider parallel scans for tables below 8 MB. Parallel query only becomes relevant at the `extended` profile (250,000 trips).
- **`jit`**: **no benefit.** JIT compilation costs more than it saves for short OLTP and reporting queries at this size. The default threshold already prevents it, so keeping the default (or `jit = off` for the OLTP workload) is justified.
- `shared_buffers` was not tested because it requires a server restart and the whole database (40 MiB) fits in the default 128 MB. A restart-based experiment (for example 16MB vs 128MB with cold-cache runs) is proposed for a larger dataset.

### 9.6.2 MongoDB

| Setting | Original | Tested | Workload | Median ms (IQR) | Observation |
|---|---|---|---|---:|---|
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

Conclusions:

- **Query engine.** Running the whole M4 pipeline in the newer SBE engine was 14% faster, and the classic engine was the slowest. However, `internalQueryFrameworkControl` is an internal parameter, and in 8.0 the default (`trySbeRestricted`) deliberately limits SBE to selected query shapes. Enabling it for everything could cause regressions in queries that were not tested. The default is kept; the result supports upgrading or testing broader SBE use for analytics queries.
- **Sort memory limit.** Lowering the limit forces disk spills and slows the sort in proportion to the number of spills. The query is a full scan of the UNREAD notifications, which `idx_recipient_inbox` cannot serve because the query does not specify a recipient. The proper fix for a frequent query of this kind is an index that provides the order, not more memory. The default limit is kept.
- **Durability.** Waiting for the journal (`j:true`) costs 69% per insert. `journalCommitInterval` does not change latency for `j:false` writes, but it widens the window of possible data loss after a crash (up to 100 ms by default, up to 500 ms when raised). Driver locations are high-volume, replaceable operational data (PostgreSQL is authoritative), so `w:1, j:false` with the default interval is justified. `j:true` would be appropriate for data that cannot be regenerated.
- **Cache size.** The compressed data (22 MiB) fits even in a 256 MiB cache, so the cache size has no measurable effect at this volume. The test would become meaningful once the working set exceeds the cache (`extended` profile or a much smaller cache).

## 9.7 Summary and Limitations

- Selective lookups benefited the most: **20–55× faster in MongoDB** (from full collection scans to examining only the matching documents) and **13–83× less server execution time for the PostgreSQL lookups P1 and P3**. The weekly revenue report (P2) improved 1.4× on the client side (1.5× in server execution time). Client-side gains are smaller because about 2.5 ms of each call is a fixed round-trip cost.
- Queries that read most of the data (P4, M4) did not improve with indexes. This was expected and confirmed by unchanged plans.
- The cost is **+19% (PostgreSQL) and +47–76% (MongoDB) on bulk inserts**, and 3.9 MiB / 12.3 MiB of extra storage.
- Two configuration changes gave measurable improvements: `random_page_cost = 1.1` (PostgreSQL, −18%) and the SBE engine for aggregations (MongoDB, −14%, internal parameter, not applied). Too-small memory settings were shown to cause disk spills. Parallel query, JIT and the cache size had **no benefit** at this dataset size, for the documented reasons.
- **Limitations:**
  - Measurements use a warm cache on a single laptop running Docker Desktop. CPU frequency scaling causes up to about 25% variation between phases (Section 9.2.4).
  - Server-side MongoDB timings have millisecond resolution.
  - Settings were tested with a single client, so the effects of concurrency (for example `work_mem` multiplied by many connections, or lock contention while building indexes) were not measured.
  - Results should be repeated at the `extended` profile before production sizing.

# 10. Security and Access Management

## 10.1 Scope and Artefacts

This section documents how authentication and access control were configured in PostgreSQL and MongoDB following the principle of least privilege. It covers the separation between administrative and application access, the permissions matrix of each DBMS and the tests that show permitted operations succeeding and prohibited operations being rejected. It also describes credential handling, network exposure and the limitations of the local environment.

| Artefact | Purpose |
|---|---|
| `database/postgresql/08_security_roles.sql` | PostgreSQL roles, ownership, `REVOKE` from `PUBLIC` and grants (no passwords) |
| `config/postgresql/pg_hba.conf`, `pg_ident.conf` | PostgreSQL client authentication rules, mounted by `docker-compose.yml` |
| `scripts/security_setup.py` | Applies the SQL file, sets the PostgreSQL passwords and creates the MongoDB role and users |
| `scripts/security_tests.py` | Logs in with every account and runs the allowed/denied tests; writes the evidence |
| `.env.example` | Configuration template with placeholders for all accounts (no secrets) |
| `evidence/security/` | Test results (`*_access_tests.md`, `access_tests.json`) and catalog dumps of roles and privileges |

Execution instructions are in `instructions.md`, step 14.

## 10.2 Authentication

**PostgreSQL 17.** All passwords are stored as SCRAM-SHA-256 verifiers (`password_encryption = scram-sha-256`), and every remote connection must authenticate with SCRAM-SHA-256.

The official `postgres:17` image generates a `pg_hba.conf` that **trusts every connection made inside the container**: the Unix socket and `127.0.0.1` accept any role without a password. Only connections arriving through the Docker network require a password. With the original file, any role could log in through `docker exec` without credentials. The project now mounts its own `config/postgresql/pg_hba.conf` (activated with `-c hba_file=...`). Its rules are:

| Rule | Connection | Accounts | Method |
|---|---|---|---|
| 1 | Unix socket | `tvde_admin` only | `peer`, mapped from the container OS users `root`/`postgres` (`pg_ident.conf`) |
| 2 | Unix socket | all other accounts | `scram-sha-256` |
| 3 | TCP, replication | all | `reject` (replication is not used) |
| 4 | TCP | all | `scram-sha-256` |

Rule 1 keeps the existing maintenance commands (`docker exec tvde_postgres psql -U tvde_admin ...`) working. This does not widen access, because anyone who can run `docker exec` already controls the host and the data volume. The effective rules are recorded in `evidence/security/postgresql_roles_and_privileges.txt` (view `pg_hba_file_rules`).

**MongoDB 8.0.** Because the root user is created through `MONGO_INITDB_ROOT_*`, the image starts `mongod --auth` (`security.authorization: enabled`). After that user exists, the localhost exception no longer applies. Users are created with the SCRAM-SHA-256 mechanism only. Application and support users are defined in the `tvde_operations` database, so they must authenticate with `authSource=tvde_operations`; the backup user is defined in `admin`.

## 10.3 Accounts and Roles

Administrative access and application access are separated. Each login account inherits its privileges from a group role (PostgreSQL) or a role (MongoDB), so privileges are managed per function and not per user.

| Account | Type | PostgreSQL | MongoDB | Used by |
|---|---|---|---|---|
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

The application actors of Iteration 1 (passenger, driver, administrator and support operator) are users of the application, not database accounts. In the target architecture, passengers, drivers and platform administrators act through the application backend (Django, proposed in Iteration 1 but not implemented); in this prototype its role is played by the scripts, which use `tvde_app`. Their authorization (for example, a passenger can only see their own trips) is enforced by the application. Support operators who query the data directly use `tvde_support`.

## 10.4 Permissions Matrix

### 10.4.1 PostgreSQL (database `tvde`, schema `public`)

S = SELECT, I = INSERT, U = UPDATE, D = DELETE, T = TRUNCATE, X = EXECUTE, – = denied.

| Object / operation | `tvde_admin` | `tvde_app` | `tvde_support` | `tvde_backup` |
|---|---|---|---|---|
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

### 10.4.2 MongoDB (database `tvde_operations`)

| Collection / operation | `tvde_admin` (`root`) | `tvde_app` (`tvdeAppRole`) | `tvde_support` (`read`) | `tvde_backup` (`backup`) |
|---|---|---|---|---|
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

## 10.5 Demonstration of Permitted and Denied Operations

`scripts/security_tests.py` opens a real authenticated connection with each account; it does not use `SET ROLE`. For every test it records the expected and observed outcome, the error code and the server message. Allowed writes are rolled back (PostgreSQL) or removed by the administrator (MongoDB), so the dataset is not changed. Every connection uses the application name `tvde_security_tests` and every test is timestamped in UTC. This lets the same actions be found in the logs and audit records of Section 11.

**Result of the stored run: 46/46 tests PASS** (27 PostgreSQL, 19 MongoDB). Full tables: [`postgresql_access_tests.md`](../../evidence/security/postgresql_access_tests.md) and [`mongodb_access_tests.md`](../../evidence/security/mongodb_access_tests.md).

Representative results:

| Test | DBMS | Account | Operation | Expected | Observed |
|---|---|---|---|---|---|
| PG-AUTH-01 | PostgreSQL | `tvde_app` | Login with the correct password | Allowed | Connected |
| PG-AUTH-02 | PostgreSQL | `tvde_app` | Login with a wrong password | Denied | `28P01` password authentication failed |
| PG-APP-02 | PostgreSQL | `tvde_app` | `INSERT INTO passenger ...` | Allowed | 1 row (rolled back) |
| PG-APP-03 | PostgreSQL | `tvde_app` | `UPDATE payment SET status ...` | Allowed | 1 row (rolled back) |
| PG-APP-D1 | PostgreSQL | `tvde_app` | `DELETE FROM payment ...` | Denied | `42501` permission denied for table payment |
| PG-APP-D2 | PostgreSQL | `tvde_app` | `UPDATE payment SET amount ...` | Denied | `42501` (column-level privilege) |
| PG-APP-D5 | PostgreSQL | `tvde_app` | `DROP TABLE rating` | Denied | `42501` must be owner of table rating |
| PG-APP-D9 | PostgreSQL | `tvde_app` | `SET log_statement = 'none'` | Denied | `42501` permission denied to set parameter |
| PG-SUP-D2 | PostgreSQL | `tvde_support` | `UPDATE trip` after `SET TRANSACTION READ WRITE` | Denied | `42501` permission denied for table trip |
| PG-NET-01 | PostgreSQL | `tvde_app` | `docker exec ... psql -U tvde_app` without a password | Denied | `fe_sendauth: no password supplied` |
| MG-AUTH-02 | MongoDB | `tvde_app` | Login with a wrong password | Denied | code 18 Authentication failed |
| MG-APP-02 | MongoDB | `tvde_app` | `trip_events.insertOne(...)` | Allowed | Inserted (removed by admin) |
| MG-APP-D1 | MongoDB | `tvde_app` | `trip_events.deleteMany(...)` | Denied | code 13 not authorized |
| MG-APP-D3 | MongoDB | `tvde_app` | `notifications.drop()` | Denied | code 13 not authorized |
| MG-APP-D5 | MongoDB | `tvde_app` | Insert into `audit_records` | Denied | code 13 not authorized |
| MG-SUP-D1 | MongoDB | `tvde_support` | `notifications.insertOne(...)` | Denied | code 13 not authorized |
| MG-BKP-D1 | MongoDB | `tvde_backup` | `notifications.insertOne(...)` | Denied | code 13 not authorized |

The tests also confirm that the backup accounts are sufficient for their purpose: `pg_dump -U tvde_backup` and `mongodump -u tvde_backup` completed successfully on the same environment (Section 10.8).

PG-ADM-01 and MG-ADM-01 show that the administrative account can still create a role or user, grant and revoke a privilege and drop it. These are the privilege-change events required by Section 11.

## 10.6 Credential Handling

- **No secrets in the repository.** All passwords are read from the local `.env` file, which is excluded by `.gitignore`. `.env.example` is the configuration template and contains only `SUBSTITUIR_...` placeholders. `security_setup.py` refuses placeholders and passwords shorter than 12 characters.
- **Separate credential per account and per DBMS** (8 passwords). A leaked application password does not give access to the administrator, backup or the other DBMS.
- **Hashed storage.** Both DBMSs store only SCRAM-SHA-256 verifiers, and the client never sends the password in clear text during authentication.
- **Passwords never appear in scripts or logs.** `08_security_roles.sql` creates the login roles without a password. `security_setup.py` sets it with `ALTER ROLE ... PASSWORD` inside a transaction with `SET LOCAL log_statement = 'none'`, so the statement is not written to the server log even when statement logging is enabled for Section 11. MongoDB users are created through the driver, so no password is passed on a command line or kept in the shell history. The evidence files exclude password verifiers and credentials (`rolpassword`, `showCredentials`).
- **Rotation.** Change the value in `.env` and run `python scripts/security_setup.py` again. The script is idempotent and updates the existing users. In a credential-compromise incident (Section 13), the administrator can additionally block an account immediately with `ALTER ROLE tvde_app NOLOGIN` (PostgreSQL) or `revokeRolesFromUser` / `dropUser` (MongoDB).
- **Interactive tools** (`mongosh -p`, `psql -W`) prompt for the password instead of receiving it as an argument, as documented in `instructions.md`.

## 10.7 Network Exposure

- Both containers publish their ports **only on the host loopback** (`127.0.0.1:5432`, `127.0.0.1:27017`). They are not reachable from other machines on the network.
- Inside the Docker network, PostgreSQL listens on all interfaces (`listen_addresses = '*'`) and MongoDB uses `--bind_ip_all`, as configured by the official images. This is required for the port mapping, and every connection still has to authenticate.
- PostgreSQL rejects replication connections.
- **TLS is not enabled.** Traffic between the scripts and the databases is unencrypted, but it never leaves the host loopback and the Docker bridge (see Section 10.8).

## 10.8 Limitations and Differences from the Target Architecture

- **No TLS.** It was not configured because no certificate infrastructure exists in the local prototype and traffic stays on the host. One consequence is that `ALTER ROLE ... PASSWORD` sends the new password to the server in clear text over that local connection. The target architecture (Iteration 1, Section 4.6.5) requires encrypted database connections. Azure Database for PostgreSQL and Azure Cosmos DB for MongoDB enforce TLS by default.
- **Administrative accounts are all-powerful.** `tvde_admin` is a PostgreSQL superuser and a MongoDB `root`, as created by the images. It can bypass every control described here, including disabling logging. In production, administration would be split into several personal accounts with narrower roles (for example `userAdmin` and `dbAdmin` in MongoDB, or `CREATEROLE` without superuser in PostgreSQL), with the credentials kept in a secret manager such as Azure Key Vault.
- **Access to Docker means access to everything.** Any user who can run `docker exec` or read the Docker volumes can read the data files and log in as `tvde_admin` (peer rule). The host account is therefore part of the trusted computing base.
- **`tvde_admin` in MongoDB also has a SCRAM-SHA-1 credential**, because the image creates it with both mechanisms. The accounts created by the project use SCRAM-SHA-256 only.
- **One application account for all application actors.** Row-level separation between passengers or drivers is the responsibility of the application. PostgreSQL row level security was not used, because the application connects with a single account.
- **No source-address restrictions.** All host connections arrive from the Docker bridge gateway, so restricting `pg_hba.conf` or MongoDB `authenticationRestrictions` by IP address would not distinguish clients.
- **Re-run after schema changes.** If the schema is recreated, `security_setup.py` must be run again to transfer ownership and re-apply the grants. Default privileges cover new tables for the support role only. New application tables must be granted explicitly, which is intentional.
- **Test environment.** The stored evidence (run `b06a63751e2d`) was generated on 2026-12-13 at 00:18 UTC on a Windows 11 host with Docker Desktop, using the project images (`postgres:17`, PostgreSQL 17.12, and `mongo:8.0`, MongoDB 8.0.40), the schema scripts, the Section 9 indexes and the `recommended` dataset profile (50,000 trips, 10,000 passengers, 200,000 driver locations). The results apply to this single-host prototype, not to a managed cloud deployment. Each member can regenerate them locally with `python scripts/security_tests.py`.

## 10.9 Relation to Logging and Auditing (Section 11) and Recovery (Sections 12 and 13)

- The account names in Section 10.3 are the identities that appear in the logs and audit records. The tests use the application name `tvde_security_tests` and UTC timestamps, so each action can be traced. With logging enabled, running `security_tests.py` produces a successful login, a failed login, denied operations and privilege changes in both DBMSs.
- `tvde_app` cannot change logging parameters (PG-APP-D9), read the MongoDB server log (MG-APP-D7) or write to collections outside its role (MG-APP-D5). Any audit table or collection created in Section 11 is therefore inaccessible to the application account by default, unless it is granted explicitly.
- `tvde_backup` is the account intended for the backups of Section 12. The credential-compromise scenario of Section 13 can reuse the rotation and blocking procedure of Section 10.6.

## 10.10 Changes from Iteration 1

Iteration 1 (Section 4.6.5) required least privilege, separate administrative and application accounts, no credentials in the source code or the repository, databases that are not publicly exposed, and encrypted connections where applicable. All of these were implemented except encryption in transit, which is documented as a limitation of the local prototype (Section 10.8). Two changes were added that were not planned: a dedicated backup account, and a replacement for the default `pg_hba.conf` of the PostgreSQL image after its local `trust` rules were found during the implementation.

# 11. Logging and Auditing

## 11.1 Scope and Objectives

This section documents the diagnostic logging and audit trail implemented for PostgreSQL and MongoDB. It distinguishes:

- **Diagnostic logs:** server events used to investigate errors, authentication and slow operations.
- **Audit records:** attributable records describing who performed an action, on which resource, when and with what outcome.

The implementation covers the accounts and permissions described in Section 10 (Security and Access Management). The identities used in the tests are `tvde_admin`, `tvde_app`, `tvde_support` and `tvde_backup`.

| Artefact | Purpose |
|---|---|
| `docker-compose.yml` | PostgreSQL diagnostic logging settings |
| `database/postgresql/09_logging_audit.sql` | PostgreSQL audit table and payment trigger |
| `database/mongodb/07_logging_audit.js` | MongoDB audit collection and database profiler |
| `scripts/logging_audit.py` | Repeatable modification and audit-protection tests |
| `evidence/security/access_tests.json` | Security test events, including success, failure and denied operations |
| `evidence/logging_auditing/part4_log_excerpt.txt` | Sanitized, versioned excerpts of server logs and audit evidence |
| `evidence/logging_auditing/logging_audit_events.json` | Machine-readable results of the four tests of this section |

## 11.2 PostgreSQL Configuration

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

## 11.3 MongoDB Configuration

MongoDB Community Edition does not provide the native enterprise database auditing feature. The project therefore uses a justified alternative:

- MongoDB server logs for authentication and diagnostic events;
- MongoDB profiler level 1 with `slowms = 100` for slow operations;
- an `audit_records` collection written by an instrumented administrator client;
- role restrictions that prevent `tvde_app` from deleting or updating audit records.

The `audit_records` collection uses strict JSON Schema validation and a time/actor/operation index.
The instrumented update uses a generated request ID both as the MongoDB command `comment` and in the audit record, allowing correlation with profiler output where retained.

The application account is not allowed to write to this collection through its custom role. The audit test is performed by `scripts/logging_audit.py` using `tvde_admin`, while the audited action itself is performed by `tvde_app`.

This alternative does not capture every MongoDB access path. It cannot audit operations performed directly by an independent external client unless that client is instrumented or captured by the server profiler. It also cannot reconstruct which application column or field was changed for every native server operation. These limitations are documented below.

## 11.4 Event-Coverage Matrix

| Event | PostgreSQL mechanism | MongoDB mechanism | Location | Limitation |
|---|---|---|---|---|
| Successful login | `log_connections` and application name | MongoDB authentication/server log | Server logs | PostgreSQL failed login is in the log; password is never logged |
| Failed login | PostgreSQL authentication failure | MongoDB authentication failure | Server logs | Username and source may be available, but credentials are not |
| Denied operation | Server log or SQL error code | Server log plus access-test script | Server logs and security evidence | Client result is definitive; native MongoDB audit export is unavailable |
| Create/alter/drop role or user | `log_statement = ddl` / security test evidence | Instrumented security test | Server logs and security evidence | MongoDB role changes are not complete native audit events |
| Data modification | PostgreSQL trigger on `payment` | Instrumented client record for tested notification update | `audit_records` | PostgreSQL trigger coverage is currently limited to `payment`; MongoDB coverage is limited to instrumented paths |
| Diagnostic error | Native PostgreSQL/MongoDB server log | Native server log | Docker container logs | Log rotation remains local to the container |
| Slow query | PostgreSQL `log_min_duration_statement = 100` | MongoDB profiler, `slowms = 100` | PostgreSQL server log / MongoDB `system.profile` | PostgreSQL threshold is 100 ms; MongoDB profiler captures operations over the threshold |

The password setup is also protected from statement logging. PostgreSQL user setup uses `SET LOCAL log_statement = 'none'` around `ALTER ROLE ... PASSWORD`. MongoDB credentials are not passed on command lines in the setup script.

## 11.5 Audit Record Fields

Where available, records include:

- timestamp in UTC;
- database;
- actor or service identity;
- operation;
- affected resource;
- outcome;
- session/application identifier for application tests.

The PostgreSQL records use `occurred_at` as timestamp, `session_user` as actor and `details` for old/new values. MongoDB records use `timestamp`, `actor`, `operation`, `database`, `resource`, `outcome` and optional `details`.

PostgreSQL `audit_records.session_id` stores `pg_backend_pid()` for the database session. The PostgreSQL log prefix also contains the process ID and application name. MongoDB's instrumented audit records contain a request ID, which is also attached to the update as a command comment.

## 11.6 Execution

Start or recreate both containers after updating `docker-compose.yml`. This applies the PostgreSQL settings and Docker log rotation settings without deleting database volumes:

```powershell
docker compose up -d --force-recreate postgres mongodb
docker compose ps
```

Apply the PostgreSQL audit objects after creating the security roles:

```powershell
docker cp database/postgresql/09_logging_audit.sql tvde_postgres:/tmp/09_logging_audit.sql
docker exec tvde_postgres psql -v ON_ERROR_STOP=1 -U tvde_admin -d tvde -f /tmp/09_logging_audit.sql
```

Configure MongoDB auditing and the profiler:

```powershell
docker cp database/mongodb/07_logging_audit.js tvde_mongodb:/tmp/07_logging_audit.js
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin --file /tmp/07_logging_audit.js -p
```

Run the security tests and the logging/auditing tests:

```powershell
python scripts/security_tests.py --no-evidence
python scripts/logging_audit.py
```

The local raw server logs and versioned evidence are in:

- `evidence/logging_auditing/logging_audit_events.json`
- `evidence/logging_auditing/part4_log_excerpt.txt`
- `evidence/security/access_tests.json`

The raw `postgresql_server.log` and `mongodb_server.log` files are generated locally by the script but are ignored by Git (`*.log`). The committed `.txt` excerpt contains sanitized representative lines for authentication, denied operations, PostgreSQL privilege changes, both data-modification audit records and slow-query logging. It contains no passwords or tokens.

## 11.7 Repeatable Log Searches

PostgreSQL:

```powershell
docker logs tvde_postgres 2>&1 | findstr "tvde_security_tests"
docker logs tvde_postgres 2>&1 | findstr "tvde_logging_audit"
docker logs tvde_postgres 2>&1 | findstr "duration:"
```

PostgreSQL audit records:

```powershell
docker exec tvde_postgres psql -U tvde_support -d tvde -c `
  "SELECT occurred_at, actor, operation, table_name, record_id, details FROM audit_records ORDER BY occurred_at DESC LIMIT 20;"
```

MongoDB server authentication and slow operations:

```powershell
docker logs tvde_mongodb 2>&1 | findstr "tvde_security_tests"
docker logs tvde_mongodb 2>&1 | findstr "tvde_logging_audit"
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p `
  --eval 'db.getSiblingDB("tvde_operations").system.profile.find().sort({ts:-1}).limit(20).pretty()'
```

MongoDB audit records:

```powershell
docker exec -it tvde_mongodb mongosh -u tvde_admin --authenticationDatabase admin -p `
  --eval 'db.getSiblingDB("tvde_operations").audit_records.find().sort({timestamp:-1}).limit(20).pretty()'
```

In PowerShell, `findstr` is a basic filter. For a more complete incident search, combine `docker logs` with `Select-String` and an actor or timestamp.

## 11.8 Demonstrated Incident Timeline

The repeatable exercise performs the following sequence:

1. `tvde_app` successfully connects to PostgreSQL and MongoDB.
2. `tvde_app` commits a reversible status update to PostgreSQL `payment`.
3. The PostgreSQL trigger writes an attributable audit record.
4. `tvde_app` performs a reversible status update on one MongoDB notification.
5. The instrumented client writes an attributable MongoDB audit record using `tvde_admin`.
6. `tvde_app` attempts to delete PostgreSQL and MongoDB audit records; both operations are denied.
7. The server logs are collected and linked to the security test application names.

The security test script additionally demonstrates successful login, failed login and denied operations. Its privilege-change test creates and removes temporary PostgreSQL and MongoDB roles/users.

The following timeline was reconstructed from the server logs, the audit records and the test results of 2026-12-13. All times are UTC.

| Time | DBMS | Actor | Action | Resource | Outcome | Source |
|---|---|---|---|---|---|---|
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

**Reading the timeline.** The application account tried to delete business data and audit records in both DBMSs, and every attempt was denied. Its only successful changes were one payment and one notification, which the test restored afterwards. The server log times come from `part4_log_excerpt.txt`. The time of the MongoDB update is the time at which the test registered the result, shortly after the operation, so it can coincide with the next event.

| Required action | PostgreSQL evidence | MongoDB evidence |
|---|---|---|
| Successful login | `part4_log_excerpt.txt`, `connection authorized` for `tvde_app` | `part4_log_excerpt.txt`, `Successfully authenticated` for `tvde_app` |
| Failed login | `part4_log_excerpt.txt`, `FATAL: password authentication failed`; also `PG-AUTH-02` | `part4_log_excerpt.txt`, authentication failure; also `MG-AUTH-02` |
| Denied operation | `part4_log_excerpt.txt`, permission error; result in `logging_audit_events.json` | `part4_log_excerpt.txt`, `Checking authorization failed`; result in `logging_audit_events.json` |
| Privilege change | `part4_log_excerpt.txt`, `CREATE ROLE` / `GRANT` / `REVOKE` from `tvde_admin`; `PG-ADM-01` | `MG-ADM-01` in `mongodb_access_tests.md` and `access_tests.json`; MongoDB Community does not provide native successful role-change audit records |
| Data modification | `part4_log_excerpt.txt` and `logging_audit_events.json`, actor, timestamp, payment ID and session PID | `part4_log_excerpt.txt` and `logging_audit_events.json`, actor, timestamp, notification ID and request ID |

## 11.9 Protection and Retention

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

## 11.10 Logging Settings During Performance Measurements

Performance measurements should use documented settings. The query-tuning section used:

- PostgreSQL `log_min_duration_statement = -1`;
- PostgreSQL `log_statement = none`;
- PostgreSQL `logging_collector = off`;
- MongoDB profiler level 0 with `slowms = 100`.

Those values differ from the logging configuration of this section. Measurements are therefore not repeated with logging enabled; enabling logging would add I/O overhead and would not be the same workload or environment. The final configuration uses the auditing settings of this section: PostgreSQL `log_statement = ddl` and `log_min_duration_statement = 100`, set in `docker-compose.yml`, and MongoDB profiler level 1, set by `database/mongodb/07_logging_audit.js`. The query-tuning results of Section 9 are therefore valid for the tuned settings above and must be repeated with logging disabled before being compared with new measurements.

## 11.11 Logging Overhead and Limitations

PostgreSQL DDL logging and 100 ms slow-query logging have low overhead for this prototype, but full statement logging may add I/O latency. Docker log rotation limits retained log storage to approximately 30 MiB per service.

MongoDB profiling level 1 only records slow operations, and `slowms = 100` balances diagnostic coverage and overhead. Server logs are local and are lost from the container if unmanaged volumes are removed. Docker stdout logs should be rotated or copied to retained evidence.

The prototype has no TLS, immutable logs or centralized alerting. In the target architecture, database and application traffic should use encrypted channels and a central platform should collect and protect logs.

MongoDB native auditing is unavailable in the Community Edition. The implemented alternative captures:

- security test results;
- login attempts in server logs;
- slow operations in profiler output;
- one attributable, reversible application data modification;
- denied modifications to audit records.

It does not capture every direct MongoDB access path or every database field modification. This limitation is not presented as complete database auditing.

# 12. Backup and Recovery

## 12.1 Scope and Artefacts

This section shows how both databases are backed up, restored into separate test databases and checked after the restore. It follows the policy from Iteration 1 (Section 5, Backup Policy Specification) and records the measured times and sizes.

| Artefact | Purpose |
|---|---|
| `scripts/backup_restore.py` | Backup, restore, validation, listing and pruning of backups |
| `backups/<backup_id>/` | Backup files and `manifest.json` (local only, ignored by Git) |
| `evidence/backup_recovery/backup_restore_results.md` | Results of the last run: sizes, times, counts, checks, RTO/RPO |
| `evidence/backup_recovery/backup_restore_results.json` | Same results in JSON (copy of the manifest) |
| `evidence/backup_recovery/backup_history.csv` | One line per validated run, to compare runs |

Execution instructions are in `instructions.md`, step 16.

## 12.2 What Was Implemented Compared to Iteration 1

| Iteration 1 policy | Iteration 2 prototype | Status |
|---|---|---|
| PostgreSQL logical backup with `pg_dump -Fc` | `pg_dump --format=custom` with the `tvde_backup` account | Implemented |
| MongoDB logical backup with `mongodump` | `mongodump --archive --gzip` with the `tvde_backup` account | Implemented |
| Restore with `pg_restore` / `mongorestore` into an isolated database | Restore into `tvde_restore_test` and `tvde_operations_restore_test` | Implemented |
| Validation by counts, constraints, indexes and queries | About 30 automatic checks (Section 12.6) | Implemented |
| Backups kept apart from the database volumes | Files copied out of the containers to `backups/` on the host | Implemented (same physical disk, see limitations) |
| Daily / weekly / monthly retention | `prune --keep N` keeps the last N backups; no scheduler | Partly (manual or cron) |
| PostgreSQL WAL archiving and PITR (target production) | Not implemented | Proposed only |
| MongoDB snapshots or continuous backup (target production) | Not implemented (no replica set in the prototype) | Proposed only |
| Encrypted, off-site backup storage | Not implemented | Proposed only |

The only change from the Iteration 1 plan is that MongoDB is backed up to a single compressed archive (`--archive --gzip`) instead of a folder (`--out`). One file is easier to copy, hash and restore with a different database name.

## 12.3 Backup Procedure

### 12.3.1 Commands

```bash
python scripts/backup_restore.py backup      # create a backup
python scripts/backup_restore.py restore     # restore the latest backup into the test databases
python scripts/backup_restore.py validate    # check the restored data
python scripts/backup_restore.py all         # the three steps above, in order
python scripts/backup_restore.py list        # list local backups
python scripts/backup_restore.py prune --keep 7
```

The script calls the native tools inside the containers. The equivalent manual commands are:

```bash
# PostgreSQL (password in PGPASSWORD, not on the command line)
docker exec -e PGPASSWORD tvde_postgres pg_dump -U tvde_backup -d tvde \
  --format=custom --compress=6 --no-password -f /tmp/tvde_postgres.dump
docker cp tvde_postgres:/tmp/tvde_postgres.dump backups/<backup_id>/

# MongoDB (password read from a temporary config file with mode 600)
docker exec tvde_mongodb mongodump --config=/tmp/cfg.yaml --username=tvde_backup \
  --authenticationDatabase=admin --db=tvde_operations \
  --excludeCollection=system.profile --archive=/tmp/tvde_mongodb.archive.gz --gzip
docker cp tvde_mongodb:/tmp/tvde_mongodb.archive.gz backups/<backup_id>/
```

### 12.3.2 Scope, format, accounts and location

| | PostgreSQL | MongoDB |
|---|---|---|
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

## 12.4 Consistency Between the Two Databases

There is no shared snapshot across PostgreSQL and MongoDB, and the project does not use distributed transactions. The two backups are taken one after the other. The order was chosen on purpose:

1. **MongoDB first, then PostgreSQL.** MongoDB documents point to PostgreSQL rows (`trip_id`, `driver_id`, `passenger_id`). The application never deletes PostgreSQL rows (see the permissions matrix), so every id saved in the MongoDB backup already exists when the PostgreSQL backup starts a moment later.
2. **Restore PostgreSQL first, then MongoDB.** This follows Section 5.7.3 of the policy: the business data is restored and checked before the operational data that depends on it.
3. **Cross-database check after restore.** The validation confirms that every `trip_id`, `driver_id` and `recipient_id` in the restored MongoDB copy exists in the restored PostgreSQL copy.

The gap between the two dumps is a few seconds. A trip created in that gap is in the PostgreSQL backup but its first events are not in the MongoDB backup. This is accepted: missing events are less harmful than events that point to a trip that does not exist. In the prototype the backups run without other writers, so the gap is empty.

## 12.5 Restore Procedure

The restore never touches the main databases. The script refuses a target named `tvde` or `tvde_operations`.

**PostgreSQL.** The test database is dropped and created again, `CONNECT` is revoked from `PUBLIC`, and the dump is restored in one transaction:

```bash
docker exec tvde_postgres psql -U tvde_admin -d postgres -c 'DROP DATABASE IF EXISTS "tvde_restore_test" WITH (FORCE)'
docker exec tvde_postgres psql -U tvde_admin -d postgres -c 'CREATE DATABASE "tvde_restore_test"'
docker exec tvde_postgres pg_restore -U tvde_admin -d tvde_restore_test \
  --exit-on-error --single-transaction /tmp/restore.dump
```

`--single-transaction` means the restore is all or nothing. `--exit-on-error` stops at the first error instead of leaving a half-restored database. `ANALYZE` runs afterwards so the restored copy has statistics.

**MongoDB.** The archive is restored under another database name:

```bash
docker exec tvde_mongodb mongorestore --config=/tmp/cfg.yaml --username=tvde_admin \
  --authenticationDatabase=admin --archive=/tmp/restore.archive.gz --gzip \
  --nsInclude='tvde_operations.*' \
  --nsFrom='tvde_operations.*' --nsTo='tvde_operations_restore_test.*' --drop
```

Collections are created with their validators and indexes, then filled.

## 12.6 Validation of the Restored Data

A successful backup alone does not prove anything. `validate` runs these checks and stops with exit code 1 if any fails:

| Area | PostgreSQL | MongoDB |
|---|---|---|
| Counts | Rows per table equal the source counts at backup time | Documents per collection equal the source counts at backup time |
| Structure | Same number of constraints, triggers, indexes and functions | Same index names per collection; validators present |
| Integrity | No trip without passenger, driver or vehicle; no payment or rating without trip | Validator rejects an invalid notification (code 121) |
| Rules still active | A payment with `amount = -1` is rejected (`CHECK`) | – |
| Queries | Q1 revenue per month, Q2 top-rated drivers, Q3 payments per status: same result as the source | M-Q1 events per type, M-Q2 unread notifications, M-Q3 last driver locations: same result as the source |
| Cross-database | – | Every `trip_id`, `driver_id` and `recipient_id` exists in the restored PostgreSQL copy |

The query checks compare the restored copy with the live source. They are only valid when nothing writes to the source between the backup and the validation, which is the case in the test.

## 12.7 Results

The full output of the last run is in [`evidence/backup_recovery/backup_restore_results.md`](../../evidence/backup_recovery/backup_restore_results.md). Summary for the `recommended` profile:

Backup id `20261213T022730Z`, PostgreSQL 17.12 (`pg_dump` 17.12), MongoDB Database Tools 100.20.1. Overall validation result: **PASSED** (30 of 30 checks).

| DBMS | Records in backup | Backup size (MiB) | Backup (s) | Restore tool (s) | Restore total (s) |
|---|---:|---:|---:|---:|---:|
| PostgreSQL | 168,123 rows in 8 tables | 3.902 | 0.573 | 0.422 | 1.056 |
| MongoDB | 560,167 documents in 3 collections | 11.857 | 0.671 | 4.330 | 4.621 |

Validation of both restored databases took 0.72 s. `mongorestore` reported 560,167 documents restored and 0 failed. The PostgreSQL archive has 101 entries (`pg_restore --list`).

MongoDB is slower to restore than PostgreSQL even though the data is similar in size: it has more records (560k vs 168k) and rebuilds its indexes, including the `2dsphere` index, after loading the documents.

Environment: same machine and Docker setup as Section 9 (see `evidence/query_tuning/baseline/environment.json`). Warm cache. No other workload during the test. Logging settings as in Section 11.

## 12.8 Comparison with RTO and RPO

| DBMS | Target RTO | Target RPO | Prototype RTO | Prototype worst-case RPO |
|---|---:|---:|---|---|
| PostgreSQL | 1 hour | 15 minutes | 1.8 s (restore 1.06 s + validation 0.72 s) | 24 hours (one dump per day) |
| MongoDB | 2 hours | 1 hour | 5.3 s (restore 4.62 s + validation 0.72 s) | 24 hours (one dump per day) |

**RTO.** The measured restore time is far below the target. This is expected with a dataset of tens of MiB. The measurement does not include work that a real incident needs: noticing the problem, deciding what to restore, and reconnecting the application. Those steps are timed in the recovery drill (Incident Response Plan, Section 13.9). With the `extended` profile or real production volumes the restore time grows roughly with the data size, and index builds become the slow part.

**RPO.** The prototype does **not** meet the RPO. With one logical backup per day, up to 24 hours of changes can be lost. Running `pg_dump` every 15 minutes is possible at this size, but it does not scale: each dump reads the whole database. As planned in Iteration 1, the RPO targets need:

- PostgreSQL: continuous WAL archiving plus a base backup, which allows point-in-time recovery (loss limited to the last archived WAL segment, normally under a minute);
- MongoDB: a replica set with oplog-based continuous backup or frequent snapshots.

The recovery drill shows this gap in practice: data written after the last backup cannot be recovered from it.

**Measurement limitations.**

- Times include `docker exec` and `docker cp` overhead.
- Only a small dataset and a warm cache were used.
- The backup and the database are on the same physical disk.
- Each value comes from a single run; `backup_history.csv` keeps every run so that more runs can be compared.

## 12.9 Backup Security and Retention

- **Least privilege.** Backups use `tvde_backup` (read only). Restores use `tvde_admin`.
- **No secrets in commands.** The PostgreSQL password is passed through the `PGPASSWORD` environment variable. The MongoDB password is written to a temporary file with mode `600` inside the container and deleted at the end. Neither appears in process lists, shell history or `docker inspect`.
- **Not in Git.** `backups/` and `*.dump` are in `.gitignore`. Backup files contain personal data (synthetic here, but treated as real).
- **Integrity.** SHA-256 hashes in the manifest are checked before every restore.
- **Retention.** `prune --keep 7` keeps the seven most recent backups, which matches the 7 daily backups of the policy. Weekly and monthly copies are not automated in the prototype. A daily run could be scheduled with cron, for example:

  ```cron
  30 3 * * * cd /path/to/repo && .venv/bin/python scripts/backup_restore.py all && .venv/bin/python scripts/backup_restore.py prune --keep 7
  ```

## 12.10 Limitations

- Backups are not encrypted and stay on the same machine. The target design stores them encrypted in separate object storage with deletion protection.
- No point-in-time recovery. The RPO targets are not met by the prototype (Section 12.8).
- PostgreSQL roles and MongoDB users are not in the backups. After a full rebuild, run `scripts/security_setup.py` before using the application accounts.
- The script assumes no writers during the backup. With an active application, `pg_dump` is still consistent on its own (it uses one snapshot), but MongoDB `mongodump` without `--oplog` is not a point-in-time copy. `--oplog` needs a replica set.
- The restore test uses the same PostgreSQL and MongoDB servers as the main databases, in separate databases. A full test of a lost server is covered by scenario S3 of the incident response plan.

# 13. Incident Response and Data Recovery Plan

## 13.1 Purpose and Scope

This plan says what the team does when something goes wrong with the PostgreSQL or MongoDB data of the TVDE platform. It covers four scenarios, the people responsible, the evidence to keep, and a controlled recovery drill that was run on disposable copies of the databases.

It builds on the other parts of the project:

- Section 10 (Security and Access Management): accounts, roles, permissions matrix;
- Section 11 (Logging and Auditing): server logs, `audit_records`, search commands;
- Section 12 (Backup and Recovery): backup, restore and validation scripts.

## 13.2 Roles and Responsibilities

In the prototype the team plays every role. In production each role would be a named person with a deputy.

| Role | Who (team) | Main tasks |
|---|---|---|
| Incident lead / DBA on call | Element 5 | Opens the incident, sets severity, decides on restore, runs recovery, writes the report |
| Security lead | Element 3 | Account lockout, password rotation, privilege review |
| Audit and evidence | Element 4 | Collects and preserves logs and audit records, builds the timeline |
| Data owner | Element 1 | Confirms which data is affected and what "correct" looks like; checks integrity rules |
| Application and performance | Element 2 | Stops or reconnects the application, runs the representative queries after recovery |

## 13.3 Severity Levels

| Level | Meaning | Example | First response |
|---|---|---|---|
| SEV1 | Business data lost or exposed, or platform down | Payments deleted; credentials leaked | Immediately |
| SEV2 | Partial loss or wrong data, platform still runs | Notifications corrupted | Within 1 hour |
| SEV3 | No data impact yet, risk found | Backup failed once; many failed logins | Next working day |

The recovery targets come from the Iteration 1 policy: PostgreSQL RTO 1 h / RPO 15 min, MongoDB RTO 2 h / RPO 1 h. The prototype meets the RTO but not the RPO (see Section 12.8).

## 13.4 Common Steps for Every Incident

1. **Detect.** Alert, failed check, or user report. Write down the time in UTC.
2. **Assess.** Which DBMS, which tables or collections, which period, which accounts. Set the severity.
3. **Contain.** Stop the damage from growing. Do not delete or overwrite evidence.
4. **Preserve evidence.** Save logs and audit records **before** any restore (commands in Section 13.4.1).
5. **Recover.** Restore into a separate database first, then copy back or switch over.
6. **Validate.** Counts, integrity checks, representative queries, cross-database references.
7. **Communicate.** Short updates at the start, after containment and at the end.
8. **Follow up.** Short blameless report within 5 working days, with actions and owners.

### 13.4.1 Evidence collection commands

```bash
EVIDENCE=incident/$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$EVIDENCE" && cd "$EVIDENCE"

# Server logs (PostgreSQL connections, DDL, errors, slow statements; MongoDB auth and commands)
docker logs --timestamps --since 24h tvde_postgres > postgresql.log 2>&1
docker logs --timestamps --since 24h tvde_mongodb  > mongodb.log 2>&1

# PostgreSQL audit trail
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "\copy (SELECT * FROM audit_records WHERE occurred_at >= now() - interval '24 hours' ORDER BY occurred_at) TO STDOUT WITH CSV HEADER" > pg_audit_records.csv

# MongoDB audit collection and slow operations
docker exec tvde_mongodb mongoexport -u tvde_admin --authenticationDatabase admin -p \
  --db tvde_operations --collection audit_records --out /tmp/audit.json
docker cp tvde_mongodb:/tmp/audit.json mongo_audit_records.json

# Current privileges, to compare with the expected matrix
docker exec tvde_postgres psql -U tvde_admin -d tvde -c "\dp" > pg_privileges.txt

sha256sum * > SHA256SUMS
```

The evidence folder is kept outside Git and outside the database volumes. Its hash list shows that the files were not changed later.

## 13.5 Scenario S1 – Accidental Deletion or Corruption of Transactional Data (PostgreSQL)

**Example.** An administrator runs a clean-up script against the wrong database and deletes the last month of payments. A wrong `UPDATE` without `WHERE` has the same handling.

| Phase | Actions |
|---|---|
| Detection | Audit trigger rows with `operation = 'DELETE'` on `payment` (the application account has no `DELETE`, so any `DELETE` is unusual); sudden drop in `SELECT count(*)`; failed nightly validation; user reports of missing receipts. |
| Assessment | Query `audit_records` for actor, session, time window and number of rows. Find the last backup taken **before** the first bad statement. List changes made after that backup, because the backup cannot bring them back. |
| Containment | Stop the job or session (`SELECT pg_terminate_backend(pid)` with the `session_id` from the audit record). Suspend writes on the affected table: `REVOKE INSERT, UPDATE ON payment FROM tvde_app_rw`. Do **not** restore over `tvde`. |
| Recovery | Restore the backup into a staging database (`restore_postgresql(..., "tvde_recovery")`). Copy only the missing rows back with `INSERT ... SELECT` keyed on `payment_id`. Re-apply the original grants from `08_security_roles.sql`. Changes after the backup are rebuilt from other sources (payment provider, MongoDB `trip_events`) or reported as lost. |
| Validation | Count, total amount and hash of the period equal the backup values; no payment without trip; Q3 "payments per status" gives the expected result; the application account can write again. |
| Communication | Internal: team channel at detection, containment and end. External (production): finance team, and the data protection officer if personal data was lost. |
| Follow-up | Run maintenance scripts with a read-only account by default; require `BEGIN` + check + `COMMIT`; add a row-count alarm; reduce the RPO with WAL archiving. |
| Responsible | Lead: Element 5. Evidence: Element 4. Data checks: Element 1. |
| Evidence | `audit_records` rows of the incident, PostgreSQL log lines with the session PID and `application_name`, backup id and manifest, validation output. |

This scenario is the one demonstrated in the controlled drill (Section 13.9).

## 13.6 Scenario S2 – Credential Compromise or Access-Control Incident

**Example.** The `tvde_app` password from a developer's `.env` file is pushed to a public repository, or someone tries many passwords against the support account.

| Phase | Actions |
|---|---|
| Detection | Secret scanning alert; many `password authentication failed` lines in the PostgreSQL log or `Authentication failed` in the MongoDB log; logins from an unknown `application_name` or host; `permission denied` errors from the application account. |
| Assessment | Which account and which DBMS. Search the logs for its sessions since the leak (`docker logs tvde_postgres 2>&1 \| grep "user=tvde_app"`). Check the audit records for writes by that account. Compare current privileges with the permissions matrix. The account's permissions set the worst case: `tvde_app` can read and write but not delete; `tvde_backup` can read everything. |
| Containment | Block new logins: `ALTER ROLE tvde_app NOLOGIN;` and in MongoDB `db.updateUser("tvde_app", {roles: []})`. End open sessions: `SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE usename = 'tvde_app';`. Rotate the password in `.env` and run `python scripts/security_setup.py` (it updates both DBMSs). Remove the secret from Git history. |
| Recovery | Re-enable the account (`ALTER ROLE tvde_app LOGIN`) with the new password and re-run `security_setup.py` so the MongoDB role comes back. If the audit trail shows unwanted changes, treat them as scenario S1. |
| Validation | `python scripts/security_tests.py` passes; the old password is refused (failed login appears in the log); `\dp` matches the permissions matrix. |
| Communication | Team at once. Production: security officer; the data protection authority within 72 hours if personal data was likely read (GDPR art. 33). |
| Follow-up | Pre-commit secret scanning; shorter password lifetime; move secrets to a secret manager; alarm on failed-login bursts. |
| Responsible | Lead: Element 3 (security), supported by Element 5. Evidence: Element 4. |
| Evidence | Authentication log lines, audit records of the account, the commit that leaked the secret, output of `security_tests.py` after rotation. |

## 13.7 Scenario S3 – Loss of a Database Server or Volume

**Example.** The Docker volume `postgres_data` is removed by mistake (`docker compose down -v`), or the disk fails.

| Phase | Actions |
|---|---|
| Detection | Container does not start or restarts in a loop; `pg_isready` or MongoDB `ping` fails; application connection errors. |
| Assessment | Is the volume gone or only the container? (`docker volume ls`, `docker compose ps`, container logs). Which DBMS. Last good backup and its age. |
| Containment | Stop the application so it does not write to a new empty database. Keep the broken volume if it still exists (do not run `down -v` again). |
| Recovery | 1. `docker compose up -d` to create a clean server. 2. Restore PostgreSQL first (create `tvde`, then `pg_restore`). 3. Run `security_setup.py` (roles and passwords are not in the dump). 4. Restore MongoDB with `mongorestore` into `tvde_operations`. 5. Re-run `07_logging_audit.js` for the profiler setting. |
| Validation | `python scripts/validate_data.py` (counts and cross-database references), `python scripts/security_tests.py`, representative operations from Section 9. |
| Communication | Platform unavailable: notify users of the outage; status updates every 30 minutes. |
| Follow-up | Backups on separate storage; replica / standby server; protect volumes against `down -v` in shared environments. |
| Responsible | Lead: Element 5. Application: Element 2. Security setup: Element 3. |
| Evidence | Container logs before the failure, `docker volume ls` output, backup id used, validation output, measured downtime. |

## 13.8 Scenario S4 – Corruption of MongoDB Operational Data

**Example.** A faulty release marks all notifications as `READ`, or a bulk update writes wrong coordinates into `driver_locations`.

| Phase | Actions |
|---|---|
| Detection | Users report missing unread notifications; MongoDB profiler shows a large `updateMany` (`system.profile`, `slowms = 100`); count of `status: "UNREAD"` drops to 0 in monitoring. |
| Assessment | Find the operation in the profiler and server log (namespace, command, `appName`, time). Which documents and fields changed. MongoDB Community has no native audit, so the actor may only be known from the connection `appName` and the instrumented `audit_records`. |
| Containment | Roll back or stop the faulty release. If needed, remove `update` on `notifications` from `tvdeAppRole` for a while (`db.updateRole`). |
| Recovery | Restore the archive for the affected collection only into a staging database (`restore_mongodb(..., collections=["notifications"])`). Write back the original values by `_id` for documents changed in the incident window. `driver_locations` is high-volume, low-value data: it can also be left to refresh with new location updates instead of restored. |
| Validation | Unread counts per recipient type match the backup plus expected new documents; validators and indexes intact; M-Q2 query from Section 9 returns sensible results. |
| Communication | Team; product owner for user-facing impact. |
| Follow-up | Test bulk updates on a restored copy before release; add a document-count check per status. |
| Responsible | Lead: Element 5. Application: Element 2. Evidence: Element 4. |
| Evidence | Profiler entries, server log lines, release id, staging restore output. |

## 13.9 Controlled Data-Loss Drill

The S1 scenario (plus the related MongoDB data) was run end to end with `scripts/recovery_drill.py`. The drill never touches `tvde` or `tvde_operations`.

```bash
python scripts/backup_restore.py backup      # if no backup exists yet
python scripts/recovery_drill.py             # add --keep to inspect the drill databases
```

What the script does:

1. **Prepare.** Restores the latest backup into disposable databases `tvde_drill` and `tvde_operations_drill`.
2. **Baseline.** Records the payments of the most recent month (count, total amount, MD5 hash of all rows) and the number of trip events of those trips.
3. **Writes after the backup.** Inserts 3 trip events. They are not in any backup, so they show what the RPO gap means.
4. **Incident.** As `tvde_admin`, runs `DELETE FROM payment WHERE created_at >= <month start>` and deletes the trip events of those trips.
5. **Detection.** Reads the `DELETE` rows created by the audit trigger (actor, row count, session) and the drop in document count.
6. **Containment.** Revokes `INSERT, UPDATE` on `payment` from the application role in the drill database.
7. **Recovery.** Restores the backup into staging databases, copies back only the missing payments and trip events, and restores the original privileges.
8. **Validation.** Payments of the month match the baseline exactly (count, total, hash); no payment without trip; trip events match the backup; every `trip_id` exists in PostgreSQL. The 3 post-backup events are reported as lost.
9. **Evidence and clean-up.** Writes the timeline, collects the drill log lines from both servers and drops the disposable databases.

Results are in [`evidence/incident_response/recovery_drill_results.md`](../../evidence/incident_response/recovery_drill_results.md) (timeline, checks, audit summary). Server log lines of the drill are in `drill_postgresql_log.txt` and `drill_mongodb_log.txt` in the same folder. They were collected together with Element 4, so the audit trail can show both the deletion (`DELETE` by `tvde_admin`) and the recovery (`INSERT` by `tvde_admin`, `application_name = tvde_drill_recovery`).

Run `6cb84a97db66`, using backup `20261213T022730Z`. Result: **PASSED** (5 of 5 checks).

| Measure | Value |
|---|---|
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

### 14.1.1 Tool Used

ChatGPT created by OpenAI was one of the tools used as a helper in the first iteration of the Ride-Hailing Platform project.

### 14.1.2 Scope of Use and Validation

The following table summarises the tasks supported by ChatGPT and how its outputs were reviewed by the team.

| Purpose | Project artefacts or tasks | Review and validation |
|---|---|---|
| Writing and language correction: spelling, grammar and word choice improvements. | Written project documentation. | The team reviewed the changes to ensure that the original technical meaning was preserved. |
| Brainstorming: discussing possible approaches and alternatives to support decision-making. | Project planning and technical decision-making tasks. | The team evaluated suggestions against the project requirements. The evaluation of alternatives and final technical decisions remained the team’s responsibility. |
| Diagram digitization: converting manually drawn diagrams into a digital format without changing their structure. | Digital versions of manually drawn project diagrams. | The team compared the digital diagrams with the original sketches to verify that their structure was preserved. |

Brainstorming: Help with discussion of possible approaches and alternatives during the decision-making process. However, alternative evaluation and technical decisions were made by the team.

Diagram digitization: Assistance in transferring manually drawn diagrams into a digital format without changing the structure.

For example to generate the image docs/iteration1/diagrams/deployment-architecture.png we used the manual draw (docs/interaction1/diagrams/deployment-architecture_draw.jpeg) with the following prompt:

"With Diagram.io style on mind create a professional technical architecture diagram for TVDE (Ride-Hailing Platform). Three client applications should be included in the diagram: Passenger App (Web/Mobile), Driver App (Web/Mobile), and Admin/Support (Web).

These three client applications send and receive communication requests to/from Django REST API backend using HTTPS protocol.

Django backend is in charge of performing business logic, performing authentication, and working as a data access layer.

Django backend is connected to two types of databases:

PostgreSQL (SQL) stores relational entities such as Passenger, Driver, Vehicle, DriverVehicle, Trip, Payment, and Rating.

MongoDB (NoSQL) stores document collections such as driver_locations, trip_events, and notifications.

Label the communication with PostgreSQL database as "SQL" and communication with MongoDB database as "MongoDB Driver".

Make sure your diagram uses hierarchical structure with client applications on the top level, Django backend at the center, and two databases on the bottom level. Use directional arrows, different component colors, and academic-style design."


### 14.1.3 Review and Validation

All outputs assisted with AI were reviewed by the team before being included into the project.

Changes in language were verified to make sure that technical meaning had not been changed. Brainstorming suggestions were evaluated in regard to project requirements, and digital diagrams were compared with manual sketches to check if they were correct.

Team was responsible for design, technical decisions, documentations and outputs of the project.

### 14.1.4 Responsibility and Limitations

The usage of ChatGPT does not substitute the team's liability concerning the design, development, documenting and verification of the project.

The full responsibility for the quality, safety, correctness, consistency and technical adequacy of all the artefacts submitted by the team falls upon the team members, whether some of the artefacts have been generated or improved using GenAI technologies.

ChatGPT was used as an additional source. The ultimate decision-making process concerning the project architecture and technical solutions was made by the team itself.

## 14.2 Iteration 2

**[TO COMPLETE: declare every GenAI tool used during Iteration 2, or state explicitly that none was used.]**

| Tool | Purpose | Project artefacts or tasks | Review and validation by the team |
|---|---|---|---|
| Claude (Anthropic) | Drafting support for the response to the Iteration 1 feedback: structure of Appendix B, sizing calculations from the measured values, search of public price and SLA pages, Graphviz sources of Figures B.1–B.3 | Appendix B; `docs/iteration2/diagrams/` | The team checked every derived number against the evidence files of Sections 8, 9 and 12, checked prices and SLAs against the cited sources, and adjusted the assumptions of the load scenarios |
| **[TO COMPLETE: other tools used by the team]** | | | |

The responsibility statement of Section 14.1 also applies to Iteration 2: all submitted code, queries, configurations, measurements and documentation were reviewed by the team, and every member must be able to explain them.

# 15. Project Repository, Contributions and Self-Evaluation

## 15.1 Project Identification

- **Course:** Database Administration (ADMBD)
- **Academic year:** 2026/2027
- **Group:** 17
- **Project:** Ride-Hailing Platform (TVDE)
- **Submission:** Final report — Iterations 1 and 2

## 15.2 Project Repository

**URL:** [https://github.com/LadyCiaradh/ADMBD-2026-27-group17](https://github.com/LadyCiaradh/ADMBD-2026-27-group17)

- **Teaching staff access:** **[TO CONFIRM: "The teaching staff were granted access to the repository using their institutional GitHub accounts/email addresses on <date>."]**
- **Tags:** `iteration1` identifies the version submitted for Iteration 1; `iteration2` identifies the version submitted with this report.
- **Submitted files:** `ADMBD-2026-27-group17-it2.zip` (repository archive downloaded from GitHub for the tag `iteration2`) and `ADMBD-2026-27-group17-it2.pdf` (this report, generated from the Markdown sources of the same tagged version).
- **Documentation sources:** Markdown files in `docs/iteration1/` (with diagrams in `docs/iteration1/diagrams/`) and `docs/iteration2/`.
- **Execution instructions:** `instructions.md` contains the deployment, seeding, testing, log inspection, backup and restore commands referred to in Sections 9, 10 and 12. **[TO CONFIRM: the `README.md` lists the prerequisites, DBMS and dependency versions, configuration (`.env` from `.env.example`), the expected execution order and the approximate resource requirements, or links to `instructions.md`.]**
- **Not included in the repository:** generated datasets (reproducible with `scripts/seed_all.py`), backup files (`backups/`, `*.dump`), raw server logs (`*.log`) and the local `.env` file. Sanitised log excerpts and test results are committed under `evidence/`.

## 15.3 Member Contributions

**Iteration 1**

| Student number | Name | Main responsibility |
|---|---|---|
| 1221715 | Jorge Cruz | Database technology comparison and selection |
| 1131504 | Joana Soares | Database model specification |
| 1201806 | João Veríssimo | Deployment architecture analysis |
| 1250522 | João Fonseca | Backup and recovery policy specification |
| 1211622 | Rafael Fonseca | Scalability and elasticity planning |

**Iteration 2**

The incident response plan (Section 13.2) assigns roles to "Element 1" to "Element 5". **[TO COMPLETE: map each Element to a member and list each member's Iteration 2 tasks.]**

| Student number | Name | Element (Section 13.2) | Main responsibility in Iteration 2 |
|---|---|---|---|
| 1221715 | Jorge Cruz | **[TO COMPLETE]** | **[TO COMPLETE]** |
| 1131504 | Joana Soares | **[TO COMPLETE]** | **[TO COMPLETE]** |
| 1201806 | João Veríssimo | **[TO COMPLETE]** | **[TO COMPLETE]** |
| 1250522 | João Fonseca | **[TO COMPLETE]** | **[TO COMPLETE]** |
| 1211622 | Rafael Fonseca | **[TO COMPLETE]** | **[TO COMPLETE]** |

## 15.4 Group Self-Evaluation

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
| 1221715 | Jorge Cruz | **[TO COMPLETE]** |
| 1131504 | Joana Soares | **[TO COMPLETE]** |
| 1201806 | João Veríssimo | **[TO COMPLETE]** |
| 1250522 | João Fonseca | **[TO COMPLETE]** |
| 1211622 | Rafael Fonseca | **[TO COMPLETE]** |

# Appendix A. Improvements to the Iteration 1 Submission

This appendix lists how Iteration 2 extended or corrected the Iteration 1 components (Sections 1–6). Sections 1–6 are kept as submitted; the improvements are described here and in the referenced sections.

## A.1 Database Models (Section 3)

- **Integrity rules moved into the database.** Iteration 1 left several rules to the application ("reinforced through database constraints whenever appropriate", Section 1.5). They are now enforced by PostgreSQL (Section 8.2.5):
  - ratings only for completed trips (`validate_rating_trip()`);
  - only permitted status transitions (`validate_trip_status()`);
  - the driver must be authorised to use the vehicle at the assignment time (`validate_driver_vehicle()`);
  - no reassignment of an assigned trip and no changes to the participants of a completed trip (`protect_trip_participants()`);
  - `driver_id` and `vehicle_id` are either both set or both null; status, assignment and timestamps must be coherent (`chk_trip_status_timestamps`, `chk_trip_assignment_timestamp`).
- **Concurrent acceptance of the same trip (Section 2.2.2).** The "Trip #451" requirement is implemented by `assign_trip()`, a conditional update that assigns a trip only if it is still `REQUESTED` and unassigned and returns whether the assignment succeeded (Sections 8.2.5 and 9.3.1, operation W2).
- **MongoDB validation extended** beyond the required fields of Section 3.3.5: valid GeoJSON coordinates, and coherence between notification status, creation timestamp and read timestamp (Section 8.3.5).
- **Notifications** confirmed as a MongoDB collection (Section 2.3.1 listed them only as a possibility; Section 2.4 did not include them).

## A.2 Backup Policy (Section 5)

- The prototype strategy of Sections 5.3.1 and 5.4.1 was executed, restored into separate databases and validated with 30 automatic checks (Section 12.6).
- The recovery objectives of Section 5.8 are now compared with measured values: the prototype meets the RTO (1.8 s and 5.3 s of restore and validation) but not the RPO (up to 24 hours with daily logical backups). The gap was also demonstrated in the recovery drill (Sections 12.8 and 13.9).
- New decisions not present in Iteration 1: backup order across the two DBMSs (Section 12.4), SHA-256 integrity check of every backup file before restore, and a read-only backup account (Section 12.9).

## A.3 Scalability Plan (Section 6)

Section 6.8 planned workload measurements for Iteration 2. Section 9 provides them for the current data volume:

- effect of indexes on the main reads (PostgreSQL 13–83× less server execution time for P1 and P3; MongoDB 20–55× faster lookups);
- write overhead of indexes (+19% in PostgreSQL, +47–76% in MongoDB). This confirms that `driver_locations`, identified in Section 6.2.3 as the largest source of growth and writes, is also the most expensive collection to index;
- storage cost of indexes and evaluation of server settings, including the observation that parallel query and JIT bring no benefit at this size.

## A.4 Deployment Analysis and Scalability Plan (Sections 4 and 6) – Response to Feedback

The Iteration 1 feedback on Sections 4 and 6 is answered in **Appendix B**:

- the architecture diagram was redrawn as three separate figures: target cloud architecture, comparable on-premises architecture and implemented prototype (B.1);
- three explicit load scenarios replace the relative workload description, and the expected reads and writes per second are derived from them (B.2);
- data growth is estimated from the measured size per record, and its effect on memory and recovery time is shown (B.3);
- on-premises and cloud are compared for the same availability target and load, with cost estimates and availability figures (B.4);
- each scaling action now has a metric, a threshold, an order of application and a stated limitation (B.5).

## A.5 Deployment and Security Requirements (Section 4.6.5)

The security requirements of Section 4.6.5 were implemented in the prototype (least privilege, separate administrative and application accounts, no credentials in the repository, no public database access), except encrypted connections, which are documented as a limitation (Section 10.8).

## A.6 Iteration 1 Report Items

**[TO CONFIRM before submission]** The Iteration 1 report did not include the confirmation of teaching staff access or a reference to the `iteration1` tag (Section 7 of the Iteration 1 requirements). Both are now given in Section 15.2.

# Appendix B. Revised Deployment Analysis and Scalability Plan (Response to the Iteration 1 Feedback)

The Iteration 1 feedback asked for four improvements:

1. a clearer architecture diagram;
2. a clearer comparison between on-premises and cloud deployment;
3. cost estimates and metrics for comparable availability and load scenarios;
4. a more concrete link between expected load, growth and scaling strategy, with explicit action thresholds, limitations and trade-offs.

This appendix answers each point. Sections 4 and 6 are kept as submitted. The content below replaces them as the reference design for the target system. All new numbers are derived either from the measurements of Iteration 2 (Sections 8, 9 and 12) or from stated assumptions. Assumptions are marked as such, so that each figure can be checked or recalculated.

## B.1 Revised Architecture Diagrams

The Iteration 1 diagram mixed components, deployment options and data flows in one figure. It was replaced by three diagrams, each with one purpose:

- **Figure B.1** shows the target cloud architecture: network zones, availability zones, the role of each database and the replication paths.
- **Figure B.2** shows an on-premises architecture that offers the same availability level and serves the same load. It is the basis of the comparison in Section B.3.
- **Figure B.3** shows the prototype that was actually implemented. It makes the difference between the proposed and the implemented design visible (see also Section 7.1).

![Figure B.1 - Target cloud architecture (Microsoft Azure, West Europe; backups copied to North Europe)](diagrams/target-cloud-architecture-v2.png)

**Figure B.1 - Target cloud architecture.** How to read it:

- **Traffic path.** Clients reach the platform only through Azure Front Door with a web application firewall (HTTPS). Front Door forwards requests to the Django replicas in Azure Container Apps.
- **Application tier.** The Django replicas are stateless and spread over availability zones. Their number changes with load (minimum 2, maximum 10, Section B.5).
- **Data tier.** Both databases sit in a private subnet and are reachable only through private endpoints. No database has a public address.
- **PostgreSQL.** A primary in zone 1 and a synchronous standby in zone 2. The standby is not readable; it exists only for automatic failover with no data loss. An optional asynchronous read replica serves history and reporting queries (Section B.5.2).
- **MongoDB API.** Azure DocumentDB (the service formerly called Azure Cosmos DB for MongoDB vCore) with high availability enabled, which keeps a standby replica in another zone.
- **Shared services.** Key Vault stores credentials, Azure Monitor and Log Analytics collect metrics, logs and audit records, and the managed backup service keeps point-in-time backups in zone-redundant storage, with a geo-redundant copy in the paired region (North Europe).

![Figure B.2 - Comparable on-premises architecture](diagrams/onprem-equivalent-architecture.png)

**Figure B.2 - Comparable on-premises architecture.** To compare like with like, the on-premises design reproduces the same protection level: two application servers behind a redundant load balancer, a PostgreSQL primary with a synchronous standby managed by Patroni, a three-node MongoDB replica set, a monitoring stack, a backup server with WAL archiving, and an off-site copy. The team must install, patch and operate every component.

![Figure B.3 - Prototype as implemented in Iteration 2](diagrams/prototype-as-implemented.png)

**Figure B.3 - Implemented prototype.** One laptop with Docker Compose, one PostgreSQL container, one standalone MongoDB container and Python scripts in the role of the application. Ports are published only on `127.0.0.1`. This prototype validates models, queries, security, auditing and recovery. It does not validate availability or scaling.

The diagram sources are kept in the repository (`docs/iteration2/diagrams/*.dot`) and can be regenerated with Graphviz (`dot -Tpng file.dot -o file.png`).

## B.2 Load Scenarios

Iteration 1 described the workload only in relative terms ("high", "very high"). To compare deployment options and to define scaling thresholds, three explicit scenarios are used. Volumes are **assumptions** for a regional TVDE operator. The per-record ratios are **measured** in the `recommended` dataset (Section 9.2.2): 5.36 trip events and 1.84 notifications per trip.

| Parameter | S1 – Launch (Porto area, year 1) | S2 – Growth (national, years 2–3) | S3 – Peak event (S2 fleet, e.g. New Year's Eve, 2–3 h) |
|---|---:|---:|---:|
| Drivers online at peak (assumption) | 600 | 3,000 | 6,000 |
| Drivers online, daily average over 18 h (assumption) | 250 | 1,200 | 1,200 |
| Trips per day (assumption) | 8,000 | 40,000 | 40,000 |
| Trip requests in the peak hour (assumption) | 960 | 4,800 | 12,000 |
| GPS update interval (assumption) | 5 s | 5 s | 5 s |

From these values, the expected database load is:

| Derived load | Formula | S1 | S2 | S3 |
|---|---|---:|---:|---:|
| MongoDB location writes/s (peak) | online drivers ÷ 5 s | 120 | 600 | 1,200 |
| MongoDB trip event writes/s (peak) | peak trips/h × 5.36 ÷ 3,600 | 1.4 | 7.1 | 17.9 |
| MongoDB notification writes/s (peak) | peak trips/h × 1.84 ÷ 3,600 | 0.5 | 2.5 | 6.1 |
| PostgreSQL writes/s (peak) | peak trips/h × ~7 writes per trip ÷ 3,600 | 1.9 | 9.3 | 23 |
| Active trips at the same time | peak trips/h × 25 min ÷ 60 | 400 | 2,000 | 5,000 |
| PostgreSQL reads/s for active-trip screens | active trips ÷ 5 s polling | 80 | 400 | 1,000 |

"~7 writes per trip" counts the trip insert, four status updates, one payment and on average 1.26 ratings (measured ratio).

**Main conclusion.** The two databases have very different profiles. PostgreSQL receives few writes, even at the peak (about 23 per second), but every write is critical. MongoDB receives 50 to 100 times more writes, almost all of them GPS positions. **Write throughput is not the first limit.** In the prototype, one client inserted 5,000 location documents in 157 ms with all indexes present (about 32,000 documents per second, Section 9.5.4). The S3 peak needs about 4% of that rate, even allowing for the difference between batched inserts and individual inserts. The first limit is data growth, discussed next.

## B.3 Data Growth and Its Consequences

Growth is estimated from the measured storage per record (Sections 8.7.2 and 9.5.3):

| Record | Measured size on disk (data + indexes) | Logical size |
|---|---:|---:|
| `driver_locations` document | ≈ 96 B (of which ≈ 58 B are indexes) | ≈ 156 B |
| `trip_events` document | ≈ 65 B | — |
| PostgreSQL, per trip (trip, payment, ratings, indexes) | ≈ 845 B | — |

| Growth | S1 | S2 |
|---|---:|---:|
| Location documents per day | 3.2 million | 15.6 million |
| `driver_locations` on disk per day | 0.29 GiB | 1.39 GiB |
| `driver_locations` on disk per year, **without** retention | ≈ 106 GiB | ≈ 509 GiB |
| `driver_locations` indexes, 7-day window | 1.2 GiB | 5.9 GiB |
| `driver_locations` indexes, 30-day window | 5.2 GiB | 25 GiB |
| `trip_events` on disk per year | ≈ 1 GiB | ≈ 5 GiB |
| PostgreSQL per year | ≈ 2.3 GiB (2.9 M trips) | ≈ 11.5 GiB (14.6 M trips) |

Three consequences follow from these numbers:

1. **The location history is the only real growth problem.** It is about 40 times larger than all PostgreSQL data together. Its indexes, not its documents, decide the memory needed, because the indexes must stay in RAM to keep the measured 3 ms lookups (M3, M5).
2. **Retention is the first scaling lever for MongoDB, before any extra hardware.** With a 7-day TTL index on `driver_locations.timestamp`, the hot indexes stay at 1.2 GiB (S1) and 5.9 GiB (S2). A 16 GiB node (M40) holds them. With a 30-day window, S2 needs 25 GiB of index memory, which means a larger tier or sharding. Older positions that are needed for disputes or analytics are moved to cheap storage (for example, a monthly export to object storage) instead of staying in the operational database.
3. **PostgreSQL growth is moderate.** At S2, the database grows by about 12 GiB per year. A 16 GiB server keeps the recent and active data in memory for several years. Partitioning `trip` is not needed for size reasons in the planning horizon. It becomes useful for archiving (Section B.5.2).

**Effect on recovery time.** The measured logical restore rates were about 38 MiB/s for PostgreSQL and 21 MiB/s for MongoDB (Section 12.7). Extrapolated linearly:

| Data to restore | Estimated logical restore time | RTO target (Section 5.8) |
|---|---:|---:|
| PostgreSQL after 1 year of S2 (≈ 13 GiB) | ≈ 6 min | 1 h – met |
| MongoDB, 30-day window at S2 (≈ 68 GiB logical) | ≈ 55 min | 2 h – met, with little margin |
| MongoDB, 1 year at S2 without retention (≈ 820 GiB logical) | ≈ 11 h | 2 h – **not met** |

This is a second, independent reason for the retention policy. It also confirms the Iteration 2 conclusion that logical dumps are only suitable for the prototype (Section 12.8). The target design relies on the managed point-in-time backups shown in Figure B.1. The extrapolation is optimistic, because it uses a warm cache and a laptop NVMe disk.

## B.4 On-Premises vs Cloud for a Comparable Scenario

### B.4.1 Comparison basis

Both options are sized for the **same target**: scenario S2 as steady load, scenario S3 as a short peak, and an availability target of at least **99.9%** per month (at most about 44 minutes of downtime per month). Both designs survive the loss of one server. The cloud design also survives the loss of one availability zone. Neither design covers the loss of a whole region or site; that case is handled by restoring from the off-site or geo-redundant backup.

### B.4.2 Availability

| Aspect | Cloud (Figure B.1) | On-premises (Figure B.2) |
|---|---|---|
| Application tier | Azure Container Apps: 99.95% SLA | Two servers + redundant load balancer; no contractual SLA |
| PostgreSQL | Zone-redundant HA: 99.99% SLA, automatic failover with synchronous standby | Patroni with synchronous standby; failover in about 30 s if configured and tested by the team |
| MongoDB | DocumentDB with HA (standby replica); MongoDB replica-set behaviour | Three-node replica set; automatic election |
| Composite availability | 0.9995 × 0.9999 × 0.9999 ≈ **99.93%** (≈ 6 h/year), assuming DocumentDB at 99.99% (conservative) | Depends on the team's operation. A single site is exposed to power, network and cooling failures of that site |
| Failure domains covered | Server, rack, availability zone | Server; a second site doubles the hardware cost |
| Who is responsible | Provider for infrastructure, patching, failover; team for design, queries, security, backup policy | Team for everything |

The composite value multiplies the SLAs of the three tiers, because the platform needs all three to work. It is a contractual lower bound, not a measurement.

### B.4.3 Cost estimates

The figures below are **orders of magnitude**, not quotes. Cloud prices are pay-as-you-go list prices for West Europe or the US, in USD, as published at the end of 2026. They exclude taxes, data transfer and support plans. On-premises prices are in EUR and are based on public list prices for entry-level rack servers plus stated assumptions.

**Cloud – monthly cost (USD, pay-as-you-go)**

| Item | Basis | S1 | S2 |
|---|---|---:|---:|
| PostgreSQL Flexible Server, zone-redundant HA | ≈ 0.106 USD per vCore-hour in West Europe; HA bills primary and standby | D2ds_v5: ≈ 310 | D4ds_v5: ≈ 620 |
| PostgreSQL storage (Premium SSD, ×2 for HA) | ≈ 0.115 USD per GiB-month | 128 GiB: ≈ 30 | 256 GiB: ≈ 60 |
| PostgreSQL read replica (optional, Section B.5.2) | same compute rate, no HA | — | ≈ 310 (only when the threshold is reached) |
| Azure DocumentDB with HA (×2 nodes) | M30 ≈ 101 USD/month, M40 ≈ 201 USD/month per node | M30: ≈ 200 | M40: ≈ 400 |
| DocumentDB storage (×2) | ≈ 0.115 USD per GiB-month | 64 GiB: ≈ 15 | 256 GiB: ≈ 60 |
| Azure Container Apps (1 vCPU / 2 GiB replicas, always on) | per vCPU-second and GiB-second, after the monthly free grant; ≈ 75 USD per replica | 2 replicas: ≈ 150 | 4 replicas average: ≈ 300 |
| Front Door, Key Vault, Monitor/Log Analytics, backup storage (assumption) | | ≈ 100 | ≈ 200 |
| **Infrastructure total per month** | | **≈ 800** | **≈ 1,640 – 1,950** |
| With 1-year reserved database compute (≈ 40% lower database compute) | | ≈ 600 | ≈ 1,250 – 1,450 |

**On-premises – cost for S2 (EUR)**

| Item | Assumption | Cost |
|---|---|---:|
| 7 rack servers (2 app, 2 PostgreSQL, 3 MongoDB), entry configuration ≈ 7,000–9,000 EUR each | dual power supply, NVMe, 64–128 GB RAM | ≈ 56,000 |
| Network and security: 2 firewalls/load balancers, 2 switches | | ≈ 12,000 |
| Backup server / NAS, UPS, rack accessories | | ≈ 12,000 |
| **Initial investment** | amortised over 5 years | **≈ 80,000 → ≈ 1,330 per month** |
| Colocation (rack space, power, two network links) | | ≈ 600 per month |
| Hardware support contracts, licences for monitoring and backup tools | | ≈ 250 per month |
| **Infrastructure total per month** | | **≈ 2,200** |

**Operating effort.** Both options need administration. The cloud option still needs a DBA for schema, queries, security and cost control, estimated at 0.2 full-time equivalents. The on-premises option also needs operating system patching, hardware replacement, failover testing and capacity planning, estimated at 0.5 full-time equivalents. With an assumed full cost of 45,000 EUR per year for an administrator in Portugal, this adds about 750 EUR (cloud) and 1,900 EUR (on-premises) per month.

To keep the comparison simple, USD and EUR are treated as roughly equal (the exchange-rate difference is below 10% and does not change the conclusion).

**Summary of the comparison for S2**

| Criterion | Cloud | On-premises |
|---|---|---|
| Monthly cost incl. operating effort (order of magnitude) | ≈ 2,300–2,700 (pay-as-you-go) / ≈ 1,900–2,200 (reserved) | ≈ 4,100 |
| Initial investment | None | ≈ 80,000 EUR, before the first trip |
| Time to add database capacity | Minutes to hours (change of tier, short failover) | Weeks (purchase, delivery, installation) |
| Capacity for peak S3 | Scale out the application tier; pre-scale the database tier before known events | Hardware must be sized for the peak all year |
| Availability | ≈ 99.93% composite SLA, zone failure covered | Comparable within one site only if well operated; no zone-level protection |
| Data location and control | EU region chosen by the operator; provider controls the hardware | Full control |
| Lock-in | Medium: DocumentDB is MongoDB-compatible, not MongoDB itself; Azure PostgreSQL is standard PostgreSQL | Low |

**Why the cloud option remains the choice.** For S1 and S2 the cloud option costs about half as much, needs no initial investment and protects against a zone failure. The on-premises hardware would be mostly idle: the whole PostgreSQL database is 2–12 GiB per year and fits in the memory of one server. On-premises becomes competitive only when the load is large and stable, when the organisation already runs a data centre with staff, or when a regulation requires full hardware control. None of these applies to the project scenario. The decision should be reviewed if monthly cloud spending passes about 8,000–10,000 USD with stable usage, because at that point reserved capacity or self-managed servers may cost less.

**Limitations of the estimates.** Prices change and depend on region, currency and agreements. The on-premises figures are rough and do not include a second site. The cost of high availability on DocumentDB was taken as twice the node price, based on the provider's statement that disabling HA halves the cost. The exact figures should be confirmed with the Azure pricing calculator and supplier quotes before a real decision.

## B.5 Scaling Strategy with Explicit Thresholds

Iteration 1 listed scaling techniques but did not say **when** to use each one. The table below links each metric to a threshold, an action, and the limitation of that action. Thresholds use a sustained window (for example 30 minutes) to avoid reacting to short spikes. The 70% CPU rule follows the guidance of the managed MongoDB service, which recommends a larger tier when CPU often stays above 70% for long periods.

### B.5.1 Application tier (Django on Container Apps)

| Metric | Threshold | Action | Limitation / trade-off |
|---|---|---|---|
| Concurrent HTTP requests per replica | > 50 for 1 min | Add a replica (automatic, scale rule) | Each replica opens database connections |
| CPU per replica | > 70% for 5 min | Add a replica (automatic) | — |
| Load below thresholds | < 30% for 15 min | Remove a replica, never below 2 | Minimum 2 replicas, one per zone, to keep availability |
| Total database connections | > 80% of PostgreSQL `max_connections` | Use the built-in PgBouncer in transaction mode; limit the pool per replica (e.g. 10) | The maximum number of replicas is limited by the database: about (max_connections − reserved) ÷ pool size |

This is the only tier with automatic elasticity. It absorbs S3 peaks without manual action.

### B.5.2 PostgreSQL

| Order | Metric | Threshold | Action | Limitation / trade-off |
|---|---|---|---|---|
| 1 | p95 latency of critical operations (`assign_trip()`, payment insert) or a single slow statement | p95 > 50 ms, or a statement in the top 5 of `pg_stat_statements` by total time | Analyse plans; add or adjust indexes (as done in Section 9.4) | Each index adds write cost (+19% measured on trip inserts) and storage |
| 2 | CPU of the primary | > 70% for 30 min, after step 1 | Move to the next tier (D2 → D4 → D8) | Brief interruption during the change (failover to the standby with HA); cost doubles per step |
| 3 | Share of read load from history and reports | > 30% of primary CPU | Add an asynchronous read replica; send only P1-type history and P2/P4-type reports to it | Replication lag; trip assignment, payment and active-trip reads stay on the primary |
| 4 | Replication lag of the read replica | > 5 s | Alert; stop routing reports to it until it catches up | Reports may show slightly old data |
| 5 | Storage used | > 80% | Increase storage (or enable automatic growth) | Storage can grow but not shrink |
| 6 | `trip` table size or maintenance time | > 50 million rows, or `VACUUM`/index maintenance no longer fits in the maintenance window | Range-partition `trip` by month (`requested_at`); detach and archive old partitions | More complex schema; foreign keys and unique keys must include the partition key; at S2 this is reached after about 3–4 years |
| 7 | Write load of the primary after steps 1–6 | CPU > 70% on the largest practical tier | Consider horizontal scaling of writes (e.g. sharding by region) | High complexity; not expected in the planning horizon, since S3 needs only about 23 writes/s |

The order matters: each step is cheaper and simpler than the next. The measured results support this order. Indexes gave 13–83× less server time on P1 and P3 (Section 9.5.1), which is far more than any hardware change could give.

### B.5.3 MongoDB (Azure DocumentDB in the target)

| Order | Metric | Threshold | Action | Limitation / trade-off |
|---|---|---|---|---|
| 1 | Data retention | Always (from day 1) | TTL index of 7 days on `driver_locations.timestamp`; monthly archive of older positions to object storage | Old positions are no longer queryable online; disputes use the archive |
| 2 | Query efficiency | `keysExamined` / `docsReturned` > 10 for M3 or M5 | Review indexes (Equality → Sort → Range rule, Section 9.4.2) | Each index adds +47–76% on bulk inserts (measured) |
| 3 | Index size of the hot collections | > 50% of node RAM | Shorten retention, or move to the next tier (M30 → M40 → M50) | Cost doubles per tier |
| 4 | CPU | > 70% for 30 min | Next tier | Same as above |
| 5 | Sustained write rate or data size | > 60% of the capacity measured in a load test of the chosen tier, or more than one tier step needed | Shard `driver_locations` (and later `trip_events`) | Sharding cannot easily be undone; shard key is critical |
| 6 | Storage used | > 80% | Increase storage | Can grow, not shrink |

**Proposed shard keys.** For `driver_locations`, a hashed `driver_id` spreads the writes of all drivers evenly. Its weakness is that the "available drivers nearby" query (M3) does not include `driver_id`, so it is sent to all shards. A compound key with a geographic prefix (for example a city or region code, then `driver_id`) keeps M3 on one shard but can create hot shards in large cities. The choice must be made with a load test. For `trip_events`, a hashed `trip_id` fits, because the timeline query (M1) always includes `trip_id`.

**Durability trade-off.** Location writes use `w:1, j:false`. The measured cost of waiting for the journal is +69% per insert (Section 9.6.2). Losing up to 100 ms of GPS positions is acceptable because they are replaced every 5 seconds. Trip events and notifications that matter for disputes should use a majority write concern in the replica set.

### B.5.4 Planned (non-automatic) elasticity

Database tier changes are not instantaneous and cause a short failover. For this reason, the database tier is scaled in a **planned** way:

- **Known peaks** (New Year's Eve, large concerts, football matches): raise the PostgreSQL and DocumentDB tiers one step a few hours before the event and lower them the next day. The application tier scales automatically.
- **Unknown peaks**: the application tier absorbs them. The database tiers are sized with headroom so that S3 load stays below the 70% CPU threshold of the S2 tier. The scenario values in Section B.2 show that this is realistic, because the database load in S3 is still small in absolute terms.
- **One-way changes**: sharding and partitioning are not elastic. They are only applied when the thresholds above stay exceeded after the cheaper steps.

### B.5.5 Expected position of each scenario

| Scenario | PostgreSQL | MongoDB | Application |
|---|---|---|---|
| S1 | D2ds_v5 with HA; no replica | M30 with HA; 7-day TTL | 2 replicas |
| S2 | D4ds_v5 with HA; read replica only if threshold 3 is reached | M40 with HA; 7-day TTL | 2–6 replicas |
| S3 (hours) | Pre-scaled one tier (D8ds_v5) | Pre-scaled one tier (M50) | Up to 10 replicas (automatic) |
| Beyond S2 (e.g. 10,000 drivers online) | Partitioning of `trip`; larger tier | Sharding of `driver_locations` | More replicas; connection pooling becomes critical |

## B.6 What Was Validated in Iteration 2 and What Remains a Plan

| Element of this appendix | Status |
|---|---|
| Storage per record, index cost, write overhead, restore rates | Measured in the prototype (Sections 8, 9, 12) |
| Effect of indexes as the first scaling step | Measured (Section 9.5) |
| Load scenarios S1–S3 | Assumptions, documented above |
| Cloud and on-premises costs | Estimates from public list prices and stated assumptions |
| Thresholds and actions | Design decisions; not tested under concurrent load |
| Replication, failover, read replicas, partitioning, sharding, autoscaling | Not implemented (optional in Iteration 2) |

The main limitation is that no concurrent load test was performed. All measurements used a single client on one laptop (Section 9.7). The thresholds should therefore be confirmed with a load test of the chosen tiers before production.

## B.7 Sources Used in This Appendix

- Microsoft Learn – High availability in Azure Database for PostgreSQL (SLA of 99.99% with zone-redundant HA, 99.95% with same-zone HA): <https://learn.microsoft.com/en-us/azure/postgresql/high-availability/concepts-high-availability>
- Microsoft – Azure Container Apps SLA (99.95%): <https://www.azure.cn/en-us/support/sla/container-apps/v1_0/>
- Microsoft – Azure Container Apps billing (free monthly grant of 180,000 vCPU-seconds and 360,000 GiB-seconds): <https://learn.microsoft.com/azure/container-apps/billing>
- Microsoft – Azure DocumentDB pricing (HA keeps standby replicas; disabling it halves the cost): <https://azure.microsoft.com/pricing/details/document-db/>
- Microsoft Learn – Compute and storage configurations for Azure DocumentDB (increase tier when CPU stays above 70%): <https://learn.microsoft.com/en-us/azure/cosmos-db/mongodb/vcore/compute-storage>
- Microsoft Q&A – Azure Database for PostgreSQL prices per vCore-hour in West Europe (Retail Prices API, December 2026): <https://learn.microsoft.com/en-us/answers/questions/6098598/azure-database-for-postgresql-flexible-server-new>
- Datapace – Azure Database for PostgreSQL pricing example (storage at 0.115 USD per GiB-month; HA bills compute and storage twice): <https://datapace.ai/blog/azure-database-for-postgresql-pricing>
- Bytebase – Azure Flexible Server pricing table (on-demand vs reserved): <https://www.bytebase.com/dbcost/azure-flexible-server-pricing/>
- Azure Lessons – Azure DocumentDB cluster tier prices (M30, M40, M50): <https://azurelessons.com/azure-documentdb-price/>
- Dell – PowerEdge R660xs list price, Ireland (entry configuration from about 7,000 EUR excluding VAT): <https://www.dell.com/en-ie/shop/servers-storage-and-networking/poweredge-r660xs-rack-server/spd/poweredge-r660xs/per660xs4a>
